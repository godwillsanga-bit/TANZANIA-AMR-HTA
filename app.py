from datetime import datetime
import hashlib
import io
import json
import os
import secrets
import sqlite3
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Tanzania National AMR HTA & One Health",
    page_icon="🇹🇿",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;600&display=swap');

      html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        color: #0f2421;
      }
      code, pre {
        font-family: 'JetBrains Mono', monospace;
        font-variant-numeric: tabular-nums;
      }
      .stApp {
        background:
          radial-gradient(circle at 8% 0%, rgba(15, 110, 92, 0.10), transparent 36%),
          radial-gradient(circle at 92% 6%, rgba(242, 183, 5, 0.09), transparent 32%),
          #f3f7f6;
      }
      .block-container {
        padding-top: 1.1rem;
        padding-bottom: 3rem;
        max-width: 1420px;
      }
      .hero-glass {
        background: linear-gradient(125deg, #093d33 0%, #0f6e5c 52%, #154e73 100%);
        color: #ffffff;
        padding: 20px 24px;
        border-radius: 18px;
        border: 1px solid rgba(255, 255, 255, 0.16);
        border-bottom: 4px solid #f2b705;
        box-shadow: 0 14px 34px rgba(9, 61, 51, 0.18);
        margin-bottom: 14px;
      }
      .hero-eyebrow {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #ffe07d;
        background: rgba(255, 255, 255, 0.12);
        padding: 4px 10px;
        border-radius: 999px;
        margin-bottom: 8px;
      }
      .hero-glass h1 {
        margin: 0 0 6px 0;
        font-size: 1.62rem;
        font-weight: 800;
        letter-spacing: -0.02em;
        color: #ffffff;
      }
      .hero-meta {
        margin: 0;
        font-size: 0.85rem;
        color: #e2f5ef;
        line-height: 1.45;
      }
      .control-shell {
        background: rgba(255, 255, 255, 0.92);
        backdrop-filter: blur(10px);
        border: 1px solid #d7e6e2;
        border-radius: 16px;
        padding: 14px 18px 8px 18px;
        box-shadow: 0 6px 20px rgba(15, 36, 33, 0.05);
        margin-bottom: 14px;
      }
      .kpi-grid {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 12px;
        margin-bottom: 12px;
      }
      @media (max-width: 1050px) {
        .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      }
      .kpi-card {
        background: linear-gradient(160deg, #ffffff 0%, #f5fbf9 100%);
        border: 1px solid #d4e6e1;
        border-top: 4px solid #0f6e5c;
        border-radius: 15px;
        padding: 14px 16px;
        box-shadow: 0 6px 18px rgba(15, 36, 33, 0.05);
        min-width: 0;
      }
      .kpi-card.amber { border-top-color: #d97706; }
      .kpi-card.blue  { border-top-color: #154e73; }
      .kpi-card.rose  { border-top-color: #be123c; }
      .kpi-title {
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #48655e;
        margin-bottom: 6px;
      }
      .kpi-value {
        font-family: 'JetBrains Mono', monospace;
        font-size: 1.18rem;
        font-weight: 700;
        color: #092c25;
        line-height: 1.25;
        word-break: break-word;
      }
      .kpi-sub {
        margin-top: 6px;
        font-size: 0.8rem;
        font-weight: 600;
        color: #2f524a;
        font-variant-numeric: tabular-nums;
      }
      .aware-strip {
        display: grid;
        grid-template-columns: repeat(5, minmax(0, 1fr));
        gap: 10px;
        margin: 8px 0 16px 0;
      }
      @media (max-width: 1100px) {
        .aware-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      }
      .aware-pill {
        background: #ffffff;
        border: 1px solid #dce8e4;
        border-radius: 12px;
        padding: 10px 14px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        box-shadow: 0 2px 8px rgba(15, 36, 33, 0.03);
      }
      .pill-access { border-left: 4px solid #16a34a; }
      .pill-watch  { border-left: 4px solid #d97706; }
      .pill-reserve{ border-left: 4px solid #dc2626; }
      .pill-label  { font-size: 0.76rem; font-weight: 700; color: #36504a; }
      .pill-val    { font-family: 'JetBrains Mono', monospace; font-size: 0.9rem; font-weight: 700; }
      .lay-card {
        background: #ffffff;
        border: 1px solid #d4e6e1;
        border-left: 6px solid #0f6e5c;
        border-radius: 16px;
        padding: 18px 22px;
        margin-top: 12px;
        box-shadow: 0 6px 18px rgba(15, 36, 33, 0.05);
      }
      .rec-card {
        background: linear-gradient(120deg, #fffbeb 0%, #fef3c7 100%);
        border: 1px solid #f59e0b;
        border-left: 6px solid #b45309;
        border-radius: 16px;
        padding: 16px 20px;
        margin-top: 12px;
        color: #451a03;
      }
      .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        background: #e7f0ed;
        padding: 6px;
        border-radius: 14px;
        border: 1px solid #d2e2dd;
      }
      .stTabs [data-baseweb="tab"] {
        height: 40px;
        border-radius: 10px;
        padding: 0 16px;
        font-weight: 600;
        color: #35524b;
        background: transparent;
      }
      .stTabs [aria-selected="true"] {
        background: #ffffff !important;
        color: #094d40 !important;
        box-shadow: 0 3px 10px rgba(9, 77, 64, 0.12);
      }
      .stButton > button[kind="primary"], .stDownloadButton > button {
        background: linear-gradient(120deg, #0b5d4e 0%, #15803d 100%);
        color: #ffffff;
        border: none;
        border-radius: 10px;
        font-weight: 600;
        box-shadow: 0 4px 12px rgba(11, 93, 78, 0.2);
      }
      [data-testid="stDataFrame"], [data-testid="stTable"] {
        border-radius: 12px;
        overflow: hidden;
        border: 1px solid #d8e6e2;
        background: #ffffff;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

DB_PATH = os.environ.get("AMR_DB_PATH", "tanzania_35_hospitals_v2.db")
DEFAULT_NAP_AMR_ENVELOPE_TZS = 61_541_380_950.0
DATA_VINTAGE_NOTE = (
    "Anchors: USD/TZS ~2,791.95 (Dec 22, 2026) | "
    "WB GDP/cap ~$1,319 (2025) | "
    "NAP-AMR 2023–2028 ref TZS 61.54B."
)

STARTER_ACCOUNTS = [
    ("hepia_admin", "HEPIA2026", "Lead Health Economist", "HEPIA Consultancy", "Admin", "ALL"),
    ("moh_tanzania", "MOH2026", "NAP-AMR Coordinator", "Ministry of Health Tanzania", "Executive", "ALL"),
    ("cdc_who_partner", "PARTNER2026", "AMR Technical Advisor", "CDC / WHO Tanzania", "Executive", "ALL"),
    ("dodoma_rrh", "DODOMA2026", "AMS Lead Pharmacist", "Dodoma Regional Referral Hospital", "Facility", "Dodoma Regional Referral Hospital"),
    ("bmh_dodoma", "BMH2026", "Clinical Pharmacist", "Benjamin Mkapa Hospital (BMH)", "Facility", "Benjamin Mkapa Hospital (BMH)"),
    ("mnh_dar", "MNH2026", "Clinical Microbiologist", "Muhimbili National Hospital (MNH)", "Facility", "Muhimbili National Hospital (MNH)"),
]

GUIDANCE_STANDARDS = pd.DataFrame([
    {"Framework": "Health Economics (CHEERS 2022 / iDSI)", "Application": "3% real discounting for CUA; separate nominal BIA with inflation; strict/extended dominance; CEAC/CEAF; rural equity NMB."},
    {"Framework": "WHO GLASS & Tricycle One Health", "Application": "Human/Animal/Environment stratification, ESBL E. coli coupling, LOINC/ATC traceability."},
    {"Framework": "WHO AWaRe & IPC Core", "Application": "Access/Watch/Reserve stewardship framing, >=60% WHO Access target tracking, bundle CapEx/OpEx separation."},
    {"Framework": "CDC AR Lab & Core Elements", "Application": "CLSI/EUCAST AST standards, LOW_N<30 statistical suppression flags, rapid culture/AST accountability."},
    {"Framework": "Tanzania NAP-AMR 2023–2028", "Application": "Fiscal-space reconciliation against national costed envelope, multi-payer MoH/Treasury/NHIF/donor handover."},
])

DEFAULT_PARAMS_CFG = {
    "meta": {
        "country": "Tanzania",
        "base_year": 2026,
        "discount_rate": 0.03,
        "default_inflation_rate": 0.04,
        "default_fx_tzs_per_usd": 2791.95,
    },
    "wtp_benchmarks_usd": {
        "opportunity_cost_conservative": {"value": 101.0, "source": "Conservative opportunity-cost floor"},
        "gdp_per_capita_wb_2025": {"value": 1319.0, "source": "World Bank Tanzania GDP per capita (current US$, 2025)"},
        "gdp_per_capita_2026_working": {"value": 1362.0, "source": "Working 2026 nominal GDP/capita sensitivity anchor"},
        "custom": {"value": 500.0, "source": "Committee-specified threshold"},
    },
    "model_params": {
        "inapp_sq": {"value": 0.48, "dist": "beta", "p1": 48.0, "p2": 52.0, "citation": "Empirical AMR stewardship baseline"},
        "cfr_base": {"value": 0.16, "dist": "beta", "p1": 16.0, "p2": 84.0, "citation": "Sepsis baseline CFR anchor"},
        "cfr_inapp_add": {"value": 0.18, "dist": "beta", "p1": 18.0, "p2": 82.0, "citation": "Inappropriate therapy mortality penalty"},
        "cfr_intermediate_add": {"value": 0.09, "dist": "beta", "p1": 9.0, "p2": 91.0, "citation": "Intermediate susceptibility mortality penalty"},
        "daly_ir": {"value": 4.8, "dist": "gamma", "p1": 24.0, "p2": 0.2, "citation": "Resistant infection DALY weight"},
        "daly_is": {"value": 0.45, "dist": "gamma", "p1": 16.0, "p2": 0.0281, "citation": "Susceptible infection DALY weight"},
        "util_s": {"value": 0.88, "dist": "beta", "p1": 88.0, "p2": 12.0, "citation": "Susceptible utility"},
        "util_is": {"value": 0.72, "dist": "beta", "p1": 72.0, "p2": 28.0, "citation": "Susceptible infection utility"},
        "util_ir": {"value": 0.50, "dist": "beta", "p1": 50.0, "p2": 50.0, "citation": "Resistant infection utility"},
        "util_r": {"value": 0.88, "dist": "beta", "p1": 88.0, "p2": 12.0, "citation": "Recovered utility"},
        "prod_loss_usd": {"value": 580.0, "dist": "gamma", "p1": 16.0, "p2": 36.25, "citation": "Societal productivity loss per resistant case"},
        "livestock_val_usd": {"value": 42000.0, "dist": "gamma", "p1": 16.0, "p2": 2625.0, "citation": "One Health herd/livelihood spillover anchor"},
        "equity_weight_rural": {"value": 1.25, "dist": "normal", "p1": 1.25, "p2": 0.10, "citation": "Distributional CEA rural/regional equity weight"},
    },
}

# (rr, cp, ca, sr, fc, acc_g, cap_s, ast_coverage, concordance_boost)
PKGS = {
    "Status Quo (No New Package)": (1.00, 0.0, 0.0, 0.00, 0.0, 0.0, 0.25, 0.22, 0.00),
    "IPC Bundle (WHO Core)": (0.72, 6.8, 0.0, 0.00, 14000.0, 5.0, 0.35, 0.28, 0.08),
    "Hospital AMS (TZ & WHO AWaRe)": (0.68, 8.5, 0.0, 0.00, 16500.0, 14.0, 0.25, 0.45, 0.18),
    "Rapid Culture/AST (CDC)": (0.64, 13.2, 0.0, 0.00, 24000.0, 18.0, 0.55, 0.78, 0.30),
    "Vet Biosecurity (One Health)": (0.84, 0.0, 3.2, 0.45, 18000.0, 4.0, 0.40, 0.30, 0.06),
    "Integrated One Health (NAP-AMR)": (0.54, 19.5, 3.2, 0.65, 36000.0, 22.0, 0.35, 0.82, 0.34),
}

SEED_FACS = [
    ("Muhimbili National Hospital (MNH)", "Dar es Salaam", "National", 35000, 4000, 6300, 4900, 285000, 1250000, 48.0, 0, "Approved"),
    ("Benjamin Mkapa Hospital (BMH)", "Dodoma", "Zonal", 26000, 5500, 4680, 3510, 275000, 1200000, 50.0, 1, "Approved"),
    ("Dodoma Regional Referral Hospital", "Dodoma", "Regional Referral", 18000, 6000, 3240, 2340, 262200, 1131600, 52.0, 1, "Approved"),
    ("Bugando Medical Centre (BMC)", "Mwanza", "Zonal", 28000, 5000, 5040, 3780, 270000, 1180000, 50.0, 1, "Draft"),
    ("Kilimanjaro Christian Medical Centre (KCMC)", "Kilimanjaro", "Zonal", 24000, 4500, 4320, 3120, 265000, 1150000, 54.0, 1, "Draft"),
    ("Mbeya Zonal Referral Hospital (MZRH)", "Mbeya", "Zonal", 23000, 5200, 4140, 2990, 265000, 1150000, 51.0, 1, "Draft"),
    ("Amana Regional Referral Hospital", "Dar es Salaam", "Regional Referral", 21000, 2500, 3780, 2835, 268000, 1160000, 49.0, 0, "Draft"),
    ("Mount Meru Regional Referral Hospital", "Arusha", "Regional Referral", 19000, 7500, 3420, 2470, 265000, 1145000, 52.0, 1, "Draft"),
    ("Morogoro Regional Referral Hospital", "Morogoro", "Regional Referral", 19500, 6200, 3510, 2535, 262000, 1135000, 51.0, 1, "Draft"),
    ("Sekou-Toure Regional Referral Hospital", "Mwanza", "Regional Referral", 19000, 5800, 3420, 2470, 262000, 1130000, 51.0, 1, "Draft"),
]

SEED_SIR = [
    ("Muhimbili National Hospital (MNH)", "Klebsiella pneumoniae", "Ceftriaxone", "Watch", 195, 85, 610, 35000, 7.5, "Human", "Approved"),
    ("Benjamin Mkapa Hospital (BMH)", "Klebsiella pneumoniae", "Ceftriaxone", "Watch", 145, 60, 355, 32000, 7.0, "Human", "Approved"),
    ("Dodoma Regional Referral Hospital", "Escherichia coli", "Ceftriaxone", "Watch", 110, 45, 265, 30000, 6.5, "Human", "Approved"),
    ("Dodoma Regional Referral Hospital", "Staphylococcus aureus", "Oxacillin", "Access", 140, 25, 115, 22000, 5.5, "Human", "Approved"),
    ("Muhimbili National Hospital (MNH)", "Klebsiella pneumoniae", "Meropenem", "Reserve", 620, 90, 180, 480000, 10.0, "Human", "Approved"),
]

TZ_ANTIBIOTIC_CATALOG = [
    ("Amoxicillin", "Access", 14000.0, 5.0, "PO 500mg TDS x 5d (STG primary care)"),
    ("Amoxicillin-Clavulanate", "Access", 45000.0, 7.0, "PO/IV 625mg-1.2g TDS x 7d"),
    ("Ampicillin", "Access", 24000.0, 7.0, "IV 1-2g QDS x 7d (neonatal/sepsis)"),
    ("Ampicillin-Cloxacillin", "Access", 21000.0, 7.0, "PO/IV 500mg QDS x 7d (common TZ combo)"),
    ("Benzylpenicillin (Penicillin G)", "Access", 26000.0, 7.0, "IV 1.2-2.4g QDS x 7d"),
    ("Phenoxymethylpenicillin (Penicillin V)", "Access", 12000.0, 7.0, "PO 500mg QDS x 7d (pharyngitis)"),
    ("Cloxacillin", "Access", 20000.0, 7.0, "PO/IV 500mg QDS x 7d (MSSA/skin)"),
    ("Oxacillin", "Access", 22000.0, 7.0, "IV 1-2g QDS x 7d"),
    ("Cefalexin", "Access", 25000.0, 7.0, "PO 500mg TDS x 7d"),
    ("Cefazolin", "Access", 38000.0, 2.0, "IV surgical prophylaxis / skin"),
    ("Metronidazole", "Access", 15000.0, 7.0, "PO/IV 400-500mg TDS x 7d (anaerobic)"),
    ("Gentamicin", "Access", 16000.0, 5.0, "IV/IM 5-7mg/kg OD x 5d"),
    ("Doxycycline", "Access", 13000.0, 7.0, "PO 100mg BD x 7d (atypicals/STI)"),
    ("Nitrofurantoin", "Access", 14000.0, 5.0, "PO 100mg BD x 5d (uncomplicated UTI)"),
    ("Trimethoprim-Sulfamethoxazole (TMP-SMX)", "Access", 12000.0, 5.0, "PO 960mg BD x 5d"),
    ("Chloramphenicol", "Access", 22000.0, 7.0, "PO/IV (restricted legacy STG use)"),
    ("Ceftriaxone", "Watch", 32000.0, 7.0, "IV 1-2g OD/BD x 7d (MSD/BoT ref)"),
    ("Cefotaxime", "Watch", 42000.0, 7.0, "IV 1-2g TDS x 7d"),
    ("Ceftazidime", "Watch", 95000.0, 7.0, "IV 1-2g TDS x 7d (Pseudomonas)"),
    ("Cefuroxime", "Watch", 48000.0, 7.0, "PO/IV 500mg-1.5g BD/TDS x 7d"),
    ("Ciprofloxacin", "Watch", 18000.0, 7.0, "PO/IV 500mg-400mg BD x 7d"),
    ("Levofloxacin", "Watch", 44000.0, 7.0, "PO/IV 500-750mg OD x 7d"),
    ("Azithromycin", "Watch", 24000.0, 5.0, "PO 500mg OD x 3-5d"),
    ("Erythromycin", "Watch", 19000.0, 7.0, "PO 500mg QDS x 7d"),
    ("Vancomycin", "Watch", 320000.0, 10.0, "IV 1g BD x 10d (MRSA)"),
    ("Piperacillin-Tazobactam", "Watch", 290000.0, 7.0, "IV 4.5g TDS x 7d (nosocomial)"),
    ("Meropenem", "Reserve", 480000.0, 10.0, "IV 1g TDS x 10d (Reserve)"),
    ("Imipenem-Cilastatin", "Reserve", 460000.0, 10.0, "IV 500mg QDS x 10d (Reserve)"),
    ("Colistin (Colistimethate)", "Reserve", 620000.0, 10.0, "IV MDR Gram-negative (Reserve)"),
    ("Linezolid", "Reserve", 540000.0, 10.0, "PO/IV 600mg BD x 10d (Reserve)"),
    ("Tigecycline", "Reserve", 680000.0, 10.0, "IV MDR salvage (Reserve)"),
    ("Fosfomycin (IV)", "Reserve", 510000.0, 7.0, "IV MDR Gram-negative (Reserve)"),
]

CHEERS_2022_TABLE = pd.DataFrame([
    {"Item": "1–2. Title & Abstract", "Status": "Compliant", "Notes": "Tanzania AMR HTA: Realistic AST/AMR Decision Tree + 10-yr Markov + One Health"},
    {"Item": "5. Perspective", "Status": "Compliant", "Notes": "Societal (One Health) & Healthcare Payer"},
    {"Item": "13. Discounting & Inflation", "Status": "Compliant", "Notes": "3% real discounting; separate nominal BIA uplift"},
    {"Item": "15. Model Structure", "Status": "Compliant", "Notes": "Diagnostic AST -> S/I/R -> Concordant/Discordant Therapy -> Complications/CFR -> Markov"},
    {"Item": "16. Analytics & Uncertainty", "Status": "Compliant", "Notes": "Cached PSA, CEAC, CEAF, Frontier"},
    {"Item": "24. Governance & Conflicts", "Status": "Compliant", "Notes": "Salted pbkdf2_hmac auth, live DB fingerprint, audit_log"},
])


def get_conn(db_path: str = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    return conn


def hash_password(password: str, salt_hex: str | None = None) -> str:
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)
    return f"{salt.hex()}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    if not stored or "$" not in stored:
        return False
    salt_hex, dk_hex = stored.split("$", 1)
    try:
        bytes.fromhex(salt_hex)
        bytes.fromhex(dk_hex)
    except ValueError:
        return False
    candidate = hash_password(password, salt_hex).split("$", 1)[1]
    return secrets.compare_digest(candidate, dk_hex)


def seed_starter_auth_users(cur: sqlite3.Cursor, overwrite: bool = False):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for u, pw, name, org, role, fac in STARTER_ACCOUNTS:
        if overwrite:
            cur.execute(
                "INSERT OR REPLACE INTO auth_users(username,hash,name,org,role,fac,updated_at) VALUES(?,?,?,?,?,?,?)",
                (u, hash_password(pw), name, org, role, fac, now),
            )
        else:
            cur.execute(
                "INSERT OR IGNORE INTO auth_users(username,hash,name,org,role,fac,updated_at) VALUES(?,?,?,?,?,?,?)",
                (u, hash_password(pw), name, org, role, fac, now),
            )


def init_db(db_path: str):
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS facs(name TEXT PRIMARY KEY, reg TEXT, tier TEXT, pop REAL, herd REAL, susc REAL, res REAL, cs REAL, cr REAL, acc REAL, is_rural INTEGER DEFAULT 1, status TEXT DEFAULT 'Draft')")
    cur.execute("CREATE TABLE IF NOT EXISTS sir_data(id INTEGER PRIMARY KEY AUTOINCREMENT, fac TEXT, bug TEXT, drug TEXT, aware TEXT, s_cnt REAL, i_cnt REAL, r_cnt REAL, cost_tzs REAL, los_days REAL, sector TEXT, status TEXT DEFAULT 'Draft')")
    cur.execute("CREATE TABLE IF NOT EXISTS drug_costs(drug TEXT PRIMARY KEY, aware TEXT, course_cost_tzs REAL, duration_days REAL, source_note TEXT, updated_at TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS ministry_config(key TEXT PRIMARY KEY, val_text TEXT, updated_at TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS donor_config(id INTEGER PRIMARY KEY AUTOINCREMENT, donor_name TEXT, commitment_tzs REAL, focus_area TEXT, active INTEGER DEFAULT 1, updated_at TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS params_registry(key TEXT PRIMARY KEY, value REAL, dist TEXT, p1 REAL, p2 REAL, citation TEXT, updated_at TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS audit_log(id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, user TEXT, action TEXT, details TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS auth_users(username TEXT PRIMARY KEY, hash TEXT NOT NULL, name TEXT NOT NULL, org TEXT NOT NULL, role TEXT NOT NULL, fac TEXT NOT NULL, updated_at TEXT NOT NULL)")

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if cur.execute("SELECT COUNT(*) FROM facs").fetchone()[0] == 0:
        cur.executemany("INSERT OR IGNORE INTO facs VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", SEED_FACS)
    if cur.execute("SELECT COUNT(*) FROM sir_data").fetchone()[0] == 0:
        cur.executemany("INSERT INTO sir_data(fac,bug,drug,aware,s_cnt,i_cnt,r_cnt,cost_tzs,los_days,sector,status) VALUES(?,?,?,?,?,?,?,?,?,?,?)", SEED_SIR)
    cur.executemany("INSERT OR IGNORE INTO drug_costs(drug,aware,course_cost_tzs,duration_days,source_note,updated_at) VALUES(?,?,?,?,?,?)", [(d, a, c, dy, s, now) for d, a, c, dy, s in TZ_ANTIBIOTIC_CATALOG])
    if cur.execute("SELECT COUNT(*) FROM ministry_config").fetchone()[0] == 0:
        cur.executemany("INSERT OR IGNORE INTO ministry_config(key,val_text,updated_at) VALUES(?,?,?)", [
            ("nap_amr_envelope_tzs", str(DEFAULT_NAP_AMR_ENVELOPE_TZS), now),
            ("fx_tzs_per_usd", str(DEFAULT_PARAMS_CFG["meta"]["default_fx_tzs_per_usd"]), now),
            ("moh_share_pct", "60", now),
            ("nhif_share_pct", "25", now),
            ("oop_share_pct", "15", now),
            ("policy_note", "Tanzania NAP-AMR 2023–2028 domestic priority budget.", now),
        ])
    if cur.execute("SELECT COUNT(*) FROM params_registry").fetchone()[0] == 0:
        cur.executemany("INSERT OR IGNORE INTO params_registry VALUES(?,?,?,?,?,?,?)", [
            (k, float(m["value"]), m["dist"], float(m["p1"]), float(m["p2"]), m["citation"], now)
            for k, m in DEFAULT_PARAMS_CFG["model_params"].items()
        ])
    if cur.execute("SELECT COUNT(*) FROM auth_users").fetchone()[0] == 0:
        seed_starter_auth_users(cur, overwrite=False)
    conn.commit()
    conn.close()


def log_audit(user: str, action: str, details: str):
    conn = get_conn(DB_PATH)
    conn.execute("INSERT INTO audit_log(ts,user,action,details) VALUES(?,?,?,?)", (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), user, action, details))
    conn.commit()
    conn.close()


def get_users() -> tuple[dict, str]:
    users, source = {}, "sqlite_starter_hashed"
    try:
        if "auth_users" in st.secrets:
            for k, v in st.secrets["auth_users"].items():
                rec = dict(v)
                if rec.get("hash"):
                    users[k] = rec
            if users:
                source = "secrets"
    except Exception:
        pass
    conn = get_conn(DB_PATH)
    rows = conn.execute("SELECT username, hash, name, org, role, fac FROM auth_users").fetchall()
    conn.close()
    for u, h, name, org, role, fac in rows:
        users[u] = {"hash": h, "name": name, "org": org, "role": role, "fac": fac}
        if source == "secrets":
            source = "secrets+sqlite"
    return users, source


def update_user_password(username: str, new_password: str, actor: str, action: str = "PASSWORD_CHANGE"):
    conn = get_conn(DB_PATH)
    conn.execute("UPDATE auth_users SET hash=?, updated_at=? WHERE username=?", (hash_password(new_password), datetime.now().strftime("%Y-%m-%d %H:%M:%S"), username))
    conn.commit()
    conn.close()
    log_audit(actor, action, f"Rotated salted hash for {username}")


def db_fingerprint(db_path: str) -> str:
    conn = get_conn(db_path)
    cur = conn.cursor()
    p_ver = cur.execute("SELECT COALESCE(MAX(updated_at), ''), COUNT(*) FROM params_registry").fetchone()
    s_ver = cur.execute("SELECT COUNT(*), COALESCE(SUM(s_cnt+i_cnt+r_cnt), 0) FROM sir_data").fetchone()
    d_ver = cur.execute("SELECT COALESCE(MAX(updated_at), ''), COALESCE(SUM(course_cost_tzs), 0) FROM drug_costs").fetchone()
    m_ver = cur.execute("SELECT COALESCE(MAX(updated_at), '') FROM ministry_config").fetchone()
    don_ver = cur.execute("SELECT COUNT(*), COALESCE(SUM(commitment_tzs * active), 0) FROM donor_config").fetchone()
    conn.close()
    return f"{p_ver}|{s_ver}|{d_ver}|{m_ver}|{don_ver}"


def load_params(db_path: str) -> dict:
    cfg = json.loads(json.dumps(DEFAULT_PARAMS_CFG))
    conn = get_conn(db_path)
    rows = conn.execute("SELECT key, value, dist, p1, p2, citation FROM params_registry").fetchall()
    conn.close()
    for k, val, dist, p1, p2, cit in rows:
        cfg["model_params"][k] = {"value": val, "dist": dist, "p1": p1, "p2": p2, "citation": cit}
    return cfg


def format_compact_money(usd_val: float, fx: float, curr: str) -> str:
    if pd.isna(usd_val):
        return "N/A"
    if curr == "USD":
        v = float(usd_val)
        if abs(v) >= 1_000_000:
            return f"${v/1_000_000:.2f}M"
        if abs(v) >= 1_000:
            return f"${v/1_000:.1f}K"
        return f"${v:,.1f}"
    tzs = float(usd_val) * fx
    if abs(tzs) >= 1_000_000_000:
        return f"TZS {tzs/1_000_000_000:.2f}B"
    if abs(tzs) >= 1_000_000:
        return f"TZS {tzs/1_000_000:.1f}M"
    return f"TZS {tzs:,.0f}"


def compute_amr_decision_tree(sir_df: pd.DataFrame, drug_costs_df: pd.DataFrame, p_cfg: dict, fx: float, uplift: float, ast_cov: float, conc_boost: float):
    fx = max(1.0, float(fx))
    has_live_sir = not sir_df.empty
    if not has_live_sir:
        p_s, p_i, p_r = 0.40, 0.15, 0.45
        tot_s = tot_i = tot_r = 0.0
        avg_drug_tzs = 65000.0 * uplift
        tot_isolates = 0
        aware_shares = {"Access": 0.0, "Watch": 0.0, "Reserve": 0.0}
    else:
        cost_map = dict(zip(drug_costs_df["drug"].str.lower(), drug_costs_df["course_cost_tzs"]))
        df = sir_df.copy()
        df["live_cost_tzs"] = df.apply(lambda r: float(cost_map.get(str(r["drug"]).strip().lower(), r["cost_tzs"])) * uplift, axis=1)
        tot_s, tot_i, tot_r = float(df["s_cnt"].sum()), float(df["i_cnt"].sum()), float(df["r_cnt"].sum())
        tot = max(1.0, tot_s + tot_i + tot_r)
        p_s, p_i, p_r = tot_s / tot, tot_i / tot, tot_r / tot
        weights = (df["s_cnt"] + df["i_cnt"] + df["r_cnt"]).clip(lower=1.0)
        avg_drug_tzs = float((df["live_cost_tzs"] * weights).sum() / weights.sum())
        tot_isolates = int(tot_s + tot_i + tot_r)
        aware_grp = df.assign(n=weights).groupby("aware")["n"].sum()
        tot_a = max(1.0, float(aware_grp.sum()))
        aware_shares = {k: round(float(aware_grp.get(k, 0.0)) / tot_a * 100.0, 1) for k in ["Access", "Watch", "Reserve"]}

    p_concordant_r = float(np.clip(0.32 + 0.45 * ast_cov + conc_boost * 0.5, 0.25, 0.90))
    p_discordant_r = 1.0 - p_concordant_r
    p_escalate_reserve = float(np.clip(p_r * (0.45 + 0.35 * ast_cov), 0.05, 0.85))

    cfr_base = float(p_cfg["cfr_base"]["value"])
    cfr_i_pen = float(p_cfg["cfr_intermediate_add"]["value"])
    cfr_r_pen = float(p_cfg["cfr_inapp_add"]["value"])

    cfr_s = max(0.02, cfr_base * 0.65)
    cfr_i = min(0.95, cfr_base + cfr_i_pen * (1.0 - 0.5 * ast_cov))
    cfr_r_conc = min(0.95, cfr_base + cfr_r_pen * 0.45)
    cfr_r_disc = min(0.95, cfr_base + cfr_r_pen * 1.15)
    cfr_r = p_concordant_r * cfr_r_conc + p_discordant_r * cfr_r_disc

    ast_fee_usd = (18000.0 * uplift) / fx * ast_cov
    cost_s_usd = avg_drug_tzs / fx + ast_fee_usd
    cost_i_usd = (avg_drug_tzs * 1.75) / fx + ast_fee_usd
    cost_r_conc_usd = (avg_drug_tzs * 3.1) / fx + ast_fee_usd + (85.0 * uplift)
    cost_r_disc_usd = (avg_drug_tzs * 4.4) / fx + (260.0 * uplift)
    cost_r = p_concordant_r * cost_r_conc_usd + p_discordant_r * cost_r_disc_usd

    expected_cfr = p_s * cfr_s + p_i * cfr_i + p_r * cfr_r
    expected_cost_usd = p_s * cost_s_usd + p_i * cost_i_usd + p_r * cost_r
    expected_los = p_s * 5.2 + p_i * 7.8 + p_r * (p_concordant_r * 10.5 + p_discordant_r * 15.8)

    return {
        "has_live_sir": has_live_sir,
        "total_isolates": tot_isolates,
        "tot_s": int(tot_s), "tot_i": int(tot_i), "tot_r": int(tot_r),
        "p_s": p_s, "p_i": p_i, "p_r": p_r,
        "ast_cov": ast_cov,
        "p_concordant_r": p_concordant_r,
        "p_discordant_r": p_discordant_r,
        "p_escalate_reserve": p_escalate_reserve,
        "cfr_s": cfr_s, "cfr_i": cfr_i,
        "cfr_r_conc": cfr_r_conc, "cfr_r_disc": cfr_r_disc, "cfr_r": cfr_r,
        "cost_s_usd": cost_s_usd, "cost_i_usd": cost_i_usd,
        "cost_r_conc_usd": cost_r_conc_usd, "cost_r_disc_usd": cost_r_disc_usd,
        "cost_r": cost_r, "cost_r_usd": cost_r,
        "expected_cfr": expected_cfr,
        "expected_cost_usd": expected_cost_usd,
        "expected_los": expected_los,
        "aware_shares": aware_shares,
    }


def sample_param(rng: np.random.Generator, spec: dict) -> float:
    dist = spec.get("dist", "fixed")
    val = float(spec["value"])
    if dist == "beta":
        return float(rng.beta(max(0.5, float(spec["p1"])), max(0.5, float(spec["p2"]))))
    if dist == "gamma":
        return float(rng.gamma(max(0.5, float(spec["p1"])), max(1e-6, float(spec["p2"]))))
    if dist == "normal":
        return float(rng.normal(float(spec["p1"]), max(1e-6, float(spec["p2"]))))
    return val


def simulate_markov(pop, herd, ps, pr, mis, mir, rr, cp, ca, sr, fc, capex_share, persp, met, wtp_usd, dr, ir, uplift, p_cfg, rural_share=0.65, env_coupling=0.0, dt_cfr_sq=None):
    in_sq = float(p_cfg["inapp_sq"]["value"])
    cfr0 = dt_cfr_sq if dt_cfr_sq is not None else float(p_cfg["cfr_base"]["value"]) + float(p_cfg["cfr_inapp_add"]["value"]) * in_sq
    cfr1 = max(float(p_cfg["cfr_base"]["value"]) * 0.75, cfr0 * (0.62 + 0.38 * rr))
    spill_factor = max(0.5, 1.0 - sr * (0.1 + env_coupling))
    pr_i = min(0.95, pr * rr * spill_factor)

    prog_real = (pop * cp + herd * ca + fc) * uplift
    capex_real = fc * capex_share * uplift
    opex_real = prog_real - capex_real
    prod_real = float(p_cfg["prod_loss_usd"]["value"]) * uplift if persp == "Societal (One Health)" else 0.0
    live_real = float(p_cfg["livestock_val_usd"]["value"]) * sr * uplift if persp == "Societal (One Health)" else 0.0

    s0 = s1 = pop
    is0 = ir0 = r0 = is1 = ir1 = r1 = 0.0
    dalys = qalys = cd = cu_real = cu_nom = gross_nom = av = 0.0
    rows = []
    for t in range(1, 11):
        s0, is0, ir0, r0 = max(0.0, s0 * (0.988 - ps - pr)) + r0 * 0.1, s0 * ps, s0 * pr, r0 * 0.888 + is0 * 0.943 + ir0 * (0.988 - cfr0)
        s1, is1, ir1, r1 = max(0.0, s1 * (0.988 - ps - pr_i)) + r1 * 0.1, s1 * ps, s1 * pr_i, r1 * 0.888 + is1 * 0.943 + ir1 * (0.988 - cfr1)
        df = 1.0 / ((1.0 + dr) ** (t - 0.5))
        inf_f = (1.0 + ir) ** (t - 1)
        da = ((ir0 * float(p_cfg["daly_ir"]["value"]) + is0 * float(p_cfg["daly_is"]["value"])) - (ir1 * float(p_cfg["daly_ir"]["value"]) + is1 * float(p_cfg["daly_is"]["value"]))) * df
        qg = ((s1 * float(p_cfg["util_s"]["value"]) + is1 * float(p_cfg["util_is"]["value"]) + ir1 * float(p_cfg["util_ir"]["value"]) + r1 * float(p_cfg["util_r"]["value"])) - (s0 * float(p_cfg["util_s"]["value"]) + is0 * float(p_cfg["util_is"]["value"]) + ir0 * float(p_cfg["util_ir"]["value"]) + r0 * float(p_cfg["util_r"]["value"]))) * df
        off_real = ((is0 * mis + ir0 * (mir + prod_real)) - (is1 * mis + ir1 * (mir + prod_real))) + live_real
        nu_real = prog_real - off_real
        dalys += da; qalys += qg
        cd += nu_real * df; cu_real += nu_real
        cu_nom += nu_real * inf_f; gross_nom += prog_real * inf_f
        av += ir0 - ir1
        rows.append({
            "Year": f"Yr {t:02d}", "Ir_SQ": round(ir0, 1), "Ir_Int": round(ir1, 1),
            "DALYs": round(da, 1), "QALYs": round(qg, 1),
            "CapEx_Real_USD": round(capex_real if t == 1 else 0.0, 1),
            "OpEx_Real_USD": round(opex_real + (capex_real if t > 1 else 0.0), 1),
            "Net_BIA_Real_USD": round(nu_real, 1), "Net_BIA_Nom_USD": round(nu_real * inf_f, 1),
        })
    eff = dalys if met == "DALYs Averted" else qalys
    icer = (cd / eff) if eff > 0 else np.nan
    nmb = eff * wtp_usd - cd
    eq_mult = (1.0 - rural_share) + rural_share * float(p_cfg["equity_weight_rural"]["value"])
    return {
        "cd": cd, "cu_real": cu_real, "cu_nom": cu_nom, "gross10_real": prog_real * 10.0,
        "gross10_nom": gross_nom, "yr1_gross_usd": prog_real, "dalys": dalys, "eff": eff,
        "icer": icer, "nmb": nmb, "eq_nmb": (eff * eq_mult) * wtp_usd - cd, "av": av,
        "cfr0": cfr0 * 100, "cfr1": cfr1 * 100, "tr": rows,
    }


def compute_frontier(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy().sort_values(["Inc_Cost_USD", "Effect"]).reset_index(drop=True)
    out["Status"] = "Frontier"
    for i in range(len(out)):
        for j in range(len(out)):
            if i != j and out.loc[j, "Inc_Cost_USD"] <= out.loc[i, "Inc_Cost_USD"] and out.loc[j, "Effect"] >= out.loc[i, "Effect"]:
                if out.loc[j, "Inc_Cost_USD"] < out.loc[i, "Inc_Cost_USD"] or out.loc[j, "Effect"] > out.loc[i, "Effect"]:
                    out.loc[i, "Status"] = "Strictly Dominated"
                    break
    changed = True
    while changed:
        changed = False
        f_idx = out.index[out["Status"] == "Frontier"].tolist()
        for k in range(1, len(f_idx) - 1):
            i0, i1, i2 = f_idx[k - 1], f_idx[k], f_idx[k + 1]
            de1, de2 = out.loc[i1, "Effect"] - out.loc[i0, "Effect"], out.loc[i2, "Effect"] - out.loc[i1, "Effect"]
            if ((out.loc[i1, "Inc_Cost_USD"] - out.loc[i0, "Inc_Cost_USD"]) / de1 if de1 > 0 else np.inf) > ((out.loc[i2, "Inc_Cost_USD"] - out.loc[i1, "Inc_Cost_USD"]) / de2 if de2 > 0 else np.inf):
                out.loc[i1, "Status"] = "Extended Dominated"
                changed = True
                break
    out["Frontier_ICER_USD"] = np.nan
    f_idx = out.index[out["Status"] == "Frontier"].tolist()
    for k in range(1, len(f_idx)):
        i0, i1 = f_idx[k - 1], f_idx[k]
        de = out.loc[i1, "Effect"] - out.loc[i0, "Effect"]
        out.loc[i1, "Frontier_ICER_USD"] = round((out.loc[i1, "Inc_Cost_USD"] - out.loc[i0, "Inc_Cost_USD"]) / de, 1) if de > 0 else np.nan
    return out


@st.cache_data(show_spinner=False)
def cached_frontier_and_psa(fp: str, pop: float, herd: float, ps: float, pr: float, mis: float, mir: float, fac_count: int, persp: str, met: str, wtp_usd: float, dr: float, ir: float, uplift: float, rural_share: float, env_coupling: float, n_psa: int, p_cfg_json: str, dt_cfr: float):
    p_cfg = json.loads(p_cfg_json)
    pkg_names = list(PKGS.keys())
    frontier_rows = []
    for k in pkg_names:
        rv, cpv, cav, srv, fcv, _, caps_v, _, _ = PKGS[k]
        out = simulate_markov(pop, herd, ps, pr, mis, mir, rv, cpv, cav, srv, fcv * fac_count, caps_v, persp, met, wtp_usd, dr, ir, uplift, p_cfg, rural_share, env_coupling, dt_cfr)
        frontier_rows.append({"Package": k, "Inc_Cost_USD": round(out["cd"], 1), "Effect": round(out["eff"], 1)})
    fdf = compute_frontier(pd.DataFrame(frontier_rows))

    rng = np.random.default_rng(42)
    eff_matrix = np.zeros((n_psa, len(pkg_names)))
    cost_matrix = np.zeros((n_psa, len(pkg_names)))
    for d in range(n_psa):
        p_tmp = {k: {**v, "value": sample_param(rng, v)} for k, v in p_cfg.items()}
        pr_s = float(np.clip(pr * np.exp(rng.normal(0, 0.15)), 0.01, 0.45))
        mir_s = float(mir * np.exp(rng.normal(0, 0.18)))
        for j, k in enumerate(pkg_names):
            rv, cpv, cav, srv, fcv, _, caps_v, _, _ = PKGS[k]
            rr_s = 1.0 if rv == 1.0 else float(np.clip(rv * np.exp(rng.normal(0, 0.12)), 0.25, 0.98))
            out = simulate_markov(pop, herd, ps, pr_s, mis, mir_s, rr_s, cpv, cav, srv, fcv * fac_count, caps_v, persp, met, wtp_usd, dr, ir, uplift, p_tmp, rural_share, env_coupling, dt_cfr)
            eff_matrix[d, j] = out["eff"]
            cost_matrix[d, j] = out["cd"]
    return fdf, eff_matrix, cost_matrix


init_db(DB_PATH)
cfg = load_params(DB_PATH)
p_cfg = cfg["model_params"]
users, auth_source = get_users()

if "usr" not in st.session_state:
    st.markdown(
        f'<div class="hero-glass"><div class="hero-eyebrow">🇹🇿 NAP-AMR Decision Intelligence</div>'
        f'<h1>Tanzania National AMR HTA & One Health</h1><p class="hero-meta">{DATA_VINTAGE_NOTE}</p></div>',
        unsafe_allow_html=True,
    )
    with st.expander("Starter Accounts (Salted PBKDF2-HMAC — Rotate in Tab 5)"):
        st.dataframe(pd.DataFrame([(u, pw, org, role, fac) for u, pw, _, org, role, fac in STARTER_ACCOUNTS], columns=["Username", "Starter Password", "Organization", "Role", "Scope"]), use_container_width=True)
    l1, l2 = st.columns(2, vertical_alignment="bottom")
    u = l1.text_input("Username", placeholder="hepia_admin", key="login_user")
    pw = l2.text_input("Password", type="password", key="login_pw")
    if st.button("Sign In", type="primary", key="login_btn"):
        key = u.strip()
        rec = users.get(key)
        if rec and verify_password(pw, rec.get("hash", "")):
            st.session_state["usr"] = {"u": key, **rec}
            log_audit(key, "LOGIN", f"Authenticated session ({auth_source})")
            st.rerun()
        else:
            st.error("Invalid credentials")
    st.stop()

usr = st.session_state["usr"]
top_l, top_r = st.columns([7, 1], vertical_alignment="center")
top_l.markdown(
    f'<div class="hero-glass"><div class="hero-eyebrow">🇹🇿 Live One Health & AMR HTA Workbench</div>'
    f'<h1>Tanzania National AMR HTA & One Health</h1>'
    f'<p class="hero-meta"><strong>{usr["name"]}</strong> · {usr["org"]} · <code>{usr["role"]}</code> · {DATA_VINTAGE_NOTE}</p></div>',
    unsafe_allow_html=True,
)
if top_r.button("Sign Out", key="sign_out_btn"):
    del st.session_state["usr"]
    st.rerun()

conn = get_conn(DB_PATH)
facs_df = pd.read_sql_query("SELECT * FROM facs", conn)
sir_df = pd.read_sql_query("SELECT * FROM sir_data", conn)
drug_costs_df = pd.read_sql_query("SELECT * FROM drug_costs ORDER BY aware, drug", conn)
min_cfg_df = pd.read_sql_query("SELECT * FROM ministry_config", conn)
donor_df = pd.read_sql_query("SELECT * FROM donor_config", conn)
audit_df = pd.read_sql_query("SELECT * FROM audit_log ORDER BY id DESC LIMIT 150", conn)
auth_users_df = pd.read_sql_query("SELECT username, name, org, role, fac, updated_at FROM auth_users", conn)
conn.close()

min_map = dict(zip(min_cfg_df["key"], min_cfg_df["val_text"]))
nap_env_tzs = float(min_map.get("nap_amr_envelope_tzs", DEFAULT_NAP_AMR_ENVELOPE_TZS))
saved_fx = float(min_map.get("fx_tzs_per_usd", DEFAULT_PARAMS_CFG["meta"]["default_fx_tzs_per_usd"]))

pkg_opts = [k for k in PKGS if k != "Status Quo (No New Package)"]

st.markdown('<div class="control-shell">', unsafe_allow_html=True)
c1, c2, c3, c4 = st.columns(4, vertical_alignment="bottom")
scope_opts = [usr["fac"]] if usr["role"] == "Facility" else ["ALL FACILITIES"] + facs_df["name"].tolist()
scope = c1.selectbox("1. Scope (Facility or National)", scope_opts, key="top_scope")
pkg = c2.selectbox("2. Policy Package", pkg_opts, index=min(4, len(pkg_opts) - 1), key="top_pkg")
wtp_key = c3.selectbox("3. WTP Benchmark", list(cfg["wtp_benchmarks_usd"].keys()), index=1, key="top_wtp_key")
wtp_usd = c4.number_input("WTP (USD/unit)", value=float(cfg["wtp_benchmarks_usd"][wtp_key]["value"]), min_value=10.0, step=25.0, key="top_wtp_usd")

b1, b2, b3, b4 = st.columns(4, vertical_alignment="bottom")
curr = b1.selectbox("Currency", ["TZS", "USD"], key="top_curr")
persp = b2.selectbox("Perspective", ["Societal (One Health)", "Healthcare Payer"], key="top_persp")
met = b3.selectbox("Health Metric", ["DALYs Averted", "QALYs Gained"], key="top_met")
fx = b4.number_input("BoT FX (TZS/USD)", value=saved_fx, step=10.0, key="top_bot_fx")

i1, i2, i3, i4, i5 = st.columns(5, vertical_alignment="bottom")
dr = i1.number_input("Discount Rate", value=float(cfg["meta"]["discount_rate"]), min_value=0.0, max_value=0.12, step=0.005, key="top_dr")
ir = i2.number_input("Inflation (BIA)", value=float(cfg["meta"]["default_inflation_rate"]), min_value=0.0, max_value=0.25, step=0.005, key="top_ir")
uplift = i3.number_input("Cost Uplift", value=1.0, min_value=0.5, max_value=3.0, step=0.01, key="top_uplift")
n_psa = i4.selectbox("PSA Draws", [200, 500, 1000], index=0, key="top_n_psa")
include_drafts = i5.checkbox("Include Drafts", value=True, key="top_include_drafts")
st.markdown('</div>', unsafe_allow_html=True)

scoped_f = facs_df if scope == "ALL FACILITIES" else facs_df[facs_df["name"] == scope]
sub_f = scoped_f if include_drafts else scoped_f[scoped_f["status"] == "Approved"]
if sub_f.empty:
    sub_f = scoped_f

scoped_sir = sir_df if scope == "ALL FACILITIES" else sir_df[sir_df["fac"] == scope]
sub_sir = scoped_sir if include_drafts else scoped_sir[scoped_sir["status"] == "Approved"]

if sub_sir.empty and scope != "ALL FACILITIES":
    st.warning(f"**{scope}** currently has no lab S/I/R rows in the database. Showing national reference rates for Markov continuity—paste rows for this facility in **Tab 4** to unlock its own lab profile.")

rr, cp, ca, sr, fc, acc_g, cap_s, ast_cov, conc_boost = PKGS[pkg]
dt = compute_amr_decision_tree(sub_sir, drug_costs_df, p_cfg, fx, uplift, ast_cov, conc_boost)

pop = float(sub_f["pop"].sum()) if not sub_f.empty else 18000.0
herd = float(sub_f["herd"].sum()) if not sub_f.empty else 6000.0
rural_share = float(sub_f["is_rural"].mean()) if not sub_f.empty else 0.65
ps = float(np.clip(dt["p_s"] * 0.30, 0.01, 0.6))
pr = float(np.clip((dt["p_r"] + 0.5 * dt["p_i"]) * 0.30, 0.01, 0.5))
mis = dt["cost_s_usd"]
mir = dt.get("cost_r_usd", dt["cost_r"])
fac_count = max(1, len(sub_f))

base = simulate_markov(pop, herd, ps, pr, mis, mir, rr, cp, ca, sr, fc * fac_count, cap_s, persp, met, wtp_usd, dr, ir, uplift, p_cfg, rural_share, 0.0, dt["expected_cfr"])
base_tr_df = pd.DataFrame(base["tr"])

fp = db_fingerprint(DB_PATH)
fdf, eff_matrix, cost_matrix = cached_frontier_and_psa(fp, pop, herd, ps, pr, mis, mir, fac_count, persp, met, wtp_usd, dr, ir, uplift, rural_share, 0.0, n_psa, json.dumps(p_cfg, sort_keys=True), dt["expected_cfr"])

pkg_names = list(PKGS.keys())
nmb_matrix = eff_matrix * wtp_usd - cost_matrix
active_idx = pkg_names.index(pkg)
sq_idx = pkg_names.index("Status Quo (No New Package)")
prob_ce = float((nmb_matrix[:, active_idx] > nmb_matrix[:, sq_idx]).mean() * 100)

kpi_dc = format_compact_money(base["cd"], fx, curr)
kpi_icer = format_compact_money(base["icer"], fx, curr)
kpi_dc_exact = "N/A" if pd.isna(base["cd"]) else (f"TZS {base['cd']*fx:,.0f}" if curr == "TZS" else f"${base['cd']:,.1f}")
kpi_icer_exact = "N/A" if pd.isna(base["icer"]) else (f"TZS {base['icer']*fx:,.0f}" if curr == "TZS" else f"${base['icer']:,.1f}")

st.markdown(
    f'<div class="kpi-grid">'
    f'<div class="kpi-card"><div class="kpi-title">AMR Isolates (Full S / I / R)</div>'
    f'<div class="kpi-value">{dt["total_isolates"]:,} tested</div>'
    f'<div class="kpi-sub">S: {dt["p_s"]*100:.1f}% ({dt["tot_s"]:,}) · I: {dt["p_i"]*100:.1f}% ({dt["tot_i"]:,}) · R: {dt["p_r"]*100:.1f}% ({dt["tot_r"]:,})</div></div>'
    f'<div class="kpi-card blue"><div class="kpi-title">10-Yr Disc. (3%) ΔC</div>'
    f'<div class="kpi-value">{kpi_dc}</div>'
    f'<div class="kpi-sub">Exact: {kpi_dc_exact}</div></div>'
    f'<div class="kpi-card amber"><div class="kpi-title">10-Yr {met}</div>'
    f'<div class="kpi-value">{base["eff"]:,.1f}</div>'
    f'<div class="kpi-sub">Deaths prevented/est: {base["av"]:,.0f}</div></div>'
    f'<div class="kpi-card rose"><div class="kpi-title">ICER & PSA Cost-Effective %</div>'
    f'<div class="kpi-value">{prob_ce:.1f}% CE</div>'
    f'<div class="kpi-sub">ICER: {kpi_icer} ({kpi_icer_exact})</div></div>'
    f'</div>',
    unsafe_allow_html=True,
)

sh = dt["aware_shares"]
st.markdown(
    f'<div class="aware-strip">'
    f'<div class="aware-pill pill-access"><span class="pill-label">Access</span><span class="pill-val">{sh["Access"]:.1f}%</span></div>'
    f'<div class="aware-pill pill-watch"><span class="pill-label">Watch</span><span class="pill-val">{sh["Watch"]:.1f}%</span></div>'
    f'<div class="aware-pill pill-reserve"><span class="pill-label">Reserve</span><span class="pill-val">{sh["Reserve"]:.1f}%</span></div>'
    f'<div class="aware-pill"><span class="pill-label">AST Coverage</span><span class="pill-val">{dt["ast_cov"]*100:.0f}%</span></div>'
    f'<div class="aware-pill"><span class="pill-label">Avg Hospital Stay</span><span class="pill-val">{dt["expected_los"]:.1f} days</span></div>'
    f'</div>',
    unsafe_allow_html=True,
)

tab0, tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "0. Facility Tree & Plain Brief",
    "1. Markov Frontier & PSA",
    "2. Budget Impact & Export",
    "3. CHEERS 2022",
    "4. Facility S/I/R & Drug Costs",
    "5. Ministry, Donors & Auth",
])

fiscal_pct = (base["gross10_nom"] * fx) / max(1.0, nap_env_tzs) * 100.0
if pd.isna(base["icer"]):
    verdict_short = "Review inputs"
    suggestion_text = "Confirm that lab S/I/R counts and facility populations are entered before approving funding."
elif base["icer"] <= wtp_usd and prob_ce >= 60:
    verdict_short = "Strong value for money"
    suggestion_text = (
        f"Recommended for phased roll-out in **{scope}**, starting with high-burden wards and pairing "
        f"procurement with NHIF/MoH co-financing so recurring lab supplies do not stall after year 1."
    )
else:
    verdict_short = "Needs targeted/phased roll-out"
    suggestion_text = (
        f"Avoid a blanket nationwide rollout on day one. Pilot **{pkg}** in **{scope}**'s highest-resistance "
        f"units first, negotiate MSD/MSD-pooled antibiotic & reagent prices, and review donor bridging."
    )

summary_rows = [
    {"Dimension": "Scope & Package", "Finding": f"{scope} | {pkg} ({persp})"},
    {"Dimension": "AMR Breakdown", "Finding": f"{dt['total_isolates']:,} isolates — S {dt['p_s']*100:.1f}% ({dt['tot_s']:,}), I {dt['p_i']*100:.1f}% ({dt['tot_i']:,}), R {dt['p_r']*100:.1f}% ({dt['tot_r']:,})"},
    {"Dimension": "Acute Tree Handoff", "Finding": f"Expected death rate {dt['expected_cfr']*100:.1f}% -> Markov {base['cfr1']:.1f}%; Stay {dt['expected_los']:.1f} days; Acute cost {kpi_dc_exact}"},
    {"Dimension": "10-Yr CUA & PSA", "Finding": f"ΔC {kpi_dc_exact}; {met} {base['eff']:,.1f}; ICER {kpi_icer_exact}; PSA CE% {prob_ce:.1f}% ({verdict_short})"},
    {"Dimension": "NAP-AMR Fiscal Space", "Finding": f"10-Yr Nominal BIA is {fiscal_pct:.1f}% of TZS {nap_env_tzs/1e9:.2f}B reference envelope"},
]

with tab0:
    st.subheader(f"AMR Clinical Decision Tree — {scope}")
    dot_src = f"""
    digraph AMRTree {{
        rankdir=LR;
        nodesep=0.35;
        ranksep=0.65;
        node [shape=box, style="rounded,filled", fontname="Sans", fontsize=9.5, penwidth=1.2];

        ROOT [label="Suspected Infection\\n{scope}\\nn = {dt['total_isolates']:,}", fillcolor="#0F6E5C", fontcolor="#FFFFFF", color="#094237"];
        AST_Y [label="Lab Tested (AST)\\n{dt['ast_cov']*100:.0f}%", fillcolor="#E6F4F0", color="#0F6E5C"];
        AST_N [label="Empirical Guess\\n{(1-dt['ast_cov'])*100:.0f}%", fillcolor="#F1F5F9", color="#64748B"];

        S [label="Susceptible (S)\\n{dt['p_s']*100:.1f}% ({dt['tot_s']:,})", fillcolor="#DCFCE7", color="#16A34A"];
        I [label="Intermediate (I)\\n{dt['p_i']*100:.1f}% ({dt['tot_i']:,})", fillcolor="#FEF3C7", color="#D97706"];
        R [label="Resistant (R)\\n{dt['p_r']*100:.1f}% ({dt['tot_r']:,})", fillcolor="#FEE2E2", color="#DC2626"];

        RC [label="Right Drug First Time\\n{dt['p_concordant_r']*100:.0f}%", fillcolor="#FEF9C3", color="#CA8A04"];
        RD [label="Wrong / Delayed Drug\\n{dt['p_discordant_r']*100:.0f}%", fillcolor="#FECACA", color="#B91C1C"];

        S_OUT [label="Deaths {dt['cfr_s']*100:.1f}% | {format_compact_money(dt['cost_s_usd'], fx, curr)}", fillcolor="#FFFFFF", color="#16A34A"];
        I_OUT [label="Deaths {dt['cfr_i']*100:.1f}% | {format_compact_money(dt['cost_i_usd'], fx, curr)}", fillcolor="#FFFFFF", color="#D97706"];
        RC_OUT [label="Deaths {dt['cfr_r_conc']*100:.1f}% | {format_compact_money(dt['cost_r_conc_usd'], fx, curr)}", fillcolor="#FFFFFF", color="#CA8A04"];
        RD_OUT [label="Deaths {dt['cfr_r_disc']*100:.1f}% | {format_compact_money(dt['cost_r_disc_usd'], fx, curr)}", fillcolor="#FFFFFF", color="#B91C1C"];

        ROOT -> AST_Y; ROOT -> AST_N;
        AST_Y -> S; AST_Y -> I; AST_Y -> R;
        AST_N -> S; AST_N -> I; AST_N -> R;
        S -> S_OUT; I -> I_OUT; R -> RC; R -> RD;
        RC -> RC_OUT; RD -> RD_OUT;
    }}
    """
    try:
        st.graphviz_chart(dot_src, use_container_width=True)
    except Exception:
        st.dataframe(pd.DataFrame([
            {"Pathway": "Susceptible (S)", "Count": dt["tot_s"], "Share_%": round(dt["p_s"]*100, 1), "Death_Rate_%": round(dt["cfr_s"]*100, 1)},
            {"Pathway": "Intermediate (I)", "Count": dt["tot_i"], "Share_%": round(dt["p_i"]*100, 1), "Death_Rate_%": round(dt["cfr_i"]*100, 1)},
            {"Pathway": "Resistant (R)", "Count": dt["tot_r"], "Share_%": round(dt["p_r"]*100, 1), "Death_Rate_%": round(dt["cfr_r"]*100, 1)},
        ]), use_container_width=True)

    g1, g2 = st.columns(2)
    with g1:
        st.caption(f"S / I / R Breakdown — {scope}")
        sir_chart_df = pd.DataFrame({
            "Category": ["Susceptible (S)", "Intermediate (I)", "Resistant (R)"],
            "Isolates": [dt["tot_s"], dt["tot_i"], dt["tot_r"]],
        }).set_index("Category")
        st.bar_chart(sir_chart_df)
    with g2:
        st.caption(f"Antibiotic Mix (AWaRe) — {scope}")
        aware_chart_df = pd.DataFrame({
            "Group": ["Access", "Watch", "Reserve"],
            "Share_%": [sh["Access"], sh["Watch"], sh["Reserve"]],
        }).set_index("Group")
        st.bar_chart(aware_chart_df)

    st.markdown(
        f'<div class="lay-card"><h4>What These Numbers Mean (Plain Language)</h4><ul>'
        f'<li><strong>Resistance picture:</strong> Out of <strong>{dt["total_isolates"]:,}</strong> tested infections in <strong>{scope}</strong>, '
        f'<strong>{dt["p_r"]*100:.1f}%</strong> did not respond normally to standard antibiotics, <strong>{dt["p_i"]*100:.1f}%</strong> were borderline (intermediate), '
        f'and <strong>{dt["p_s"]*100:.1f}%</strong> were easily treatable.</li>'
        f'<li><strong>Patient impact:</strong> Better lab testing and antibiotic guidance under <strong>{pkg}</strong> bring expected acute death risk from '
        f'<strong>{dt["expected_cfr"]*100:.1f}%</strong> down toward <strong>{base["cfr1"]:.1f}%</strong> in the 10-year model and keep average stays around <strong>{dt["expected_los"]:.1f} days</strong>.</li>'
        f'<li><strong>Money vs. health gain:</strong> Over 10 years, the extra net cost is <strong>{kpi_dc_exact}</strong> for <strong>{base["eff"]:,.1f}</strong> {met}. '
        f'In <strong>{prob_ce:.1f}%</strong> of simulated runs, this package gives better value than doing nothing.</li>'
        f'</ul></div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<div class="rec-card"><strong>💡 Suggestion for the Decision Maker ({verdict_short}):</strong> {suggestion_text}</div>',
        unsafe_allow_html=True,
    )

with tab1:
    st.subheader(f"Cost-Effectiveness Frontier & PSA — {scope}")
    st.scatter_chart(fdf, x="Effect", y="Inc_Cost_USD", color="Status")
    st.table(fdf)
    ceaf_rows = []
    for w in [0, 101, 250, 500, 800, 1319, 1362, 2000]:
        nmb_w = eff_matrix * w - cost_matrix
        best_idx = nmb_w.argmax(axis=1)
        probs = {k: round(float((best_idx == j).mean() * 100), 1) for j, k in enumerate(pkg_names)}
        opt_idx = int(nmb_w.mean(axis=0).argmax())
        ceaf_rows.append({"WTP_USD": w, "CEAF_Optimal_Pkg": pkg_names[opt_idx], "CEAF_Prob_%": probs[pkg_names[opt_idx]], f"{pkg}_Prob_%": probs[pkg]})
    st.table(pd.DataFrame(ceaf_rows))

with tab2:
    st.subheader(f"10-Year Budget Trajectory & Multi-Payer Split — {scope}")
    st.bar_chart(base_tr_df.set_index("Year")[["Net_BIA_Nom_USD", "CapEx_Real_USD", "OpEx_Real_USD"]])
    moh_pct = float(min_map.get("moh_share_pct", 60))
    nhif_pct = float(min_map.get("nhif_share_pct", 25))
    oop_pct = max(0.0, 100.0 - moh_pct - nhif_pct)
    active_donors = donor_df[donor_df["active"] == 1] if not donor_df.empty else pd.DataFrame()
    donor_total_tzs = float(active_donors["commitment_tzs"].sum()) if not active_donors.empty else 0.0
    gross_nom_tzs = base["gross10_nom"] * fx
    net_domestic_tzs = max(0.0, gross_nom_tzs - donor_total_tzs)

    payer_df = pd.DataFrame([
        {"Funding Source": "Donor Co-Financing (Optional)", "Amount_TZS": f"TZS {donor_total_tzs:,.0f}"},
        {"Funding Source": f"MoH / Treasury ({moh_pct:.0f}% of domestic)", "Amount_TZS": f"TZS {net_domestic_tzs * moh_pct / 100:,.0f}"},
        {"Funding Source": f"NHIF ({nhif_pct:.0f}% of domestic)", "Amount_TZS": f"TZS {net_domestic_tzs * nhif_pct / 100:,.0f}"},
        {"Funding Source": f"Out-of-Pocket ({oop_pct:.0f}% of domestic)", "Amount_TZS": f"TZS {net_domestic_tzs * oop_pct / 100:,.0f}"},
    ])
    st.table(payer_df)

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        pd.DataFrame(summary_rows).to_excel(w, sheet_name="Executive_Summary", index=False)
        scoped_f.to_excel(w, sheet_name="Facilities", index=False)
        sub_sir.to_excel(w, sheet_name="Facility_SIR_Data", index=False)
        drug_costs_df.to_excel(w, sheet_name="Drug_Costs", index=False)
        fdf.to_excel(w, sheet_name="Frontier_ICER", index=False)
        base_tr_df.to_excel(w, sheet_name="Trajectory_BIA", index=False)
        payer_df.to_excel(w, sheet_name="Multi_Payer_BIA", index=False)
        donor_df.to_excel(w, sheet_name="Donor_Config", index=False)
        audit_df.to_excel(w, sheet_name="Audit_Log", index=False)
    st.download_button("📥 Export Complete 9-Sheet HTA Dossier (.xlsx)", buf.getvalue(), "Tanzania_AMR_HTA_Live.xlsx", key="dl_xlsx_btn")

with tab3:
    st.dataframe(CHEERS_2022_TABLE, use_container_width=True)
    st.dataframe(GUIDANCE_STANDARDS, use_container_width=True)

with tab4:
    st.subheader("1. Paste Facility Data (Drug Name + Susceptible / Intermediate / Resistant)")
    raw_sir = st.text_area("Paste CSV or Tab-separated rows here", placeholder="Dodoma Regional Referral Hospital, Klebsiella pneumoniae, Ceftriaxone, Watch, 50, 15, 85, 32000, 7.0", key="tab4_raw_sir")
    if st.button("Save Pasted Facility S/I/R Data (Live Update)", key="tab4_save_sir"):
        c = get_conn(DB_PATH)
        added = 0
        for ln in raw_sir.strip().splitlines():
            if not ln.strip():
                continue
            parts = [p.strip() for p in (ln.split("\t") if "\t" in ln else ln.split(","))]
            if len(parts) < 5:
                st.error(f"Skipped row: {ln}")
                continue
            status_tok = parts[4].strip().lower()
            try:
                if status_tok in {"s", "susceptible", "i", "intermediate", "r", "resistant"}:
                    s_c = 1.0 if status_tok in {"s", "susceptible"} else 0.0
                    i_c = 1.0 if status_tok in {"i", "intermediate"} else 0.0
                    r_c = 1.0 if status_tok in {"r", "resistant"} else 0.0
                    cost_v = float(parts[5]) if len(parts) > 5 and parts[5] else 35000.0
                    los_v = float(parts[6]) if len(parts) > 6 and parts[6] else 7.0
                else:
                    if len(parts) < 7:
                        st.error(f"Skipped aggregate row: {ln}")
                        continue
                    s_c, i_c, r_c = float(parts[4]), float(parts[5]), float(parts[6])
                    cost_v = float(parts[7]) if len(parts) > 7 and parts[7] else 35000.0
                    los_v = float(parts[8]) if len(parts) > 8 and parts[8] else 7.0
                c.execute("INSERT INTO sir_data(fac,bug,drug,aware,s_cnt,i_cnt,r_cnt,cost_tzs,los_days,sector,status) VALUES(?,?,?,?,?,?,?,?,?,'Human','Approved')", (parts[0], parts[1], parts[2], parts[3], s_c, i_c, r_c, cost_v, los_v))
                added += 1
            except ValueError:
                st.error(f"Invalid number in row: {ln}")
        c.commit(); c.close()
        if added:
            log_audit(usr["u"], "PASTE_SIR_DATA", f"Added {added} live S/I/R rows")
            st.success(f"Added {added} rows — AMR Tree & Markov updated live!")
            st.rerun()

    st.subheader("2. Tanzania AWaRe Antibiotic Catalog & Live Cost Editor (TZS per Course)")
    aware_filter = st.selectbox("Filter Catalog by AWaRe Group", ["All", "Access", "Watch", "Reserve"], key="tab4_aware_filter")
    catalog_view = drug_costs_df if aware_filter == "All" else drug_costs_df[drug_costs_df["aware"] == aware_filter]
    edited_costs = st.data_editor(catalog_view[["drug", "aware", "course_cost_tzs", "duration_days", "source_note"]], num_rows="dynamic", use_container_width=True, key=f"drug_cost_editor_{aware_filter}")
    if st.button("Save Updated Drug Costs (Live Update)", key="tab4_save_costs"):
        c = get_conn(DB_PATH)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for r in edited_costs.itertuples(index=False):
            if str(r.drug).strip():
                c.execute("INSERT OR REPLACE INTO drug_costs(drug,aware,course_cost_tzs,duration_days,source_note,updated_at) VALUES(?,?,?,?,?,?)", (str(r.drug).strip(), str(r.aware).strip(), float(r.course_cost_tzs), float(r.duration_days), str(r.source_note), now))
        c.commit(); c.close()
        log_audit(usr["u"], "UPDATE_DRUG_COSTS", f"Updated {aware_filter} drug course costs table")
        st.success("Drug costs saved — AMR Tree, Markov & BIA recalculated live!")
        st.rerun()

    st.subheader(f"Current Live S/I/R Dataset — {scope}")
    st.dataframe(sub_sir, use_container_width=True)

with tab5:
    st.subheader("1. Ministry of Health / Treasury Data")
    m1, m2, m3, m4, m5 = st.columns(5, vertical_alignment="bottom")
    new_env = m1.number_input("NAP-AMR Envelope (TZS)", value=nap_env_tzs, step=1_000_000_000.0, key="tab5_nap_env")
    new_fx = m2.number_input("BoT FX (TZS/USD)", value=saved_fx, step=10.0, key="tab5_bot_fx")
    new_moh = m3.number_input("MoH Share (%)", 0, 100, int(float(min_map.get("moh_share_pct", 60))), key="tab5_moh_pct")
    new_nhif = m4.number_input("NHIF Share (%)", 0, 100, int(float(min_map.get("nhif_share_pct", 25))), key="tab5_nhif_pct")
    new_note = m5.text_input("Policy Note", value=min_map.get("policy_note", ""), key="tab5_policy_note")
    if st.button("Save Ministry Data", key="tab5_save_ministry"):
        c = get_conn(DB_PATH)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for k, v in [("nap_amr_envelope_tzs", str(new_env)), ("fx_tzs_per_usd", str(new_fx)), ("moh_share_pct", str(new_moh)), ("nhif_share_pct", str(new_nhif)), ("policy_note", new_note)]:
            c.execute("INSERT OR REPLACE INTO ministry_config(key,val_text,updated_at) VALUES(?,?,?)", (k, v, now))
        c.commit(); c.close()
        st.session_state["top_bot_fx"] = float(new_fx)
        log_audit(usr["u"], "UPDATE_MINISTRY_DATA", f"Envelope={new_env:,.0f} TZS, FX={new_fx}, MoH={new_moh}%, NHIF={new_nhif}%")
        st.success("Ministry data saved live!")
        st.rerun()

    st.subheader("2. Optional Donor Data (Only When Needed)")
    use_donor = st.checkbox("Add or manage Donor Co-Financing (CDC / WHO / Global Fund)", value=not donor_df.empty, key="tab5_use_donor")
    if use_donor:
        d1, d2, d3 = st.columns(3, vertical_alignment="bottom")
        d_name = d1.text_input("Donor / Partner Name", placeholder="CDC Tanzania", key="tab5_donor_name")
        d_amt = d2.number_input("Commitment (TZS)", value=0.0, step=100_000_000.0, key="tab5_donor_amt")
        d_focus = d3.text_input("Focus Area", placeholder="Lab AST / AMS Training", key="tab5_donor_focus")
        if st.button("Add Donor Commitment", key="tab5_add_donor") and d_name.strip():
            c = get_conn(DB_PATH)
            c.execute("INSERT INTO donor_config(donor_name,commitment_tzs,focus_area,active,updated_at) VALUES(?,?,?,1,?)", (d_name.strip(), float(d_amt), d_focus.strip(), datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
            c.commit(); c.close()
            log_audit(usr["u"], "ADD_DONOR", f"{d_name}: {d_amt:,.0f} TZS")
            st.rerun()
        if not donor_df.empty:
            st.dataframe(donor_df, use_container_width=True)
            if st.button("Clear All Donor Entries", key="tab5_clear_donors"):
                c = get_conn(DB_PATH)
                c.execute("DELETE FROM donor_config")
                c.commit(); c.close()
                st.rerun()

    st.subheader("3. Password Management (Self-Service & Admin)")
    p1c, p2c, p3c = st.columns(3, vertical_alignment="bottom")
    cur_pw = p1c.text_input("Current Password", type="password", key="pw_cur")
    new_pw = p2c.text_input("New Password (min 8 chars)", type="password", key="pw_new")
    new_pw2 = p3c.text_input("Confirm New Password", type="password", key="pw_new2")
    if st.button("Change My Password", key="tab5_change_pw"):
        live_users, _ = get_users()
        rec = live_users.get(usr["u"])
        if not rec or not verify_password(cur_pw, rec.get("hash", "")):
            st.error("Current password is incorrect.")
        elif len(new_pw) < 8 or new_pw != new_pw2:
            st.error("New passwords must match and be at least 8 characters.")
        else:
            update_user_password(usr["u"], new_pw, usr["u"], "PASSWORD_CHANGE")
            st.success("Password updated.")
            st.rerun()

    if usr["role"] == "Admin" and not auth_users_df.empty:
        st.dataframe(auth_users_df, use_container_width=True)
        r1, r2 = st.columns(2, vertical_alignment="bottom")
        target_u = r1.selectbox("Reset Account", auth_users_df["username"].tolist(), key="tab5_reset_target")
        reset_pw = r2.text_input("Reset Password (min 8 chars)", type="password", key="pw_admin_reset")
        b_col1, b_col2 = st.columns(2)
        if b_col1.button("Reset User Password", key="tab5_reset_btn") and len(reset_pw) >= 8:
            update_user_password(target_u, reset_pw, usr["u"], "ADMIN_PASSWORD_RESET")
            st.success(f"Password rotated for {target_u}.")
            st.rerun()
        if b_col2.button("Re-Seed Starter Accounts (Overwrite SQLite Hashes)", key="tab5_reseed_btn"):
            c = get_conn(DB_PATH)
            seed_starter_auth_users(c.cursor(), overwrite=True)
            c.commit(); c.close()
            log_audit(usr["u"], "RESEED_AUTH_USERS", "Re-seeded starter accounts with fresh salted hashes")
            st.success("Starter accounts re-seeded.")
            st.rerun()

    st.subheader("Audit Log & Snapshot Backup")
    if os.path.exists(DB_PATH):
        with open(DB_PATH, "rb") as dbf:
            st.download_button("🗄️ Download Live SQLite Snapshot (.db)", dbf.read(), "tanzania_35_hospitals_v2_snapshot.db", key="dl_db_btn")
    st.dataframe(audit_df, use_container_width=True)
