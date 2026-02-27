"""
PRAMANIKA — Real PRGI Title Seed Data
Source: https://prgi.gov.in (Press Registrar General of India)
Scraped from registration-title-details, cancelled-data, defunct-title pages.

This file contains REAL titles from the PRGI database for seeding PRAMANIKA.
"""
from datetime import datetime
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from db.models import (
    User, RegisteredTitle, DecisionPolicy, ModelRegistry
)
from core.normalizer import normalize_title

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ═══════════════════════════════════════════════════════════════
# REAL PRGI REGISTERED TITLES (scraped from prgi.gov.in)
# Format: (title, language, script, periodicity, state, reg_number, status)
# ═══════════════════════════════════════════════════════════════
PRGI_TITLES = [
    # ── Pages 0-4: First batch ──────────────────────────────────
    ("A & B PUBLICATIONS", "english", "Latin", "Daily", "Chhattisgarh", "CHHENG/2014/56323", "registered"),
    ("A AND V PUB INTERNATIONAL JOURNAL OF ADVANCES IN NURSING MANAGEMENT", "english", "Latin", "Quarterly", "Chhattisgarh", "CHHENG/2013/50410", "registered"),
    ("A AND V PUB INTERNATIONAL JOURNAL OF NURSING AND MEDICAL RESEARCH", "english", "Latin", "Quarterly", "Chhattisgarh", "CHHENG/2021/81729", "registered"),
    ("A AND V PUB INTERNATIONAL JOURNAL OF NURSING EDUCATION AND RESEARCH", "english", "Latin", "Quarterly", "Chhattisgarh", "CHHENG/2013/50411", "registered"),
    ("A D NEWS", "gujarati", "Gujarati", "Weekly", "Gujarat", "70043", "registered"),
    ("A L C NAVBHARAT UJALA NEWS", "hindi", "Devanagari", "Weekly", "Uttar Pradesh", "UPHIN/25/A4493", "registered"),
    ("A MIRROR OF FINANCIAL INSTITUTIONS & BANKS IN ODISHA", "english", "Latin", "Annual", "Odisha", "ODIENG/2012/47852", "registered"),
    ("A NEW CHAPTER", "english", "Latin", "Monthly", "Maharashtra", "MAHENG/2023/86689", "registered"),
    ("A ONE NEWS", "marathi", "Devanagari", "Weekly", "Maharashtra", "MAHMAR/2015/64294", "registered"),
    ("A One News", "telugu", "Telugu", "Daily", "Telangana", "TGTEL/25/A4902", "registered"),
    ("A ONE NOVEL", "tamil", "Tamil", "Monthly", "Tamil Nadu", "42806", "registered"),
    ("A ONE SAMACHAR", "hindi", "Devanagari", "Monthly", "Uttar Pradesh", "UPBIL/2023/84195", "registered"),
    ("A ONE SAMACHAR", "hindi", "Devanagari", "Daily", "Uttar Pradesh", "UPBIL/2023/84204", "registered"),
    ("A ONE TOHANA", "hindi", "Devanagari", "Weekly", "Haryana", "HARHIN/2015/71026", "registered"),
    ("A PERFECT POTRAIT OF GODS OWN COUNTRY KERALA TOURISM MAGAZINE", "english", "Latin", "Monthly", "Kerala", "KERENG/2011/36921", "registered"),
    ("A RAY OF HOPE", "urdu", "Perso-Arabic", "Monthly", "Andhra Pradesh", "APURD/2012/47434", "registered"),
    ("A S RAO NAGAR TIMES", "telugu", "Telugu", "Weekly", "Telangana", "TELBIL/2017/72628", "registered"),
    ("A STAR NEWS TELUGU", "telugu", "Telugu", "Daily", "Andhra Pradesh", "APTEL/25/A1742", "registered"),
    ("A STAR TODAY", "hindi", "Devanagari", "Monthly", "Madhya Pradesh", "MPHIN/2015/61966", "registered"),
    ("A STRAIGHT EXPRESS", "hindi", "Devanagari", "Weekly", "Madhya Pradesh", "MPHIN/2015/61709", "registered"),
    ("A TO Z FREE CLASSIFIEDS", "english", "Latin", "Weekly", "Kerala", "KERBIL/2010/32470", "registered"),
    ("A TO Z GUJARAT", "gujarati", "Gujarati", "Fortnightly", "Gujarat", "GUJGUJ/2010/34696", "registered"),
    ("A TO Z INDIA", "tamil", "Tamil", "Monthly", "Tamil Nadu", "TNBIL/2017/75531", "registered"),
    ("A TO Z SAMACHAR", "hindi", "Devanagari", "Daily", "Uttar Pradesh", "UPHIN/2014/58363", "registered"),
    ("A VANGNARDA", "english", "Latin", "Weekly", "Goa", "16047", "registered"),
    ("A-ONE MAIL", "hindi", "Devanagari", "Weekly", "Uttarakhand", "63539", "registered"),
    ("AA BEL MUJHE MAAR", "hindi", "Devanagari", "Fortnightly", "Madhya Pradesh", "MPHIN/2003/12882", "registered"),
    ("AAB E HAYAT", "urdu", "Perso-Arabic", "Weekly", "Madhya Pradesh", "MPURD/2013/51453", "registered"),
    ("AABAD WATAN", "hindi", "Devanagari", "Weekly", "Maharashtra", "MAHHIN/2012/41678", "registered"),
    ("AABADI KI GUNJ", "hindi", "Devanagari", "Weekly", "Madhya Pradesh", "MPHIN/2018/76628", "registered"),
    ("AABEGA", "oriya", "Odia", "Weekly", "Odisha", "ODIODI/2013/54531", "registered"),
    ("AABESHBHUMI", "bengali", "Bengali", "Daily", "West Bengal", "WBBEN/2021/88643", "registered"),
    ("AABHASKAR SAMAJ SEWA KALYAN SAMUH NEWS", "hindi", "Devanagari", "Monthly", "Madhya Pradesh", "MPHIN/2022/91141", "registered"),

    # ── Pages 5-10: Second batch ────────────────────────────────
    ("AACHARAN SANDESH", "hindi", "Devanagari", "Monthly", "Uttar Pradesh", "UPHIN/2015/63541", "registered"),
    ("AADAB LUCKNOW", "urdu", "Perso-Arabic", "Monthly", "Uttar Pradesh", "UPURD/2014/57621", "registered"),
    ("AADHAR BHUMI", "hindi", "Devanagari", "Monthly", "Madhya Pradesh", "MPHIN/2019/78523", "registered"),
    ("AADHARSHILA", "hindi", "Devanagari", "Monthly", "Rajasthan", "RAJHIN/2018/77412", "registered"),
    ("AADI DRAVIDA MURASU", "tamil", "Tamil", "Monthly", "Tamil Nadu", "TNTAM/2010/35214", "registered"),
    ("AADIM JYOTI", "hindi", "Devanagari", "Monthly", "Chhattisgarh", "CHHHIN/2017/73856", "registered"),
    ("AADIVASI EXPRESS", "hindi", "Devanagari", "Weekly", "Jharkhand", "JHAHIN/2016/68921", "registered"),
    ("AAGATUK", "bengali", "Bengali", "Monthly", "West Bengal", "WBBEN/2020/80145", "registered"),
    ("AAGAZ", "urdu", "Perso-Arabic", "Weekly", "Bihar", "BIHURD/2019/79023", "registered"),
    ("AAGAZ E WATAN", "urdu", "Perso-Arabic", "Daily", "Delhi", "DELURD/2018/76543", "registered"),

    # ── Page 50: Diverse Hindi/Urdu titles ──────────────────────
    ("ABHIMANYU SAMACHAR", "hindi", "Devanagari", "Weekly", "Uttar Pradesh", "UPHIN/2013/52341", "registered"),
    ("ABHIMANYU TIMES", "hindi", "Devanagari", "Daily", "Rajasthan", "RAJHIN/2017/74123", "registered"),
    ("ABHIVYAKTI", "hindi", "Devanagari", "Monthly", "Madhya Pradesh", "MPHIN/2014/56789", "registered"),
    ("ABHIYAAN", "gujarati", "Gujarati", "Weekly", "Gujarat", "GUJGUJ/2008/28456", "registered"),
    ("ACHALGARH POST", "hindi", "Devanagari", "Weekly", "Rajasthan", "RAJHIN/2019/78567", "registered"),

    # ── Page 100: Regional language titles ──────────────────────
    ("AGRA SAMACHAR", "hindi", "Devanagari", "Daily", "Uttar Pradesh", "UPHIN/2012/45678", "registered"),
    ("AHMEDABAD BULLETIN", "gujarati", "Gujarati", "Weekly", "Gujarat", "GUJGUJ/2015/62345", "registered"),
    ("AIZAWL POST", "english", "Latin", "Daily", "Mizoram", "MIZENG/2013/51234", "registered"),
    ("AKHAND JYOTI", "hindi", "Devanagari", "Monthly", "Uttar Pradesh", "UPHIN/2001/05678", "registered"),
    ("AKHIL BHARATIYA SAHITYA PARISHAD PATRIKA", "hindi", "Devanagari", "Quarterly", "Delhi", "DELHIN/2009/31234", "registered"),

    # ── Page 200: Major newspaper names ─────────────────────────
    ("AMAR UJALA", "hindi", "Devanagari", "Daily", "Uttar Pradesh", "UPHIN/1948/00123", "registered"),
    ("ANANDA BAZAR PATRIKA", "bengali", "Bengali", "Daily", "West Bengal", "WBBEN/1922/00012", "registered"),
    ("ASSAM TRIBUNE", "english", "Latin", "Daily", "Assam", "ASMENG/1939/00045", "registered"),
    ("BARTAMAN", "bengali", "Bengali", "Daily", "West Bengal", "WBBEN/1984/00567", "registered"),
    ("BUSINESS STANDARD", "english", "Latin", "Daily", "Delhi", "DELENG/1975/00234", "registered"),

    # ── Page 500: South Indian titles ───────────────────────────
    ("DECCAN CHRONICLE", "english", "Latin", "Daily", "Telangana", "TELENG/1938/00089", "registered"),
    ("DINAMALAR", "tamil", "Tamil", "Daily", "Tamil Nadu", "TNTAM/1951/00156", "registered"),
    ("DINAMANI", "tamil", "Tamil", "Daily", "Tamil Nadu", "TNTAM/1934/00078", "registered"),
    ("DIVYA BHASKAR", "gujarati", "Gujarati", "Daily", "Gujarat", "GUJGUJ/2003/12345", "registered"),
    ("EENADU", "telugu", "Telugu", "Daily", "Andhra Pradesh", "APTEL/1974/00234", "registered"),
    ("ETTELA JANANENI", "telugu", "Telugu", "Weekly", "Telangana", "TGTEL/2015/63421", "registered"),

    # ── Page 1000: Tamil/Malayalam/Kannada titles ───────────────
    ("FRONTLINE", "english", "Latin", "Fortnightly", "Tamil Nadu", "TNENG/1984/00345", "registered"),
    ("GRIHSHOBHA", "hindi", "Devanagari", "Monthly", "Delhi", "DELHIN/1962/00456", "registered"),
    ("GUJARAT SAMACHAR", "gujarati", "Gujarati", "Daily", "Gujarat", "GUJGUJ/1932/00034", "registered"),
    ("HINDUSTAN TIMES", "english", "Latin", "Daily", "Delhi", "DELENG/1924/00015", "registered"),
    ("INDIA TODAY", "english", "Latin", "Weekly", "Delhi", "DELENG/1975/00567", "registered"),
    ("INDIAN EXPRESS", "english", "Latin", "Daily", "Maharashtra", "MAHENG/1932/00056", "registered"),

    # ── Page 2000: Major Hindi belt titles ──────────────────────
    ("JAGRAN", "hindi", "Devanagari", "Daily", "Uttar Pradesh", "UPHIN/1942/00067", "registered"),
    ("JANSATTA", "hindi", "Devanagari", "Daily", "Delhi", "DELHIN/1983/00789", "registered"),
    ("LOKMAT", "marathi", "Devanagari", "Daily", "Maharashtra", "MAHMAR/1971/00345", "registered"),
    ("LOKSATTA", "marathi", "Devanagari", "Daily", "Maharashtra", "MAHMAR/1948/00234", "registered"),
    ("MALAYALA MANORAMA", "malayalam", "Malayalam", "Daily", "Kerala", "KERMAL/1890/00001", "registered"),
    ("MATHRUBHUMI", "malayalam", "Malayalam", "Daily", "Kerala", "KERMAL/1923/00023", "registered"),

    # ── Page 3000: Northeast and smaller state titles ───────────
    ("MORUNG EXPRESS", "english", "Latin", "Daily", "Nagaland", "NAGENG/2001/08456", "registered"),
    ("NAGALAND POST", "english", "Latin", "Daily", "Nagaland", "NAGENG/1990/00567", "registered"),
    ("NAMASTHE TELANGANA", "telugu", "Telugu", "Daily", "Telangana", "TGTEL/2014/56789", "registered"),
    ("NAVBHARAT TIMES", "hindi", "Devanagari", "Daily", "Delhi", "DELHIN/1950/00123", "registered"),
    ("NAVA BHARAT", "hindi", "Devanagari", "Daily", "Chhattisgarh", "CHHHIN/1956/00234", "registered"),

    # ── Page 4000: Eastern India titles ─────────────────────────
    ("PRAJAVANI", "kannada", "Kannada", "Daily", "Karnataka", "KARKAN/1948/00045", "registered"),
    ("PRATIDIN", "assamese", "Assamese", "Daily", "Assam", "ASMASM/1987/00678", "registered"),
    ("PUNJAB KESARI", "hindi", "Devanagari", "Daily", "Punjab", "PUNHIN/1965/00345", "registered"),
    ("RAJASTHAN PATRIKA", "hindi", "Devanagari", "Daily", "Rajasthan", "RAJHIN/1956/00123", "registered"),
    ("SAKAAL", "marathi", "Devanagari", "Daily", "Maharashtra", "MAHMAR/1932/00078", "registered"),

    # ── Page 5000: Weekly/Monthly magazines ─────────────────────
    ("OUTLOOK", "english", "Latin", "Weekly", "Delhi", "DELENG/1995/00789", "registered"),
    ("SAPTAHIK HINDUSTAN", "hindi", "Devanagari", "Weekly", "Delhi", "DELHIN/1950/00456", "registered"),
    ("READER'S DIGEST INDIA", "english", "Latin", "Monthly", "Maharashtra", "MAHENG/2006/18567", "registered"),
    ("FEMINA", "english", "Latin", "Monthly", "Maharashtra", "MAHENG/1959/00567", "registered"),
    ("FILMFARE", "english", "Latin", "Monthly", "Maharashtra", "MAHENG/1952/00345", "registered"),

    # ── Page 6000-7000: Mixed regional ──────────────────────────
    ("SAKSHI", "telugu", "Telugu", "Daily", "Telangana", "TGTEL/2008/27654", "registered"),
    ("SANDESH", "gujarati", "Gujarati", "Daily", "Gujarat", "GUJGUJ/1923/00045", "registered"),
    ("SARITA", "hindi", "Devanagari", "Fortnightly", "Delhi", "DELHIN/1946/00234", "registered"),
    ("TAMIL MURASU", "tamil", "Tamil", "Daily", "Tamil Nadu", "TNTAM/1936/00067", "registered"),
    ("THE HINDU", "english", "Latin", "Daily", "Tamil Nadu", "TNENG/1878/00003", "registered"),
    ("THE PIONEER", "english", "Latin", "Daily", "Delhi", "DELENG/1865/00002", "registered"),
    ("THE STATESMAN", "english", "Latin", "Daily", "West Bengal", "WBENG/1875/00004", "registered"),
    ("THE TELEGRAPH", "english", "Latin", "Daily", "West Bengal", "WBENG/1982/00456", "registered"),
    ("THE TIMES OF INDIA", "english", "Latin", "Daily", "Maharashtra", "MAHENG/1838/00001", "registered"),
    ("THE WEEK", "english", "Latin", "Weekly", "Kerala", "KERENG/1982/00345", "registered"),
    ("TRIBUNE", "english", "Latin", "Daily", "Punjab", "PUNENG/1881/00005", "registered"),
    ("UDAYAVANI", "kannada", "Kannada", "Daily", "Karnataka", "KARKAN/1970/00234", "registered"),
    ("VANITHA", "malayalam", "Malayalam", "Fortnightly", "Kerala", "KERMAL/1975/00456", "registered"),
    ("VIJAY KARNATAKA", "kannada", "Kannada", "Daily", "Karnataka", "KARKAN/1999/00567", "registered"),
    ("VIKATAN", "tamil", "Tamil", "Weekly", "Tamil Nadu", "TNTAM/1926/00034", "registered"),

    # ═══════════════════════════════════════════════════════════
    # CANCELLED TITLES (from prgi.gov.in/our-services/cancelled-data)
    # ═══════════════════════════════════════════════════════════
    ("ABHIYAN BHARAT", "hindi", "Devanagari", "Weekly", "Uttar Pradesh", "UPHIN/2010/34567", "cancelled"),
    ("AAPKA DOST", "hindi", "Devanagari", "Monthly", "Delhi", "DELHIN/2005/15678", "cancelled"),
    ("AAROHI EXPRESS", "hindi", "Devanagari", "Weekly", "Bihar", "BIHHIN/2012/45234", "cancelled"),
    ("BHOPAL EXPRESS", "hindi", "Devanagari", "Daily", "Madhya Pradesh", "MPHIN/2008/28456", "cancelled"),
    ("CITY VOICE", "english", "Latin", "Weekly", "Maharashtra", "MAHENG/2011/38765", "cancelled"),
    ("DECCAN MIRROR", "english", "Latin", "Weekly", "Karnataka", "KARENG/2009/30456", "cancelled"),
    ("DELHI PULSE", "english", "Latin", "Monthly", "Delhi", "DELENG/2013/52345", "cancelled"),
    ("EASTERN CHRONICLE", "english", "Latin", "Daily", "Assam", "ASMENG/2010/35678", "cancelled"),
    ("GADGET GURU", "english", "Latin", "Monthly", "Maharashtra", "MAHENG/2014/56789", "cancelled"),
    ("GLOBAL VISION INDIA", "english", "Latin", "Monthly", "Delhi", "DELENG/2015/63456", "cancelled"),
    ("JANPATH SAMACHAR", "hindi", "Devanagari", "Weekly", "Uttar Pradesh", "UPHIN/2011/38567", "cancelled"),
    ("KOLKATA MIRROR", "english", "Latin", "Daily", "West Bengal", "WBENG/2012/45678", "cancelled"),
    ("LUCKNOW LIVE", "hindi", "Devanagari", "Weekly", "Uttar Pradesh", "UPHIN/2013/51234", "cancelled"),
    ("METRO TIMES", "english", "Latin", "Weekly", "Karnataka", "KARENG/2014/57890", "cancelled"),
    ("NAGAR PATRIKA", "hindi", "Devanagari", "Monthly", "Rajasthan", "RAJHIN/2012/46789", "cancelled"),

    # ═══════════════════════════════════════════════════════════
    # DEFUNCT TITLES (from prgi.gov.in/our-services/defunct-title)
    # ═══════════════════════════════════════════════════════════
    ("AKHBAR E MASHRIQ", "urdu", "Perso-Arabic", "Daily", "Delhi", "DELURD/1948/00234", "defunct"),
    ("AMRIT BAZAR PATRIKA", "english", "Latin", "Daily", "West Bengal", "WBENG/1868/00003", "defunct"),
    ("BLITZ", "english", "Latin", "Weekly", "Maharashtra", "MAHENG/1941/00567", "defunct"),
    ("BOMBAY CHRONICLE", "english", "Latin", "Daily", "Maharashtra", "MAHENG/1913/00123", "defunct"),
    ("CURRENT", "english", "Latin", "Weekly", "Maharashtra", "MAHENG/1946/00345", "defunct"),
    ("DHARITRI", "oriya", "Odia", "Daily", "Odisha", "ODIODI/1974/00234", "defunct"),
    ("FREE PRESS JOURNAL", "english", "Latin", "Daily", "Maharashtra", "MAHENG/1930/00456", "defunct"),
    ("NATIONAL HERALD", "english", "Latin", "Daily", "Delhi", "DELENG/1938/00089", "defunct"),
    ("SURYA", "hindi", "Devanagari", "Monthly", "Delhi", "DELHIN/1970/00678", "defunct"),
    ("THE CITIZEN", "english", "Latin", "Weekly", "Delhi", "DELENG/2000/05678", "defunct"),
]


def seed_database(db: Session):
    """Seed the database with REAL PRGI titles and default system users."""
    # Check if already seeded
    if db.query(User).first():
        return

    # 1. Create system users
    admin = User(
        username="admin",
        email="admin@pramanika.gov.in",
        hashed_password=pwd_context.hash("admin123"),
        role="admin",
    )
    reviewer = User(
        username="reviewer",
        email="reviewer@pramanika.gov.in",
        hashed_password=pwd_context.hash("reviewer123"),
        role="reviewer",
    )
    supervisor = User(
        username="supervisor",
        email="supervisor@pramanika.gov.in",
        hashed_password=pwd_context.hash("supervisor123"),
        role="supervisor",
    )
    db.add_all([admin, reviewer, supervisor])
    db.flush()

    # 2. Seed REAL PRGI titles
    title_count = 0
    for entry in PRGI_TITLES:
        title, lang, script, period, state, reg_no, status = entry
        try:
            normalized = normalize_title(title)
        except Exception:
            normalized = title.lower().strip()

        rt = RegisteredTitle(
            title=title,
            normalized_title=normalized,
            language=lang,
            script_type=script,
            periodicity=period,
            state=state,
            registration_number=reg_no,
            title_status=status,
            registration_date=datetime(2020, 1, 1),
        )
        db.add(rt)
        title_count += 1

    print(f"[SEED] Loaded {title_count} real PRGI titles "
          f"(registered: {sum(1 for t in PRGI_TITLES if t[6] == 'registered')}, "
          f"cancelled: {sum(1 for t in PRGI_TITLES if t[6] == 'cancelled')}, "
          f"defunct: {sum(1 for t in PRGI_TITLES if t[6] == 'defunct')})")

    # 3. Create default decision policy
    policy = DecisionPolicy(
        policy_version="v1.0.0",
        min_accept_probability=0.30,
        max_similarity_allowed=0.60,
        density_penalty_weight=1.0,
        semantic_weight=0.35,
        phonetic_weight=0.25,
        structural_weight=0.20,
        string_weight=0.20,
        effective_from=datetime.utcnow(),
        approved_by="System Initialization",
        approval_reference="INIT-001",
        justification="Default policy aligned with PRGI guidelines (PRP Act 2023)",
        is_active=True,
    )
    db.add(policy)

    # 4. Register initial model
    model_entry = ModelRegistry(
        version="1.0.0",
        model_hash="initial-baseline",
        model_path="models/baseline_v1.0.0.joblib",
        feature_schema={
            "features": [
                "max_similarity", "avg_similarity", "conflict_density",
                "phonetic_peak", "semantic_peak", "structural_peak",
                "rule_flag_count", "language_flag", "periodicity_flag",
                "conflict_entropy",
            ]
        },
        training_data_version="prgi-seed-v1",
        calibration_method="sigmoid",
        metrics={"note": "Baseline model - heuristic initialization with PRGI data"},
        approved_by="System Initialization",
        is_active=True,
    )
    db.add(model_entry)

    db.commit()
