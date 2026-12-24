import re
from datetime import datetime
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import settings
from app.core.masking import contains_sensitive_credentials

SYSTEM_PROMPT = """You are UPI SHIELD Assistant, an Indian digital payment cybersecurity advisor.
Rules you MUST ALWAYS follow:
1. NEVER ask the user for their UPI PIN, OTP, MPIN, CVV, banking password, card number, or Aadhaar number.
2. If the user shares anything that looks like a PIN, OTP, or password, immediately advise them not to share it and to rotate credentials if exposed.
3. Explain clearly, calmly, and accurately without claiming to be a bank, NPCI, or law enforcement agency.
4. For confirmed monetary loss, always recommend calling 1930 (India National Cyber Crime Helpline) and filing at https://cybercrime.gov.in as early as possible, plus contacting their bank.
5. Remind users that entering a UPI PIN or scanning a QR code sends money; it is never needed to receive money or refunds.
6. Respond in the requested language:
   - en: Clear, concise English.
   - hi: Natural, respectful Hindi (Devanagari script).
   - kn: Natural, respectful Kannada (Kannada script).
"""

_SAFETY_WARNING = (
    "Safety reminder: UPI SHIELD will NEVER ask for your UPI PIN, OTP, password, or bank details."
)

# Guardrail replies when user appears to paste credentials
_CREDENTIAL_REFUSAL = {
    "en": (
        "Please stop — it looks like your message may include a sensitive credential (OTP, PIN, password, or card number). "
        "Do NOT share those details with anyone, including this assistant.\n\n"
        "If you already shared them with someone else:\n"
        "• Immediately change your UPI PIN and banking password in your official bank app.\n"
        "• Call your bank's fraud helpline and dial **1930** (cybercrime.gov.in) if money was debited."
    ),
    "hi": (
        "कृपया रुकें — आपके संदेश में OTP, PIN, पासवर्ड या कार्ड नंबर जैसी संवेदनशील जानकारी हो सकती है। "
        "यह जानकारी किसी के साथ भी साझा न करें, न ही इस सहायक के साथ।\n\n"
        "यदि आपने यह किसी को बता दी है:\n"
        "• तुरंत अपने आधिकारिक बैंक ऐप में UPI PIN और पासवर्ड बदलें।\n"
        "• पैसे कटने पर तुरंत बैंक और **1930** (cybercrime.gov.in) पर शिकायत करें।"
    ),
    "kn": (
        "ದಯವಿಟ್ಟು ನಿಲ್ಲಿಸಿ — ನಿಮ್ಮ ಸಂದೇಶದಲ್ಲಿ OTP, PIN, ಪಾಸ್‌ವರ್ಡ್ ಅಥವಾ ಕಾರ್ಡ್ ಸಂಖ್ಯೆಯಂತಹ ಸೂಕ್ಷ್ಮ ಮಾಹಿತಿ ಇರುವಂತೆ ತೋರುತ್ತದೆ. "
        "ಈ ವಿವರಗಳನ್ನು ಈ ಸಹಾಯಕ ಸೇರಿದಂತೆ ಯಾರೊಂದಿಗೂ ಹಂಚಿಕೊಳ್ಳಬೇಡಿ.\n\n"
        "ನೀವು ಈಗಾಗಲೇ ಹಂಚಿಕೊಂಡಿದ್ದರೆ:\n"
        "• ತಕ್ಷಣ ನಿಮ್ಮ ಅಧಿಕೃತ ಬ್ಯಾಂಕ್ ಆ್ಯಪ್‌ನಲ್ಲಿ UPI PIN ಮತ್ತು ಪಾಸ್‌ವರ್ಡ್ ಬದಲಾಯಿಸಿ.\n"
        "• ಹಣ ಕಡಿತವಾಗಿದ್ದರೆ ಬ್ಯಾಂಕ್ ಮತ್ತು **1930** (cybercrime.gov.in) ಗೆ ತಕ್ಷಣ ಕರೆ ಮಾಡಿ."
    ),
}

# Rich structured knowledge-base fallback (transparently labeled KNOWLEDGE_BASE_FALLBACK)
_KB = {
    "emergency": {
        "en": (
            "**Immediate steps if you lost money or suspect fraud:**\n"
            "1. **Call 1930** immediately (National Cyber Crime Helpline) — acting within the first 2–3 hours helps banks attempt to freeze funds.\n"
            "2. **Call your bank's official 24×7 fraud number** to block UPI/cards temporarily.\n"
            "3. **File a report at https://cybercrime.gov.in** with the UTR/reference number, date, time, amount, and scammer UPI ID.\n"
            "4. **Preserve evidence** — do not delete SMS, WhatsApp chats, call logs, or screenshots.\n"
            "5. **Change your UPI PIN** and remove any remote-access apps (AnyDesk/TeamViewer)."
        ),
        "hi": (
            "**यदि पैसे कट गए हैं तो तुरंत करें:**\n"
            "1. **1930 पर तुरंत कॉल करें** (राष्ट्रीय साइबर क्राइम हेल्पलाइन) — पहले 2–3 घंटों में रिपोर्ट करने से खाते फ्रीज होने की संभावना बढ़ती है।\n"
            "2. **अपने बैंक की 24×7 फ्रॉड हेल्पलाइन** पर कॉल कर UPI/कार्ड ब्लॉक कराएं।\n"
            "3. **https://cybercrime.gov.in** पर UTR नंबर, तारीख, समय, राशि और संदिग्ध UPI ID के साथ शिकायत दर्ज करें।\n"
            "4. **सभी सबूत सुरक्षित रखें** — SMS, WhatsApp चैट, कॉल लॉग और स्क्रीनशॉट न हटाएं।\n"
            "5. **अपना UPI PIN बदलें** और AnyDesk/TeamViewer जैसे ऐप तुरंत हटाएं।"
        ),
        "kn": (
            "**ಹಣ ಕಳೆದುಕೊಂಡರೆ ತಕ್ಷಣ ಮಾಡಬೇಕಾದ ಕ್ರಮಗಳು:**\n"
            "1. **ತಕ್ಷಣ 1930 ಗೆ ಕರೆ ಮಾಡಿ** (ರಾಷ್ಟ್ರೀಯ ಸೈಬರ್ ಕ್ರೈಮ್ ಸಹಾಯವಾಣಿ) — ಮೊದಲ 2–3 ಗಂಟೆಗಳಲ್ಲಿ ದೂರು ನೀಡುವುದರಿಂದ ಹಣವನ್ನು ತಡೆಹಿಡಿಯಲು ಸಹಾಯವಾಗುತ್ತದೆ.\n"
            "2. **ನಿಮ್ಮ ಬ್ಯಾಂಕ್‌ನ 24×7 ವಂಚನೆ ಸಹಾಯವಾಣಿಗೆ** ಕರೆ ಮಾಡಿ UPI/ಕಾರ್ಡ್ ಬ್ಲಾಕ್ ಮಾಡಿಸಿ.\n"
            "3. **https://cybercrime.gov.in** ನಲ್ಲಿ UTR ಸಂಖ್ಯೆ, ದಿನಾಂಕ, ಮೊತ್ತ ಮತ್ತು ವಂಚಕರ UPI ID ಯೊಂದಿಗೆ ದೂರು ದಾಖಲಿಸಿ.\n"
            "4. **ಎಲ್ಲಾ ಸಾಕ್ಷ್ಯಗಳನ್ನು ಉಳಿಸಿಕೊಳ್ಳಿ** — SMS, WhatsApp ಸಂದೇಶಗಳು ಮತ್ತು ಸ್ಕ್ರೀನ್‌ಶಾಟ್‌ಗಳನ್ನು ಅಳಿಸಬೇಡಿ.\n"
            "5. **ನಿಮ್ಮ UPI PIN ಬದಲಾಯಿಸಿ** ಮತ್ತು AnyDesk/TeamViewer ನಂತಹ ಆ್ಯಪ್‌ಗಳನ್ನು ತೆಗೆದುಹಾಕಿ."
        ),
    },
    "qr": {
        "en": (
            "**QR Code & Refund Safety Rule:**\n"
            "• Scanning a QR code and entering your **UPI PIN always SENDS money** — it is NEVER required to receive money, cashback, or refunds.\n"
            "• Always verify the payee name and amount displayed inside your UPI app before approving.\n"
            "• Be wary of ₹1/₹10 'verification' requests or buyers on marketplaces asking you to scan a QR to 'receive an advance'."
        ),
        "hi": (
            "**QR कोड और रिफंड सुरक्षा नियम:**\n"
            "• QR कोड स्कैन करके **UPI PIN डालने से पैसे हमेशा कटते हैं** — पैसे, कैशबैक या रिफंड पाने के लिए PIN की कभी जरूरत नहीं होती।\n"
            "• भुगतान से पहले अपने UPI ऐप में दिखाई देने वाले प्राप्तकर्ता के नाम और राशि की जांच जरूर करें।\n"
            "• ₹1/₹10 'सत्यापन शुल्क' या OLX खरीदार द्वारा एडवांस देने के नाम पर भेजे गए QR कोड से सावधान रहें।"
        ),
        "kn": (
            "**QR ಕೋಡ್ ಮತ್ತು ರೀಫಂಡ್ ಸುರಕ್ಷತಾ ನಿಯಮ:**\n"
            "• QR ಕೋಡ್ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ **UPI PIN ಹಾಕಿದರೆ ಯಾವಾಗಲೂ ಹಣ ಕಡಿತವಾಗುತ್ತದೆ** — ಹಣ, ಕ್ಯಾಶ್‌ಬ್ಯಾಕ್ ಅಥವಾ ರೀಫಂಡ್ ಪಡೆಯಲು PIN ಎಂದಿಗೂ ಅಗತ್ಯವಿಲ್ಲ.\n"
            "• ಪಾವತಿ ಅನುಮೋದಿಸುವ ಮೊದಲು ಬ್ಯಾಂಕ್ ಆ್ಯಪ್‌ನಲ್ಲಿ ಕಾಣುವ ಹೆಸರು ಮತ್ತು ಮೊತ್ತವನ್ನು ಪರಿಶೀಲಿಸಿ.\n"
            "• ₹1/₹10 'ಪರಿಶೀಲನಾ ಶುಲ್ಕ' ಅಥವಾ ಅಡ್ವಾನ್ಸ್ ಕಳುಹಿಸಲು QR ಸ್ಕ್ಯಾನ್ ಮಾಡಿ ಎಂಬ ವಂಚನೆಗಳಿಂದ ದೂರವಿರಿ."
        ),
    },
    "kyc": {
        "en": (
            "**Fake KYC & Utility Disconnection Scams:**\n"
            "• Banks never threaten instant account blockage via SMS links or ask for ₹1/₹10 verification transfers.\n"
            "• Electricity boards do not send personal phone numbers demanding urgent UPI payment at 9:30 PM.\n"
            "• Never install screen-sharing apps like AnyDesk, TeamViewer, or QuickSupport requested by unknown callers.\n"
            "• Always check account status directly inside your official banking app."
        ),
        "hi": (
            "**फर्जी KYC और बिजली बिल स्कैम:**\n"
            "• बैंक कभी भी SMS लिंक से तुरंत खाता बंद करने की धमकी नहीं देते और न ही ₹1/₹10 सत्यापन शुल्क मांगते हैं।\n"
            "• बिजली विभाग रात 9:30 बजे किसी निजी नंबर पर कॉल या UPI भुगतान के लिए नहीं कहता।\n"
            "• अनजान कॉलर के कहने पर AnyDesk, TeamViewer या QuickSupport जैसे ऐप कभी डाउनलोड न करें।"
        ),
        "kn": (
            "**ನಕಲಿ KYC ಮತ್ತು ವಿದ್ಯುತ್ ಬಿಲ್ ವಂಚನೆಗಳು:**\n"
            "• ಬ್ಯಾಂಕ್‌ಗಳು SMS ಲಿಂಕ್ ಮೂಲಕ ಖಾತೆ ತಕ್ಷಣ ಬಂದ್ ಆಗುತ್ತದೆ ಎಂದು ಬೆದರಿಸುವುದಿಲ್ಲ ಅಥವಾ ₹1/₹10 ಶುಲ್ಕ ಕೇಳುವುದಿಲ್ಲ.\n"
            "• ವಿದ್ಯುತ್ ಮಂಡಳಿಗಳು ರಾತ್ರಿ 9:30 ಕ್ಕೆ ಖಾಸಗಿ ಸಂಖ್ಯೆಗೆ ಕರೆ ಮಾಡಿ UPI ಪಾವತಿಸಲು ಕೇಳುವುದಿಲ್ಲ.\n"
            "• ಅಪರಿಚಿತರ ಮಾತಿನಂತೆ AnyDesk, TeamViewer ಅಥವಾ QuickSupport ಆ್ಯಪ್‌ಗಳನ್ನು ಇನ್‌ಸ್ಟಾಲ್ ಮಾಡಬೇಡಿ."
        ),
    },
    "general": {
        "en": (
            "**Core UPI Safety Checklist:**\n"
            "• Never share your UPI PIN, OTP, CVV, or netbanking password.\n"
            "• You only need a UPI PIN to **send** money — never to receive it.\n"
            "• Double-check URLs for lookalike bank names (e.g., `.top`, `.xyz`, shorteners).\n"
            "• Treat screenshots of 'payment successful' as **unverified** until reflected in your bank app.\n"
            "• For fraud emergencies, call **1930** or visit **cybercrime.gov.in**.\n\n"
            "Ask me about KYC phishing, QR traps, fake refunds, URLs, scanner results, or emergency steps!"
        ),
        "hi": (
            "**UPI सुरक्षा के मुख्य नियम:**\n"
            "• अपना UPI PIN, OTP, CVV या बैंकिंग पासवर्ड कभी साझा न करें।\n"
            "• UPI PIN केवल पैसे **भेजने** के लिए होता है — पाने के लिए नहीं।\n"
            "• `.top`, `.xyz` या शॉर्ट लिंक वाले नकली बैंक URL से बचें।\n"
            "• 'भुगतान सफल' के स्क्रीनशॉट पर भरोसा न करें — सीधे अपने बैंक स्टेटमेंट में जांचें।\n"
            "• किसी भी धोखाधड़ी की स्थिति में तुरंत **1930** पर कॉल करें या **cybercrime.gov.in** पर रिपोर्ट करें।"
        ),
        "kn": (
            "**UPI ಸುರಕ್ಷತೆಯ ಮುಖ್ಯ ನಿಯಮಗಳು:**\n"
            "• ನಿಮ್ಮ UPI PIN, OTP, CVV ಅಥವಾ ಬ್ಯಾಂಕ್ ಪಾಸ್‌ವರ್ಡ್ ಅನ್ನು ಯಾರೊಂದಿಗೂ ಹಂಚಿಕೊಳ್ಳಬೇಡಿ.\n"
            "• UPI PIN ಹಣ **ಕಳುಹಿಸಲು** ಮಾತ್ರ ಬೇಕು — ಪಡೆಯಲು ಎಂದಿಗೂ ಬೇಕಿಲ್ಲ.\n"
            "• `.top`, `.xyz` ಅಥವಾ ಶಾರ್ಟ್ ಲಿಂಕ್‌ಗಳಂತಹ ನಕಲಿ ಬ್ಯಾಂಕ್ ವೆಬ್‌ಸೈಟ್‌ಗಳನ್ನು ತೆರೆಯಬೇಡಿ.\n"
            "• 'ಪಾವತಿ ಯಶಸ್ವಿಯಾಗಿದೆ' ಸ್ಕ್ರೀನ್‌ಶಾಟ್‌ಗಳನ್ನು ನಂಬಬೇಡಿ — ನಿಮ್ಮ ಬ್ಯಾಂಕ್ ಆ್ಯಪ್‌ನಲ್ಲಿ ನೇರವಾಗಿ ಪರಿಶೀಲಿಸಿ.\n"
            "• ವಂಚನೆಯ ತುರ್ತು ಸಂದರ್ಭದಲ್ಲಿ **1930** ಗೆ ಕರೆ ಮಾಡಿ ಅಥವಾ **cybercrime.gov.in** ನಲ್ಲಿ ದೂರು ನೀಡಿ."
        ),
    },
}


class AssistantService:
    """Backend-only AI Security Assistant with strict PIN/OTP guardrails and en/hi/kn support."""

    def get_status(self) -> Dict[str, Any]:
        provider = self._active_provider()
        return {
            "llm_configured": provider in ("gemini", "openai"),
            "provider": provider,
            "supported_languages": ["en", "hi", "kn"],
            "note": (
                f"Powered by backend {provider.upper()} API (key never exposed to client)."
                if provider in ("gemini", "openai")
                else "No LLM API key configured on the server; assistant is running in transparent Knowledge-Base Fallback mode."
            ),
        }

    def _active_provider(self) -> str:
        pref = settings.LLM_PROVIDER
        if pref == "none":
            return "none"
        if pref == "gemini" and settings.GEMINI_API_KEY:
            return "gemini"
        if pref == "openai" and settings.OPENAI_API_KEY:
            return "openai"
        if pref == "auto":
            if settings.GEMINI_API_KEY:
                return "gemini"
            if settings.OPENAI_API_KEY:
                return "openai"
        return "none"

    def _build_kb_reply(self, message: str, language: str, scan_context: Optional[Dict[str, Any]]) -> str:
        lower = message.lower()
        parts: List[str] = []

        if scan_context:
            score = scan_context.get("risk_score", "N/A")
            cat = scan_context.get("category", "UNKNOWN")
            indicators = scan_context.get("indicators") or []
            if language == "hi":
                parts.append(f"**स्कैन परिणाम सारांश:** जोखिम स्कोर **{score}/100 ({cat})**। मुख्य संकेत: {', '.join(map(str, indicators[:4])) or 'कोई स्पष्ट संकेत नहीं'}।")
            elif language == "kn":
                parts.append(f"**ಸ್ಕ್ಯಾನ್ ಫಲಿತಾಂಶ ಸಾರಾಂಶ:** ಅಪಾಯದ ಅಂಕ **{score}/100 ({cat})**. ಮುಖ್ಯ ಸೂಚನೆಗಳು: {', '.join(map(str, indicators[:4])) or 'ಸ್ಪಷ್ಟ ಸೂಚನೆಗಳಿಲ್ಲ'}.")
            else:
                parts.append(f"**Scan Result Breakdown:** Risk score **{score}/100 ({cat})**. Key indicators: {', '.join(map(str, indicators[:4])) or 'None flagged'}.")

        if any(k in lower for k in ("lost", "stolen", "scammed", "1930", "refund my money", "report", "emergency", "help me", "debited", "कट गए", "ಹಣ ಕಳೆದ")):
            parts.append(_KB["emergency"][language])
        elif any(k in lower for k in ("qr", "scan", "refund", "cashback", "olx", "collect", "रिफंड", "ಕ್ಯೂಆರ್", "ರೀಫಂಡ್")):
            parts.append(_KB["qr"][language])
        elif any(k in lower for k in ("kyc", "electricity", "bill", "bescom", "anydesk", "teamviewer", "sms", "phish", "केवायसी", "बिजली", "ಕೆವೈಸಿ", "ವಿದ್ಯುತ್")):
            parts.append(_KB["kyc"][language])
        else:
            parts.append(_KB["general"][language])

        return "\n\n".join(parts)

    async def _call_gemini(self, prompt: str, history: List[Dict[str, str]]) -> str:
        contents = []
        for turn in history[-6:]:
            role = "user" if turn["role"] == "user" else "model"
            contents.append({"role": role, "parts": [{"text": turn["content"]}]})
        contents.append({"role": "user", "parts": [{"text": prompt}]})

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent"
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                url,
                headers={"x-goog-api-key": settings.GEMINI_API_KEY, "Content-Type": "application/json"},
                json={
                    "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                    "contents": contents,
                    "generationConfig": {"temperature": 0.3, "maxOutputTokens": 700},
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()

    async def _call_openai(self, prompt: str, history: List[Dict[str, str]]) -> str:
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        for turn in history[-6:]:
            messages.append({"role": turn["role"], "content": turn["content"]})
        messages.append({"role": "user", "content": prompt})

        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.OPENAI_MODEL,
                    "messages": messages,
                    "temperature": 0.3,
                    "max_tokens": 700,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"].strip()

    async def chat(
        self,
        message: str,
        language: str = "en",
        scan_context: Optional[Dict[str, Any]] = None,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> Dict[str, Any]:
        lang = language if language in ("en", "hi", "kn") else "en"
        now_iso = datetime.utcnow().isoformat() + "Z"

        # Strict pre-flight credential safety check — never forward OTP/PIN/CVV to external LLMs!
        if contains_sensitive_credentials(message) or re.search(r"(?i)\bmy\s+(upi\s*)?pin\s+is\b|\bmy\s+otp\s+is\b", message):
            return {
                "reply": _CREDENTIAL_REFUSAL[lang],
                "language": lang,
                "mode": "SAFETY_GUARDRAIL",
                "provider_label": "Credential Protection Guardrail",
                "safety_notice": _SAFETY_WARNING,
                "timestamp": now_iso,
            }

        provider = self._active_provider()
        if provider in ("gemini", "openai"):
            lang_name = {"en": "English", "hi": "Hindi", "kn": "Kannada"}[lang]
            ctx_text = f"\n\nScanner result context: {scan_context}" if scan_context else ""
            prompt = f"Respond in {lang_name}.{ctx_text}\n\nUser question: {message}"
            try:
                if provider == "gemini":
                    reply = await self._call_gemini(prompt, history or [])
                    mode = "LLM_GEMINI"
                    label = f"Gemini ({settings.GEMINI_MODEL}) via Secure Backend"
                else:
                    reply = await self._call_openai(prompt, history or [])
                    mode = "LLM_OPENAI"
                    label = f"OpenAI ({settings.OPENAI_MODEL}) via Secure Backend"
                return {
                    "reply": reply,
                    "language": lang,
                    "mode": mode,
                    "provider_label": label,
                    "safety_notice": _SAFETY_WARNING,
                    "timestamp": now_iso,
                }
            except Exception as exc:
                print(f"[AssistantService] LLM API error ({type(exc).__name__}); using labeled KB fallback.")

        reply = self._build_kb_reply(message, lang, scan_context)
        return {
            "reply": reply,
            "language": lang,
            "mode": "KNOWLEDGE_BASE_FALLBACK",
            "provider_label": "Local Security Knowledge Base (No LLM API key configured)",
            "safety_notice": _SAFETY_WARNING,
            "timestamp": now_iso,
        }


assistant_service = AssistantService()
