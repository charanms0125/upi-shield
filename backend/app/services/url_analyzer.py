import ipaddress
import math
import re
from datetime import datetime
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, urlparse

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import classify_risk_score

KNOWN_BRANDS = [
    ("sbi", ["sbi.co.in", "onlinesbi.sbi", "sbiyono.sbi"]),
    ("yono", ["onlinesbi.sbi", "sbiyono.sbi"]),
    ("hdfc", ["hdfcbank.com"]),
    ("icici", ["icicibank.com"]),
    ("axis", ["axisbank.com"]),
    ("kotak", ["kotak.com"]),
    ("paytm", ["paytm.com"]),
    ("phonepe", ["phonepe.com"]),
    ("googlepay", ["pay.google.com", "google.com"]),
    ("gpay", ["pay.google.com", "google.com"]),
    ("bhim", ["bhimupi.org.in", "npci.org.in"]),
    ("npci", ["npci.org.in"]),
    ("bescom", ["bescom.karnataka.gov.in"]),
    ("amazon", ["amazon.in", "amazon.com"]),
    ("flipkart", ["flipkart.com"]),
]

URL_SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "rb.gy", "is.gd", "shorturl.at",
    "cutt.ly", "ow.ly", "goo.gl", "tiny.cc", "buff.ly", "rebrand.ly",
}

SUSPICIOUS_TLDS = {
    ".xyz", ".top", ".click", ".link", ".online", ".site", ".cc", ".tk", ".cf",
    ".gq", ".ml", ".info", ".bid", ".vip", ".club", ".icu", ".work", ".buzz", ".shop",
}

SUSPICIOUS_PATH_KEYWORDS = [
    "kyc", "verify", "update", "login", "signin", "bank", "pin", "otp", "claim",
    "reward", "refund", "cashback", "lottery", "security", "free", "gift", "upi", "aadhaar", "pan",
]

SUSPICIOUS_QUERY_PARAMS = {
    "redirect", "redirect_uri", "next", "url", "dest", "return", "token",
    "pin", "otp", "cvv", "upi", "pa", "kyc", "verify",
}


def calculate_entropy(text: str) -> float:
    if not text:
        return 0.0
    freq = {ch: text.count(ch) for ch in set(text)}
    length = len(text)
    return -sum((c / length) * math.log2(c / length) for c in freq.values())


def _levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        curr = [i]
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            curr.append(min(curr[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def _extract_host_only(netloc: str) -> str:
    # Strip userinfo (user:pass@) if present and port suffix
    host = netloc.rsplit("@", 1)[-1]
    if host.startswith("[") and "]" in host:
        return host[1 : host.index("]")]
    return host.split(":", 1)[0].lower().strip(".")


def _check_lookalike(host: str) -> Optional[str]:
    """Detect typosquatting / lookalike domains against official brand domains."""
    labels = host.split(".")
    registrable_stem = labels[-2] if len(labels) >= 2 else labels[0]
    official_stems = {
        "sbi": "onlinesbi",
        "hdfc": "hdfcbank",
        "icici": "icicibank",
        "axis": "axisbank",
        "paytm": "paytm",
        "phonepe": "phonepe",
        "amazon": "amazon",
        "flipkart": "flipkart",
        "npci": "npci",
    }
    all_official_hosts = {d for _, doms in KNOWN_BRANDS for d in doms}
    if any(host == d or host.endswith("." + d) for d in all_official_hosts):
        return None
    for brand, stem in official_stems.items():
        if registrable_stem == stem:
            # Same stem on a different TLD (e.g., hdfcbank.xyz)
            return brand.upper()
        dist = _levenshtein(registrable_stem.replace("-", ""), stem)
        if 1 <= dist <= 2 and len(stem) >= 5:
            return brand.upper()
    return None


class URLAnalyzerService:
    """
    Pure static phishing URL analyzer.
    SECURITY: Never performs outbound HTTP requests or redirects to the submitted URL (SSRF-safe).
    """

    def analyze(self, url: str, db: Optional[Session] = None) -> Dict[str, Any]:
        raw = (url or "").strip()
        lower_raw = raw.lower()
        warnings: List[str] = []
        feature_contributions: Dict[str, float] = {}
        risk_score = 5.0
        is_shortener = False
        is_lookalike = False
        impersonated_brand = None
        domain_reputation = "LOCAL_STATIC_ANALYSIS"

        # Block dangerous non-web schemes immediately without parsing/fetching
        if re.match(r"^(javascript|data|vbscript|file):", lower_raw):
            return {
                "url": raw,
                "domain": "unsafe-scheme",
                "is_https": False,
                "is_shortener": False,
                "is_lookalike": False,
                "risk_score": 96.0,
                "category": "HIGH",
                "confidence": 0.96,
                "warnings": ["Dangerous non-HTTP URL scheme detected (potential script/data injection)."],
                "brand_impersonation": None,
                "domain_reputation": "BLOCKED_SCHEME",
                "feature_contributions": {"Unsafe URI Scheme": 91.0},
                "explanation": "Scored 96.0/100 (HIGH) because the URL uses a non-web executable scheme.",
                "recommendation": "Do NOT open or copy this URI into a browser.",
                "model_version": "url-rules-v2.0",
                "analysis_mode": "STATIC_HEURISTICS",
                "analyzed_at": datetime.utcnow().isoformat() + "Z",
            }

        normalized = raw if lower_raw.startswith(("http://", "https://")) else f"http://{raw}"
        try:
            parsed = urlparse(normalized)
            netloc = parsed.netloc
            host = _extract_host_only(netloc)
            path = (parsed.path or "").lower()
            query_params = parse_qs(parsed.query or "")
        except Exception:
            host = normalized
            netloc = normalized
            path = ""
            query_params = {}

        # 1. Userinfo "@" trick (e.g. https://onlinesbi.sbi@evil.top)
        if "@" in netloc:
            warnings.append("Deceptive '@' userinfo segment in URL (real host may differ from displayed prefix).")
            feature_contributions["Userinfo Deception"] = 36.0
            risk_score += 36.0

        # 2. Punycode / IDN homograph check
        if "xn--" in host or any(ord(ch) > 127 for ch in host):
            warnings.append("Internationalized / Punycode domain detected (often abused for homograph lookalikes).")
            feature_contributions["IDN / Punycode Homograph"] = 22.0
            risk_score += 22.0
            is_lookalike = True

        # 3. IP literal host check
        is_ip = False
        try:
            ipaddress.ip_address(host)
            is_ip = True
        except ValueError:
            is_ip = False
        if is_ip:
            warnings.append("IP-address URL detected (legitimate banks and UPI apps use official domain names).")
            feature_contributions["IP-Literal Host"] = 30.0
            risk_score += 30.0

        # 4. HTTPS check
        is_https = parsed.scheme.lower() == "https" if "parsed" in locals() else lower_raw.startswith("https://")
        if not is_https:
            warnings.append("Insecure HTTP connection (missing HTTPS/TLS encryption).")
            feature_contributions["Missing HTTPS"] = 18.0
            risk_score += 18.0

        # 5. URL shortener check
        if host in URL_SHORTENERS or any(host.endswith("." + s) for s in URL_SHORTENERS):
            is_shortener = True
            warnings.append(f"URL shortener service ({host}) obscures the final destination — do not follow blindly.")
            feature_contributions["URL Shortener"] = 22.0
            risk_score += 22.0

        # 6. Suspicious TLD
        for tld in SUSPICIOUS_TLDS:
            if host.endswith(tld):
                warnings.append(f"High-risk or frequently abused TLD ({tld}) detected.")
                feature_contributions[f"Suspicious TLD ({tld})"] = 24.0
                risk_score += 24.0
                break

        # 7. Brand impersonation & typosquatting check
        for brand, legitimate_domains in KNOWN_BRANDS:
            if brand in host:
                is_legit = any(host == legit or host.endswith("." + legit) for legit in legitimate_domains)
                if not is_legit:
                    impersonated_brand = brand.upper()
                    is_lookalike = True
                    warnings.append(f"Possible brand impersonation of '{impersonated_brand}' on unofficial host '{host}'.")
                    feature_contributions["Brand Impersonation"] = 34.0
                    risk_score += 34.0
                    break

        if not impersonated_brand and not is_ip and not is_shortener:
            lookalike = _check_lookalike(host)
            if lookalike:
                impersonated_brand = lookalike
                is_lookalike = True
                warnings.append(f"Lookalike / typosquatting domain resembling '{lookalike}' detected.")
                feature_contributions["Lookalike Domain"] = 32.0
                risk_score += 32.0

        # 8. Excessive subdomains / hyphens
        if not is_ip and host.count(".") >= 3:
            warnings.append("Excessive subdomains detected (common tactic to mimic trusted sites).")
            feature_contributions["Excessive Subdomains"] = 12.0
            risk_score += 12.0

        # 9. Suspicious path / subdomain keywords
        matched_keywords = [kw for kw in SUSPICIOUS_PATH_KEYWORDS if kw in host or kw in path]
        if matched_keywords:
            unique_kw = list(dict.fromkeys(matched_keywords))[:6]
            warnings.append(f"Phishing / credential keywords found in URL: {', '.join(unique_kw)}.")
            weight = min(len(unique_kw) * 7.0, 22.0)
            feature_contributions["Lure Keywords"] = weight
            risk_score += weight

        # 10. Suspicious query parameters
        flagged_params = [k for k in query_params.keys() if k.lower() in SUSPICIOUS_QUERY_PARAMS]
        if flagged_params:
            warnings.append(f"Suspicious query parameter(s): {', '.join(flagged_params[:5])}.")
            feature_contributions["Suspicious Query Params"] = min(len(flagged_params) * 8.0, 20.0)
            risk_score += min(len(flagged_params) * 8.0, 20.0)

        # 11. Domain entropy & URL length
        entropy = calculate_entropy(host)
        if entropy > 3.8 and len(host) > 16:
            warnings.append("High domain entropy (possible auto-generated phishing host).")
            feature_contributions["High Domain Entropy"] = 12.0
            risk_score += 12.0

        if len(normalized) > 85:
            warnings.append("Abnormally long URL often used to obscure the true host.")
            feature_contributions["Abnormal URL Length"] = 10.0
            risk_score += 10.0

        # 12. Local SuspiciousEntity watchlist lookup
        if db is not None and host:
            try:
                from app.database.models import SuspiciousEntity

                match = (
                    db.query(SuspiciousEntity)
                    .filter(
                        SuspiciousEntity.entity_type.in_(["DOMAIN", "URL"]),
                        SuspiciousEntity.entity_value.in_([host, normalized.lower()[:500]]),
                    )
                    .first()
                )
                if match:
                    warnings.append(
                        f"Matched local threat watchlist ({match.verification_status}, {match.report_count} report(s); source: {match.source})."
                    )
                    feature_contributions["Watchlist Match"] = 30.0
                    risk_score = max(risk_score + 18.0, match.risk_score)
                    domain_reputation = f"WATCHLIST_{match.verification_status}"
            except Exception as exc:
                print(f"[URLAnalyzer] Watchlist lookup note: {type(exc).__name__}")

        if settings.GOOGLE_SAFE_BROWSING_API_KEY:
            domain_reputation = "STATIC_PLUS_GSB_CONFIGURED"

        risk_score = round(min(max(risk_score, 3.0), 99.0), 1)
        category = classify_risk_score(risk_score)

        if category == "HIGH":
            recommendation = (
                "Do NOT open this link or enter bank credentials, OTP, or UPI PIN. "
                "Navigate manually to the official website or app instead."
            )
        elif category == "SUSPICIOUS":
            recommendation = (
                "Exercise caution. Verify the exact domain spelling against official organization communications before visiting."
            )
        else:
            recommendation = (
                "No prominent static phishing patterns were detected. This check does NOT fetch the live page or guarantee safety."
            )

        explanation = (
            f"Static SSRF-safe inspection scored {risk_score}/100 ({category}) for host '{host}'. "
            + (
                f"Flagged {len(warnings)} signal(s) including {warnings[0]}"
                if warnings
                else "No suspicious lexical, TLD, shortener, lookalike, or query-parameter indicators triggered."
            )
        )

        return {
            "url": raw,
            "domain": host,
            "is_https": is_https,
            "is_shortener": is_shortener,
            "is_lookalike": is_lookalike,
            "risk_score": risk_score,
            "category": category,
            "confidence": 0.88 if warnings else 0.72,
            "warnings": warnings if warnings else ["No static phishing triggers detected."],
            "brand_impersonation": impersonated_brand,
            "domain_reputation": domain_reputation,
            "feature_contributions": feature_contributions if feature_contributions else {"Standard Domain Baseline": 3.0},
            "explanation": explanation,
            "recommendation": recommendation,
            "model_version": "url-rules-v2.0",
            "analysis_mode": "STATIC_HEURISTICS",
            "analyzed_at": datetime.utcnow().isoformat() + "Z",
        }


url_analyzer = URLAnalyzerService()
