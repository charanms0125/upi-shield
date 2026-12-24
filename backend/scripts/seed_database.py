"""
UPI SHIELD - Database Seeder
Idempotently seeds synthetic demonstration records:
- Demo accounts: admin@upishield.demo (admin), user@upishield.demo (user)
- 1,000 synthetic users
- 200+ synthetic UPI identifiers & normalized suspicious entities
- 550 labeled multilingual scam/legitimate messages
- 5,000 synthetic transactions (is_demo=True)
- 100+ fraud network relationships
- Initial alerts, audit log entry, and demo notification
All seeded records are clearly flagged with is_demo=True so analytics
distinguish real user activity from synthetic sample data.
"""

import json
import os
import random
from datetime import datetime, timedelta

from app.core.security import get_password_hash
from app.database.migrations import run_schema_upgrades
from app.database.models import (
    Alert,
    AuditLog,
    DeviceProfile,
    FraudRelationship,
    ModelVersion,
    Notification,
    ScamMessage,
    SuspiciousEntity,
    Transaction,
    UPIIdentifier,
    User,
)
from app.database.session import Base, SessionLocal, engine
from app.ml.synthetic_data import (
    SUSPICIOUS_UPIS,
    generate_fraud_graph_data,
    generate_synthetic_messages,
)


def _ensure_supplementary_data(db):
    """Idempotently populate newly added tables even on pre-existing seeded databases."""
    # Sync suspicious_entities from flagged upi_identifiers if empty
    if db.query(SuspiciousEntity).count() == 0:
        flagged = db.query(UPIIdentifier).filter(UPIIdentifier.risk_score >= 60.0).all()
        entities = []
        for item in flagged[:60]:
            entities.append(
                SuspiciousEntity(
                    entity_type="UPI",
                    entity_value=item.upi_id.lower(),
                    risk_score=round(item.risk_score, 1),
                    verification_status="FLAGGED_PATTERN",
                    report_count=item.report_count or 1,
                    source="SYNTHETIC_DEMO",
                    notes=item.notes or "SYNTHETIC DEMO: Flagged in sample threat dataset.",
                    is_demo=True,
                )
            )
        # Also include sample phishing domains from demo templates
        demo_urls = [
            ("DOMAIN", "sbi-kyc-verification.top", 92.0, "FLAGGED_PATTERN", "SYNTHETIC DEMO phishing domain impersonating SBI KYC."),
            ("DOMAIN", "free-cashback-gpay.online", 90.0, "FLAGGED_PATTERN", "SYNTHETIC DEMO lure domain impersonating GPay cashback."),
            ("DOMAIN", "yono-secure-login.xyz", 89.0, "FLAGGED_PATTERN", "SYNTHETIC DEMO lookalike login domain."),
            ("PHONE", "+919876543210", 85.0, "UNVERIFIED", "SYNTHETIC DEMO burner number referenced in sample SMS templates."),
        ]
        for etype, val, score, st, note in demo_urls:
            entities.append(
                SuspiciousEntity(
                    entity_type=etype,
                    entity_value=val,
                    risk_score=score,
                    verification_status=st,
                    report_count=4,
                    source="SYNTHETIC_DEMO",
                    notes=note,
                    is_demo=True,
                )
            )
        if entities:
            db.bulk_save_objects(entities)
            db.commit()

    # Sync ModelVersion from saved metrics.json if absent
    metrics_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "app", "ml", "artifacts", "metrics.json")
    if db.query(ModelVersion).count() == 0 and os.path.exists(metrics_path):
        try:
            with open(metrics_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            ver = data.get("version", "nlp-v2.0")
            db.add(
                ModelVersion(
                    model_name=data.get("model_name", "Multilingual NLP Scam Classifier"),
                    version=ver,
                    algorithm=data.get("model_type", "TF-IDF + Calibrated Logistic Regression"),
                    metrics=data,
                    calibration_notes=data.get("calibration_notes", "Thresholds: 0-29 LOW, 30-69 SUSPICIOUS, 70-100 HIGH."),
                    dataset_summary=data.get("dataset_summary", "Synthetic multilingual dataset (en, hi, kn, te, ta, mr)."),
                    training_sample_count=int(data.get("training_sample_count", 0)),
                    is_active=True,
                )
            )
            db.commit()
        except Exception as exc:
            db.rollback()
            print(f"[DB] ModelVersion sync note: {exc}")

    # Welcome notification for demo user
    demo_user = db.query(User).filter(User.email == "user@upishield.demo").first()
    if demo_user and db.query(Notification).filter(Notification.user_id == demo_user.id).count() == 0:
        db.add(
            Notification(
                user_id=demo_user.id,
                title="Welcome to UPI SHIELD 2.0",
                message="Your account is active. Never share your UPI PIN, OTP, or banking password with anyone.",
                severity="INFO",
                related_type="SYSTEM",
            )
        )
        db.commit()

    # Initial AuditLog entry
    if db.query(AuditLog).count() == 0:
        db.add(
            AuditLog(
                actor_email="system@upishield.local",
                actor_role="system",
                action="SYSTEM_INITIALIZED",
                target_type="DATABASE",
                target_id="upi_shield",
                details={"mode": "portfolio_demo", "note": "Synthetic seed data verified"},
            )
        )
        db.commit()


def seed_database():
    print("=== Initializing UPI SHIELD Database Tables ===")
    Base.metadata.create_all(bind=engine)
    run_schema_upgrades(engine)
    db = SessionLocal()

    try:
        existing_user = db.query(User).filter(User.email == "admin@upishield.demo").first()
        if existing_user:
            _ensure_supplementary_data(db)
            print("[DB] Database already seeded. Supplementary tables verified.")
            return

        print("[DB] Seeding Core Demo Accounts (bcrypt)...")
        admin = User(
            email="admin@upishield.demo",
            full_name="Cyber Threat Admin",
            phone_number="+91 99000 00001",
            hashed_password=get_password_hash("Admin@123"),
            role="admin",
            is_active=True,
            is_demo=True,
        )
        user = User(
            email="user@upishield.demo",
            full_name="Priya Sharma",
            phone_number="+91 99000 00002",
            hashed_password=get_password_hash("User@123"),
            role="user",
            is_active=True,
            is_demo=True,
        )
        db.add(admin)
        db.add(user)
        db.commit()
        db.refresh(user)

        profile = DeviceProfile(
            user_id=user.id,
            device_fingerprint="Pixel_7_Pro_Trusted",
            avg_transaction_amount=450.0,
            typical_start_hour=8,
            typical_end_hour=22,
            typical_recipients=["swiggy@icici", "dmart.retail@hdfcbank", "milk@okaxis", "friend@upi"],
            typical_locations=["Bengaluru, IN", "Indiranagar, Bengaluru"],
        )
        db.add(profile)

        # Avoid slow 1000x bcrypt rounds during fresh seeding by reusing one hash for synthetic-only demo profiles
        print("[DB] Seeding 1,000 Synthetic Users...")
        synthetic_pw_hash = get_password_hash("DemoUser@123")
        synthetic_users = []
        first_names = ["Aarav", "Vihaan", "Aditya", "Sai", "Reyansh", "Ananya", "Diya", "Isha", "Saanvi", "Myra", "Rohan", "Sneha", "Kavya", "Rahul", "Naveen", "Pooja"]
        last_names = ["Sharma", "Verma", "Patel", "Reddy", "Iyer", "Nair", "Rao", "Hegde", "Deshmukh", "Kulkarni", "Singh", "Gupta"]
        rng = random.Random(42)

        for i in range(1, 1001):
            fn = rng.choice(first_names)
            ln = rng.choice(last_names)
            synthetic_users.append(
                User(
                    email=f"{fn.lower()}.{ln.lower()}{i}@example.demo",
                    full_name=f"{fn} {ln}",
                    phone_number=f"+91 98{rng.randint(10000000, 99999999)}",
                    hashed_password=synthetic_pw_hash,
                    role="user",
                    is_active=True,
                    is_demo=True,
                )
            )
        db.bulk_save_objects(synthetic_users)
        db.commit()

        print("[DB] Seeding 200+ Synthetic UPI Identifiers...")
        upis = []
        for s_upi in SUSPICIOUS_UPIS:
            upis.append(
                UPIIdentifier(
                    upi_id=s_upi,
                    display_name=s_upi.split("@")[0].replace(".", " ").title(),
                    handle=s_upi.split("@")[1],
                    risk_score=round(rng.uniform(78.0, 94.0), 1),
                    risk_status="HIGH_RISK",
                    report_count=rng.randint(8, 22),
                    connected_entities_count=rng.randint(4, 10),
                    verified_merchant=False,
                    notes="SYNTHETIC DEMO: Flagged in sample community phishing reports.",
                    is_demo=True,
                )
            )

        safe_merchants = [
            ("swiggy@icici", "Swiggy Delivery", "icici", 2.0, "SAFE", True),
            ("zomato@hdfcbank", "Zomato Online", "hdfcbank", 2.0, "SAFE", True),
            ("dmart.retail@hdfcbank", "DMart Supermarket", "hdfcbank", 2.0, "SAFE", True),
            ("amazon.pay@apl", "Amazon Pay India", "apl", 3.0, "SAFE", True),
            ("flipkart.payments@axis", "Flipkart Internet", "axis", 3.0, "SAFE", True),
            ("ola.cabs@icici", "Ola Cabs Mobility", "icici", 2.0, "SAFE", True),
            ("uber.india@okaxis", "Uber Rides India", "okaxis", 2.0, "SAFE", True),
        ]
        for m_upi, name, h, r, st, ver in safe_merchants:
            upis.append(
                UPIIdentifier(
                    upi_id=m_upi,
                    display_name=name,
                    handle=h,
                    risk_score=r,
                    risk_status=st,
                    report_count=0,
                    connected_entities_count=1,
                    verified_merchant=ver,
                    notes="SYNTHETIC DEMO: Sample verified merchant VPA.",
                    is_demo=True,
                )
            )

        for i in range(1, 190):
            handle = rng.choice(["okhdfcbank", "okaxis", "oksbi", "ybl", "paytm"])
            u_name = f"user_{i}_{rng.randint(10, 99)}"
            is_risky = rng.random() < 0.15
            r_score = rng.uniform(60.0, 90.0) if is_risky else rng.uniform(2.0, 25.0)
            upis.append(
                UPIIdentifier(
                    upi_id=f"{u_name}@{handle}",
                    display_name=u_name.replace("_", " ").title(),
                    handle=handle,
                    risk_score=round(r_score, 1),
                    risk_status="HIGH_RISK" if r_score >= 70 else ("SUSPICIOUS" if r_score >= 30 else "SAFE"),
                    report_count=rng.randint(3, 12) if is_risky else 0,
                    connected_entities_count=rng.randint(2, 6) if is_risky else 1,
                    verified_merchant=False,
                    notes="SYNTHETIC DEMO DATA.",
                    is_demo=True,
                )
            )
        db.bulk_save_objects(upis)
        db.commit()

        print("[DB] Seeding 500+ Labeled Multilingual Scam Messages...")
        raw_msgs = generate_synthetic_messages(count=550)
        messages = [
            ScamMessage(
                message_text=m["message"],
                language=m["language"],
                scam_type=m["scam_type"],
                is_scam=bool(m["is_scam"]),
                confidence=0.90 if m["is_scam"] else 0.92,
                indicators=["Urgency", "Payment Request"] if m["is_scam"] else ["Legitimate Transaction"],
            )
            for m in raw_msgs
        ]
        db.bulk_save_objects(messages)
        db.commit()

        print("[DB] Seeding 5,000 Synthetic Transactions...")
        now = datetime.utcnow()
        txns = []
        recipients_pool = [u.upi_id for u in upis[:30]]
        for i in range(1, 5001):
            is_anom = rng.random() < 0.08
            amount = float(rng.randint(25000, 85000)) if is_anom else float(rng.choice([rng.randint(40, 800), rng.randint(200, 2500)]))
            hour = rng.choice([1, 2, 3, 4]) if is_anom else rng.randint(8, 22)
            days_ago = rng.randint(0, 30)
            t_time = now - timedelta(days=days_ago, hours=now.hour - hour, minutes=rng.randint(0, 59))
            recip = rng.choice(recipients_pool)
            r_score = rng.uniform(72.0, 95.0) if is_anom else rng.uniform(2.0, 25.0)
            cat = "HIGH" if r_score >= 70 else ("SUSPICIOUS" if r_score >= 30 else "LOW")
            txns.append(
                Transaction(
                    transaction_ref=f"UPI-SIM-{100000 + i}",
                    user_id=user.id,
                    sender_upi="user@upishield.demo",
                    recipient_upi=recip,
                    recipient_name=recip.split("@")[0].title(),
                    amount=amount,
                    currency="INR",
                    transaction_type="P2P" if is_anom else rng.choice(["P2P", "P2M", "QR"]),
                    payment_description="Synthetic demo transaction",
                    timestamp=t_time,
                    location="Kolkata, IN" if is_anom else "Bengaluru, IN",
                    device_id="Unknown_Device_X9" if is_anom else "Pixel_7_Pro_Trusted",
                    is_flagged=is_anom,
                    risk_score=round(r_score, 1),
                    risk_category=cat,
                    anomaly_indicators=["High Amount", "Nocturnal Window", "New Recipient"] if is_anom else [],
                    status="FLAGGED" if is_anom else "COMPLETED",
                    is_demo=True,
                )
            )
        db.bulk_save_objects(txns)
        db.commit()

        print("[DB] Seeding 100+ Fraud Network Relationships...")
        graph_data = generate_fraud_graph_data()
        relationships = [
            FraudRelationship(
                source_type="NODE",
                source_id=edge["source"],
                target_type="NODE",
                target_id=edge["target"],
                relationship_type=edge["relation"],
                risk_weight=edge["risk_weight"],
            )
            for edge in graph_data["edges"]
        ]
        for _ in range(95):
            s = rng.choice(graph_data["nodes"])["id"]
            t = rng.choice(graph_data["nodes"])["id"]
            if s != t:
                relationships.append(
                    FraudRelationship(
                        source_type="NODE",
                        source_id=s,
                        target_type="NODE",
                        target_id=t,
                        relationship_type=rng.choice(["TRANSFERS_TO", "SHARED_IP", "LINKED_DEVICE", "CO_REPORTED"]),
                        risk_weight=round(rng.uniform(0.3, 0.9), 2),
                    )
                )
        db.bulk_save_objects(relationships)
        db.commit()

        alerts = [
            Alert(severity="HIGH", title="Fake KYC Phishing Surge (Synthetic)", description="Sample alert: high frequency of SMS targeting SBI YONO users requesting ₹10 verification fee.", related_entity="sbi.helpline.nodal@ybl"),
            Alert(severity="HIGH", title="Suspicious VPA Active in Electricity Scams (Synthetic)", description="Sample alert: fake utility officer demanding urgent UPI settlement under threat of power cutoff.", related_entity="electricity.bill.desk99@paytm"),
            Alert(severity="MEDIUM", title="Nocturnal Transfer Anomaly Intercepted (Synthetic)", description="Sample alert: ₹45,000 transfer attempted at 03:15 AM flagged for step-up verification.", related_entity="rajesh123@upi"),
            Alert(severity="LOW", title="Sample Merchant Allowlist Refreshed", description="Sample metadata updated for retail merchant payment identifiers.", related_entity="DEMO-ALLOWLIST"),
        ]
        db.bulk_save_objects(alerts)
        db.commit()

        _ensure_supplementary_data(db)
        print("=== Database Seeding Complete! Demo accounts: admin@upishield.demo & user@upishield.demo ===")
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
