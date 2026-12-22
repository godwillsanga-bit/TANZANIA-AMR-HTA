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

DB_PATH = os.environ.get("AMR_DB_PATH", "tanzania_35_hospitals.db")
ALLOW_DEMO_AUTH = os.environ.get("ALLOW_DEMO_AUTH", "").strip().lower() in {"1", "true", "yes"}
NAP_AMR_ENVELOPE_TZS = 61_541_380_950.0  # Tanzania NAP-AMR 2023–2028 costed envelope
DATA_VINTAGE_NOTE = (
    "Anchors: USD/TZS ~2,791.95 (Dec 22, 2026) | "
    "WB GDP/cap ~$1,319 (2025) | "
    "NAP-AMR 2023–2028 ref TZS 61.54B."
)

GUIDANCE_STANDARDS = pd.DataFrame([
    {
        "Framework": "Health Economics (CHEERS 2022 / iDSI)",
        "Application": "3% real discounting for CUA; separate nominal BIA with inflation; strict/extended dominance; CEAC/CEAF/EVPI; rural equity NMB.",
    },
    {
        "Framework": "WHO GLASS & Tricycle One Health",
        "Application": "Human/Animal/Environment stratification, specimen codes (BLD/URN/SPT/STL/SWB/WTR/VET), ESBL E. coli coupling, LOINC/ATC traceability.",
    },
    {
        "Framework": "WHO AWaRe & IPC Core",
        "Application": "Access/Watch/Reserve stewardship framing, ≥60% WHO Access target tracking, bundle CapEx/OpEx separation.",
    },
    {
        "Framework": "CDC AR Lab & Core Elements",
        "Application": "CLSI/EUCAST AST standards, LOW_N<30 statistical suppression flags, rapid culture/AST and facility-level accountability.",
    },
    {
        "Framework": "Tanzania NAP-AMR 2023–2028",
        "Application": "Fiscal-space reconciliation against national costed envelope, multi-payer MoH/Treasury/NHIF/donor handover, audit trail.",
    },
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
        "opportunity_cost_conservative": {
            "value": 101.0,
            "source": "Conservative opportunity-cost floor (verify local HTA committee threshold)",
        },
        "gdp_per_capita_wb_2025": {
            "value": 1319.0,
            "source": "World Bank Tanzania GDP per capita (current US$, 2025)",
        },
        "gdp_per_capita_2026_working": {
            "value": 1362.0,
            "source": "Working 2026 nominal GDP/capita sensitivity anchor (verify NBS/BoT vintage)",
        },
        "custom": {
            "value": 500.0,
            "source": "Committee-specified threshold",
        },
    },
    "model_params": {
        "inapp_sq": {"value": 0.48, "dist": "beta", "p1": 48.0, "p2": 52.0, "citation": "Empirical AMR stewardship baseline"},
        "cfr_base": {"value": 0.16, "dist": "beta", "p1": 16.0, "p2": 84.0, "citation": "Sepsis baseline CFR anchor"},
        "cfr_inapp_add": {"value": 0.18, "dist": "beta", "p1": 18.0, "p2": 82.0, "citation": "Inappropriate therapy mortality penalty"},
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

PKGS = {
    "Status Quo (No New Package)": (1.00, 0.0, 0.0, 0.00, 0.0, 0.0, 0.25),
    "IPC Bundle (WHO Core)": (0.72, 6.8, 0.0, 0.00, 14000.0, 5.0, 0.35),
    "Hospital AMS (TZ & WHO AWaRe)": (0.68, 8.5, 0.0, 0.00, 16500.0, 14.0, 0.25),
    "Rapid Culture/AST (CDC)": (0.64, 13.2, 0.0, 0.00, 24000.0, 18.0, 0.55),
    "Vet Biosecurity (One Health)": (0.84, 0.0, 3.2, 0.45, 18000.0, 4.0, 0.40),
    "Integrated One Health (NAP-AMR)": (0.54, 19.5, 3.2, 0.65, 36000.0, 22.0, 0.35),
}

SEED_FACS = [
    ("Muhimbili National Hospital (MNH)", "Dar es Salaam", "National", 35000, 4000, 6300, 4900, 285000, 1250000, 48.0, 0, "Approved"),
    ("Benjamin Mkapa Hospital (BMH)", "Dodoma", "Zonal", 26000, 5500, 4680, 3510, 275000, 1200000, 50.0, 1, "Approved"),
    ("Bugando Medical Centre (BMC)", "Mwanza", "Zonal", 28000, 5000, 5040, 3780, 270000, 1180000, 50.0, 1, "Draft"),
    ("Kilimanjaro Christian Medical Centre (KCMC)", "Kilimanjaro", "Zonal", 24000, 4500, 4320, 3120, 265000, 1150000, 54.0, 1, "Draft"),
    ("Mbeya Zonal Referral Hospital (MZRH)", "Mbeya", "Zonal", 23000, 5200, 4140, 2990, 265000, 1150000, 51.0, 1, "Draft"),
    ("Mtwara Southern Zone Referral Hospital", "Mtwara", "Zonal", 18000, 4000, 3240, 2250, 260000, 1120000, 53.0, 1, "Draft"),
    ("Mnazi Mmoja Referral Hospital", "Unguja (Zanzibar)", "National/Zonal", 22000, 3500, 3960, 2860, 270000, 1180000, 51.0, 0, "Draft"),
    ("Dodoma Regional Referral Hospital", "Dodoma", "Regional Referral", 18000, 6000, 3240, 2340, 262200, 1131600, 52.0, 1, "Approved"),
    ("Amana Regional Referral Hospital", "Dar es Salaam", "Regional Referral", 21000, 2500, 3780, 2835, 268000, 1160000, 49.0, 0, "Draft"),
    ("Mwananyamala Regional Referral Hospital", "Dar es Salaam", "Regional Referral", 20000, 2200, 3600, 2700, 268000, 1160000, 49.0, 0, "Draft"),
    ("Temeke Regional Referral Hospital", "Dar es Salaam", "Regional Referral", 22000, 2400, 3960, 2970, 268000, 1160000, 48.0, 0, "Draft"),
    ("Mount Meru Regional Referral Hospital", "Arusha", "Regional Referral", 19000, 7500, 3420, 2470, 265000, 1145000, 52.0, 1, "Draft"),
    ("Mawenzi Regional Referral Hospital", "Kilimanjaro", "Regional Referral", 16000, 5000, 2880, 2000, 260000, 1120000, 55.0, 1, "Draft"),
    ("Bombo Regional Referral Hospital", "Tanga", "Regional Referral", 18500, 5500, 3330, 2405, 262000, 1130000, 53.0, 1, "Draft"),
    ("Morogoro Regional Referral Hospital", "Morogoro", "Regional Referral", 19500, 6200, 3510, 2535, 262000, 1135000, 51.0, 1, "Draft"),
    ("Tumbi Regional Referral Hospital", "Pwani", "Regional Referral", 17500, 4800, 3150, 2275, 264000, 1140000, 52.0, 1, "Draft"),
    ("Sekou-Toure Regional Referral Hospital", "Mwanza", "Regional Referral", 19000, 5800, 3420, 2470, 262000, 1130000, 51.0, 1, "Draft"),
    ("Bukoba Regional Referral Hospital", "Kagera", "Regional Referral", 16500, 6500, 2970, 2060, 258000, 1110000, 54.0, 1, "Draft"),
    ("Musoma Regional Referral Hospital", "Mara", "Regional Referral", 16000, 7000, 2880, 2080, 258000, 1115000, 52.0, 1, "Draft"),
    ("Shinyanga Regional Referral Hospital", "Shinyanga", "Regional Referral", 17000, 8500, 3060, 2210, 260000, 1120000, 51.0, 1, "Draft"),
    ("Geita Regional Referral Hospital", "Geita", "Regional Referral", 17500, 6800, 3150, 2275, 260000, 1125000, 50.0, 1, "Draft"),
    ("Simiyu Regional Referral Hospital", "Simiyu", "Regional Referral", 15000, 8200, 2700, 1950, 256000, 1105000, 53.0, 1, "Draft"),
    ("Singida Regional Referral Hospital", "Singida", "Regional Referral", 15500, 7800, 2790, 1940, 258000, 1110000, 54.0, 1, "Draft"),
    ("Kitete Regional Referral Hospital", "Tabora", "Regional Referral", 17500, 8000, 3150, 2275, 260000, 1120000, 52.0, 1, "Draft"),
    ("Maweni Regional Referral Hospital", "Kigoma", "Regional Referral", 16500, 5200, 2970, 2060, 258000, 1110000, 54.0, 1, "Draft"),
    ("Katavi Regional Referral Hospital", "Katavi", "Regional Referral", 13500, 6500, 2430, 1690, 255000, 1100000, 55.0, 1, "Draft"),
    ("Manyara Regional Referral Hospital", "Manyara", "Regional Referral", 14500, 8800, 2610, 1810, 256000, 1105000, 54.0, 1, "Draft"),
    ("Iringa Regional Referral Hospital", "Iringa", "Regional Referral", 16500, 5400, 2970, 2145, 260000, 1125000, 53.0, 1, "Draft"),
    ("Mbeya Regional Referral Hospital", "Mbeya", "Regional Referral", 17500, 5600, 3150, 2275, 262000, 1130000, 51.0, 1, "Draft"),
    ("Njombe Regional Referral Hospital", "Njombe", "Regional Referral", 14000, 4600, 2520, 1750, 258000, 1110000, 55.0, 1, "Draft"),
    ("Songwe Regional Referral Hospital", "Songwe", "Regional Referral", 14500, 5800, 2610, 1810, 256000, 1105000, 54.0, 1, "Draft"),
    ("Songea Regional Referral Hospital", "Ruvuma", "Regional Referral", 16000, 5100, 2880, 2000, 258000, 1115000, 53.0, 1, "Draft"),
    ("Sumbawanga Regional Referral Hospital", "Rukwa", "Regional Referral", 15000, 6400, 2700, 1875, 256000, 1105000, 54.0, 1, "Draft"),
    ("Sokoine Regional Referral Hospital", "Lindi", "Regional Referral", 14500, 4200, 2610, 1810, 256000, 1105000, 54.0, 1, "Draft"),
    ("Ligula Regional Referral Hospital", "Mtwara", "Regional Referral", 15500, 4400, 2790, 1940, 258000, 1110000, 53.0, 1, "Draft"),
]

SEED_BUGS = [
    ("Dodoma Regional Referral Hospital", "Klebsiella pneumoniae", "Ceftriaxone", "Watch", 420, 265, "Meropenem", "Reserve", 480000, 6.5, "Human", "HAI", "BLD", "630-4", "KLEPNE", "56483005", "CLSI", "ESBL", "J01DD04", "J01DH02", 42.1, "OK", "Draft"),
    ("Benjamin Mkapa Hospital (BMH)", "Klebsiella pneumoniae", "Ceftriaxone", "Watch", 560, 355, "Meropenem", "Reserve", 500000, 7.0, "Human", "HAI", "BLD", "630-4", "KLEPNE", "56483005", "CLSI", "ESBL", "J01DD04", "J01DH02", 48.3, "OK", "Draft"),
    ("Muhimbili National Hospital (MNH)", "Klebsiella pneumoniae", "Ceftriaxone", "Watch", 890, 610, "Meropenem", "Reserve", 520000, 7.5, "Human", "HAI", "BLD", "630-4", "KLEPNE", "56483005", "CLSI", "CRE/ESBL", "J01DD04", "J01DH02", 61.4, "OK", "Approved"),
]

CHEERS_2022_TABLE = pd.DataFrame([
    {"Item": "1–2. Title & Abstract", "Status": "Compliant", "Notes": "Tanzania 35-hospital AMR HTA, CUA, BIA & One Health"},
    {"Item": "5. Perspective", "Status": "Compliant", "Notes": "Societal (One Health) & Healthcare Payer"},
    {"Item": "13. Discounting & Inflation", "Status": "Compliant", "Notes": "3% real discounting; separate nominal BIA uplift"},
    {"Item": "16. Analytics & Uncertainty", "Status": "Compliant", "Notes": "Cached PSA, CEAC, CEAF, EVPI, Tornado, Frontier"},
    {"Item": "20. Distributional Equity", "Status": "Compliant", "Notes": "Rural-weighted NMB + tier coverage equity audit"},
    {"Item": "24. Governance & Conflicts", "Status": "Compliant", "Notes": "Auto-salted pbkdf2_hmac, password rotation, audit_log"},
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
  candidate = hash_password(password, salt_hex).split("$", 1)[1]
  return secrets.compare_digest(candidate, dk_hex)


def ensure_columns(cur: sqlite3.Cursor, table: str, cols_ddl: dict[str, str]):
  existing = {r[1] for r in cur.execute(f"PRAGMA table_info({table})").fetchall()}
  for col, ddl in cols_ddl.items():
    if col not in existing:
      cur.execute(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}")


def init_db(db_path: str):
  conn = get_conn(db_path)
  cur = conn.cursor()
  cur.execute(
      "CREATE TABLE IF NOT EXISTS facs("
      "name TEXT PRIMARY KEY, reg TEXT, tier TEXT, pop REAL, herd REAL, "
      "susc REAL, res REAL, cs REAL, cr REAL, acc REAL, is_rural INTEGER DEFAULT 1, status TEXT DEFAULT 'Draft')"
  )
  cur.execute(
      "CREATE TABLE IF NOT EXISTS bugs("
      "id INTEGER PRIMARY KEY AUTOINCREMENT, fac TEXT, bug TEXT, d1 TEXT, aw1 TEXT, "
      "tst REAL, rn REAL, d2 TEXT, aw2 TEXT, tzs REAL, dys REAL)"
  )
  ensure_columns(cur, "facs", {"is_rural": "INTEGER DEFAULT 1", "status": "TEXT DEFAULT 'Draft'"})
  ensure_columns(cur, "bugs", {
      "sector": "TEXT DEFAULT 'Human'", "origin": "TEXT DEFAULT 'HAI'", "specimen": "TEXT DEFAULT 'BLD'",
      "loinc_code": "TEXT DEFAULT ''", "whonet_org": "TEXT DEFAULT ''", "snomed_org": "TEXT DEFAULT ''",
      "ast_std": "TEXT DEFAULT 'CLSI'", "phenotype": "TEXT DEFAULT ''", "atc_d1": "TEXT DEFAULT ''",
      "atc_d2": "TEXT DEFAULT ''", "ddd_per_1k": "REAL DEFAULT 0.0", "ref_status": "TEXT DEFAULT 'OK'",
      "status": "TEXT DEFAULT 'Draft'",
  })
  cur.execute(
      "CREATE TABLE IF NOT EXISTS one_health_env("
      "id INTEGER PRIMARY KEY AUTOINCREMENT, region TEXT, sector TEXT, site_type TEXT, "
      "indicator_org TEXT, esbl_pct REAL, carbapenem_flag TEXT, residue_ppm REAL, "
      "sampled_yr INTEGER, status TEXT DEFAULT 'Draft')"
  )
  ensure_columns(cur, "one_health_env", {"status": "TEXT DEFAULT 'Draft'"})
  cur.execute(
      "CREATE TABLE IF NOT EXISTS params_registry("
      "key TEXT PRIMARY KEY, value REAL, dist TEXT, p1 REAL, p2 REAL, citation TEXT, updated_at TEXT)"
  )
  cur.execute(
      "CREATE TABLE IF NOT EXISTS audit_log("
      "id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, user TEXT, action TEXT, details TEXT)"
  )
  cur.execute(
      "CREATE TABLE IF NOT EXISTS auth_users("
      "username TEXT PRIMARY KEY, hash TEXT NOT NULL, name TEXT NOT NULL, "
      "org TEXT NOT NULL, role TEXT NOT NULL, fac TEXT NOT NULL, "
      "must_change INTEGER DEFAULT 1, updated_at TEXT NOT NULL)"
  )
  cur.execute("UPDATE bugs SET sector='Human' WHERE sector IS NULL OR TRIM(sector)=''")
  cur.execute("UPDATE bugs SET specimen='BLD' WHERE specimen IS NULL OR TRIM(specimen)=''")
  cur.execute("UPDATE bugs SET ast_std='CLSI' WHERE ast_std IS NULL OR TRIM(ast_std)=''")
  cur.execute("UPDATE bugs SET status='Draft' WHERE status IS NULL OR TRIM(status)=''")
  cur.execute(
      "DELETE FROM bugs WHERE id NOT IN ("
      "SELECT MIN(id) FROM bugs "
      "GROUP BY fac, bug, COALESCE(sector,'Human'), COALESCE(specimen,'BLD'), "
      "COALESCE(ast_std,'CLSI'), d1, d2, tst, rn)"
  )
  try:
    cur.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_bugs_strict_dedup "
        "ON bugs(fac, bug, sector, specimen, ast_std, d1, d2, tst, rn)"
    )
  except sqlite3.OperationalError:
    cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_bugs_strict_dedup_nonunique "
        "ON bugs(fac, bug, sector, specimen, ast_std, d1, d2, tst, rn)"
    )
  if cur.execute("SELECT COUNT(*) FROM facs").fetchone()[0] == 0:
    cur.executemany("INSERT OR IGNORE INTO facs VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", SEED_FACS)
  if cur.execute("SELECT COUNT(*) FROM bugs").fetchone()[0] == 0:
    cur.executemany(
        "INSERT OR IGNORE INTO bugs("
        "fac,bug,d1,aw1,tst,rn,d2,aw2,tzs,dys,sector,origin,specimen,loinc_code,"
        "whonet_org,snomed_org,ast_std,phenotype,atc_d1,atc_d2,ddd_per_1k,ref_status,status) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        SEED_BUGS,
    )
  if cur.execute("SELECT COUNT(*) FROM one_health_env").fetchone()[0] == 0:
    cur.executemany(
        "INSERT INTO one_health_env(region,sector,site_type,indicator_org,esbl_pct,carbapenem_flag,residue_ppm,sampled_yr,status) "
        "VALUES(?,?,?,?,?,?,?,?,?)",
        [
            ("Dodoma", "Environment", "Hospital Wastewater", "Escherichia coli", 42.0, "Monitor", 0.18, 2026, "Draft"),
            ("Dar es Salaam", "Animal", "Broiler Poultry Farm", "Escherichia coli", 36.5, "Watch", 0.31, 2026, "Draft"),
            ("Mwanza", "Environment", "Surface Water / Lake", "Escherichia coli", 24.0, "None", 0.09, 2026, "Draft"),
        ],
    )
  if cur.execute("SELECT COUNT(*) FROM params_registry").fetchone()[0] == 0:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    rows = [
        (k, float(m["value"]), m["dist"], float(m["p1"]), float(m["p2"]), m["citation"], now)
        for k, m in DEFAULT_PARAMS_CFG["model_params"].items()
    ]
    cur.executemany("INSERT OR IGNORE INTO params_registry VALUES(?,?,?,?,?,?,?)", rows)
  conn.commit()
  conn.close()


def log_audit(user: str, action: str, details: str):
  conn = get_conn(DB_PATH)
  conn.execute(
      "INSERT INTO audit_log(ts,user,action,details) VALUES(?,?,?,?)",
      (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), user, action, details),
  )
  conn.commit()
  conn.close()


def seed_default_auth_users(db_path: str = DB_PATH) -> list[tuple[str, str, str]]:
  conn = get_conn(db_path)
  cur = conn.cursor()
  existing = cur.execute("SELECT COUNT(*) FROM auth_users").fetchone()[0]
  if existing > 0:
    conn.close()
    return []
  starters = [
      ("hepia_admin", "Lead Health Economist", "HEPIA Consultancy", "Admin", "ALL"),
      ("moh_tanzania", "NAP-AMR Coordinator", "Ministry of Health Tanzania", "Executive", "ALL"),
      ("cdc_who_partner", "AMR Technical Advisor", "CDC / WHO Tanzania", "Executive", "ALL"),
  ]
  now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  issued = []
  for u, name, org, role, fac in starters:
    temp_pw = secrets.token_urlsafe(12)
    cur.execute(
        "INSERT OR IGNORE INTO auth_users(username,hash,name,org,role,fac,must_change,updated_at) "
        "VALUES(?,?,?,?,?,?,1,?)",
        (u, hash_password(temp_pw), name, org, role, fac, now),
    )
    issued.append((u, role, temp_pw))
  conn.commit()
  conn.close()
  log_audit("SYSTEM", "AUTO_PROVISION_USERS", f"Generated {len(issued)} initial salted accounts")
  return issued


def get_users() -> tuple[dict, str]:
  users = {}
  source = "sqlite_managed"
  if "auth_users" in st.secrets:
    for k, v in st.secrets["auth_users"].items():
      users[k] = {**dict(v), "must_change": False}
    source = "secrets"

  conn = get_conn(DB_PATH)
  rows = conn.execute(
      "SELECT username, hash, name, org, role, fac, must_change FROM auth_users"
  ).fetchall()
  conn.close()
  for u, h, name, org, role, fac, must_change in rows:
    users[u] = {
        "hash": h, "name": name, "org": org, "role": role, "fac": fac, "must_change": bool(must_change)
    }
    if source == "secrets":
      source = "secrets+sqlite"

  if not users and ALLOW_DEMO_AUTH:
    demo_plain = {
        "hepia_admin": ("HEPIA2026", "Lead Health Economist", "HEPIA Consultancy", "Admin", "ALL"),
        "moh_tanzania": ("MOH2026", "NAP-AMR Coordinator", "Ministry of Health Tanzania", "Executive", "ALL"),
    }
    return {
        u: {"hash": hash_password(pw), "name": name, "org": org, "role": role, "fac": fac, "must_change": False}
        for u, (pw, name, org, role, fac) in demo_plain.items()
    }, "demo_opt_in"

  return users, ("missing" if not users else source)


def update_user_password(username: str, new_password: str, actor: str, action: str = "PASSWORD_CHANGE"):
  conn = get_conn(DB_PATH)
  conn.execute(
      "UPDATE auth_users SET hash=?, must_change=0, updated_at=? WHERE username=?",
      (hash_password(new_password), datetime.now().strftime("%Y-%m-%d %H:%M:%S"), username),
  )
  conn.commit()
  conn.close()
  log_audit(actor, action, f"Rotated salted hash for {username}")


def db_fingerprint(db_path: str) -> str:
  conn = get_conn(db_path)
  cur = conn.cursor()
  p_ver = cur.execute("SELECT COALESCE(MAX(updated_at), ''), COUNT(*) FROM params_registry").fetchone()
  a_ver = cur.execute("SELECT COALESCE(MAX(id), 0) FROM audit_log").fetchone()
  f_ver = cur.execute("SELECT COUNT(*), COALESCE(SUM(CASE WHEN status='Approved' THEN 1 ELSE 0 END), 0) FROM facs").fetchone()
  b_ver = cur.execute("SELECT COUNT(*), COALESCE(SUM(CASE WHEN status='Approved' THEN 1 ELSE 0 END), 0) FROM bugs").fetchone()
  conn.close()
  return f"{p_ver}|{a_ver}|{f_ver}|{b_ver}"


def load_params(db_path: str, json_path: str = "params.json") -> dict:
  cfg = json.loads(json.dumps(DEFAULT_PARAMS_CFG))
  if os.path.exists(json_path):
    with open(json_path, "r", encoding="utf-8") as f:
      disk_cfg = json.load(f)
      cfg["meta"].update(disk_cfg.get("meta", {}))
      cfg["wtp_benchmarks_usd"].update(disk_cfg.get("wtp_benchmarks_usd", {}))
  conn = get_conn(db_path)
  rows = conn.execute("SELECT key, value, dist, p1, p2, citation FROM params_registry").fetchall()
  conn.close()
  for k, val, dist, p1, p2, cit in rows:
    cfg["model_params"][k] = {"value": val, "dist": dist, "p1": p1, "p2": p2, "citation": cit}
  return cfg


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


def simulate_markov(
    pop, herd, ps, pr, mis, mir, rr, cp, ca, sr, fc, capex_share,
    persp, met, wtp_usd, dr, ir, uplift, p_cfg, rural_share=0.65, env_coupling=0.0,
):
  in_sq = float(p_cfg["inapp_sq"]["value"])
  in_iv = max(0.08, in_sq * rr)
  cfr0 = float(p_cfg["cfr_base"]["value"]) + float(p_cfg["cfr_inapp_add"]["value"]) * in_sq
  cfr1 = float(p_cfg["cfr_base"]["value"]) + float(p_cfg["cfr_inapp_add"]["value"]) * in_iv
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
    s0, is0, ir0, r0 = (
        max(0.0, s0 * (0.988 - ps - pr)) + r0 * 0.1, s0 * ps, s0 * pr,
        r0 * 0.888 + is0 * 0.943 + ir0 * (0.988 - cfr0),
    )
    s1, is1, ir1, r1 = (
        max(0.0, s1 * (0.988 - ps - pr_i)) + r1 * 0.1, s1 * ps, s1 * pr_i,
        r1 * 0.888 + is1 * 0.943 + ir1 * (0.988 - cfr1),
    )
    df = 1.0 / ((1.0 + dr) ** (t - 0.5))
    inf_f = (1.0 + ir) ** (t - 1)
    da = ((ir0 * float(p_cfg["daly_ir"]["value"]) + is0 * float(p_cfg["daly_is"]["value"]))
          - (ir1 * float(p_cfg["daly_ir"]["value"]) + is1 * float(p_cfg["daly_is"]["value"]))) * df
    qg = ((s1 * float(p_cfg["util_s"]["value"]) + is1 * float(p_cfg["util_is"]["value"]) + ir1 * float(p_cfg["util_ir"]["value"]) + r1 * float(p_cfg["util_r"]["value"]))
          - (s0 * float(p_cfg["util_s"]["value"]) + is0 * float(p_cfg["util_is"]["value"]) + ir0 * float(p_cfg["util_ir"]["value"]) + r0 * float(p_cfg["util_r"]["value"]))) * df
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
      if ((out.loc[i1, "Inc_Cost_USD"] - out.loc[i0, "Inc_Cost_USD"]) / de1 if de1 > 0 else np.inf) > (
          (out.loc[i2, "Inc_Cost_USD"] - out.loc[i1, "Inc_Cost_USD"]) / de2 if de2 > 0 else np.inf
      ):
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
def cached_frontier_and_psa(
    fp: str, pop: float, herd: float, ps: float, pr: float, mis: float, mir: float,
    fac_count: int, persp: str, met: str, wtp_usd: float, dr: float, ir: float,
    uplift: float, rural_share: float, env_coupling: float, n_psa: int, p_cfg_json: str,
):
  p_cfg = json.loads(p_cfg_json)
  pkg_names = list(PKGS.keys())
  frontier_rows = []
  for k in pkg_names:
    rv, cpv, cav, srv, fcv, _, caps_v = PKGS[k]
    out = simulate_markov(pop, herd, ps, pr, mis, mir, rv, cpv, cav, srv, fcv * fac_count, caps_v, persp, met, wtp_usd, dr, ir, uplift, p_cfg, rural_share, env_coupling)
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
      rv, cpv, cav, srv, fcv, _, caps_v = PKGS[k]
      rr_s = 1.0 if rv == 1.0 else float(np.clip(rv * np.exp(rng.normal(0, 0.12)), 0.25, 0.98))
      out = simulate_markov(pop, herd, ps, pr_s, mis, mir_s, rr_s, cpv, cav, srv, fcv * fac_count, caps_v, persp, met, wtp_usd, dr, ir, uplift, p_tmp, rural_share, env_coupling)
      eff_matrix[d, j] = out["eff"]
      cost_matrix[d, j] = out["cd"]
  return fdf, eff_matrix, cost_matrix


def validate_whonet_row(parts: list[str]) -> tuple[bool, str]:
  if len(parts) < 14:
    return False, "Need >=14 fields: fac,bug,d1,aw1,tst,rn,d2,aw2,tzs,dys,sector,origin,specimen,ast_std[,loinc,atc1,atc2,ddd]"
  if parts[10].strip() not in {"Human", "Animal", "Environment"}:
    return False, f"Invalid sector '{parts[10].strip()}'"
  if parts[12].strip() not in {"BLD", "URN", "SPT", "STL", "SWB", "WTR", "VET"}:
    return False, f"Invalid specimen '{parts[12].strip()}'"
  if parts[13].strip() not in {"CLSI", "EUCAST"}:
    return False, f"Invalid ast_std '{parts[13].strip()}'"
  try:
    tst, rn = float(parts[4]), float(parts[5])
    float(parts[8]); float(parts[9])
  except ValueError:
    return False, "Numeric fields (tst, rn, tzs, dys) must be valid numbers."
  if tst <= 0 or rn < 0 or rn > tst:
    return False, "Invalid isolate counts: require tst > 0 and 0 <= rn <= tst."
  return True, "OK"


init_db(DB_PATH)
cfg = load_params(DB_PATH)
p_cfg = cfg["model_params"]
users, auth_source = get_users()

if "usr" not in st.session_state:
  st.title("🇹🇿 Tanzania National AMR HTA & One Health")
  st.caption(DATA_VINTAGE_NOTE)
  if auth_source == "missing":
    st.info("No accounts exist yet. Generate initial salted `pbkdf2_hmac` accounts automatically, or add `[auth_users]` to Secrets.")
    if st.button("Generate Initial Accounts Automatically", type="primary"):
      st.session_state["bootstrap_creds"] = seed_default_auth_users(DB_PATH)
      st.rerun()
    if st.session_state.get("bootstrap_creds"):
      st.warning("Copy these one-time passwords now and rotate them in Tab 5 after signing in:")
      st.dataframe(
          pd.DataFrame(st.session_state["bootstrap_creds"], columns=["Username", "Role", "Temporary Password"]),
          use_container_width=True,
      )
    st.stop()
  if auth_source == "demo_opt_in":
    st.warning("Local demo auth enabled via `ALLOW_DEMO_AUTH=1`. Disable before production.")
  u = st.text_input("Username", placeholder="hepia_admin")
  pw = st.text_input("Password", type="password")
  if st.button("Sign In", type="primary"):
    rec = users.get(u.strip())
    if rec and verify_password(pw, rec["hash"]):
      st.session_state["usr"] = {"u": u.strip(), **rec}
      log_audit(u.strip(), "LOGIN", f"Authenticated session ({auth_source})")
      st.rerun()
    else:
      st.error("Invalid credentials")
  st.stop()

usr = st.session_state["usr"]
top_l, top_r = st.columns([5, 1])
top_l.title("🇹🇿 Tanzania National AMR HTA & One Health")
top_l.caption(f"**{usr['name']}** | {usr['org']} (`{usr['role']}`) | AUTH: `{auth_source.upper()}` | {DATA_VINTAGE_NOTE}")
if usr.get("must_change"):
  st.warning("You are using an auto-generated starter password. Rotate it in **Tab 5 -> Password Management**.")
if top_r.button("Sign Out"):
  del st.session_state["usr"]
  st.rerun()

conn = get_conn(DB_PATH)
facs_df = pd.read_sql_query("SELECT * FROM facs", conn)
bugs_df = pd.read_sql_query("SELECT * FROM bugs", conn)
env_df = pd.read_sql_query("SELECT * FROM one_health_env", conn)
params_df = pd.read_sql_query("SELECT * FROM params_registry", conn)
audit_df = pd.read_sql_query("SELECT * FROM audit_log ORDER BY id DESC LIMIT 150", conn)
auth_users_df = pd.read_sql_query("SELECT username, name, org, role, fac, must_change, updated_at FROM auth_users", conn)
conn.close()

pkg_opts = [k for k in PKGS if k != "Status Quo (No New Package)"]
c1, c2, c3, c4 = st.columns(4)
scope_opts = [usr["fac"]] if usr["role"] == "Facility" else ["ALL FACILITIES (35 Referral Hospitals)"] + facs_df["name"].tolist()
scope = c1.selectbox("1. Scope", scope_opts)
pkg = c2.selectbox("2. Policy Package", pkg_opts, index=min(4, len(pkg_opts) - 1))
wtp_key = c3.selectbox("3. WTP Benchmark", list(cfg["wtp_benchmarks_usd"].keys()), index=1)
wtp_usd = c4.number_input("WTP (USD/unit)", value=float(cfg["wtp_benchmarks_usd"][wtp_key]["value"]), min_value=10.0, step=25.0)
st.caption(cfg["wtp_benchmarks_usd"][wtp_key]["source"])

b1, b2, b3, b4 = st.columns(4)
curr = b1.selectbox("Currency", ["TZS", "USD"])
persp = b2.selectbox("Perspective", ["Societal (One Health)", "Healthcare Payer"])
met = b3.selectbox("Health Metric", ["DALYs Averted", "QALYs Gained"])
fx = b4.number_input("BoT FX (TZS/USD)", value=float(cfg["meta"]["default_fx_tzs_per_usd"]), step=10.0)

i1, i2, i3, i4, i5, i6 = st.columns(6)
dr = i1.number_input("Discount Rate", value=float(cfg["meta"]["discount_rate"]), min_value=0.0, max_value=0.12, step=0.005)
ir = i2.number_input("Inflation (BIA)", value=float(cfg["meta"]["default_inflation_rate"]), min_value=0.0, max_value=0.25, step=0.005)
uplift = i3.number_input("Base Uplift", value=1.0, min_value=0.5, max_value=3.0, step=0.01)
n_psa = i4.selectbox("PSA Draws", [200, 500, 1000], index=1)
env_mean_esbl = float(env_df["esbl_pct"].mean()) if not env_df.empty else 0.0
couple_env = i5.checkbox("Tricycle Spillover", value=True)
include_drafts = i6.checkbox("Include Drafts", value=False)
env_coupling = (env_mean_esbl / 100.0 * 0.25) if couple_env else 0.0

scoped_f = facs_df if scope.startswith("ALL FACILITIES") else facs_df[facs_df["name"] == scope]
approved_f = scoped_f[scoped_f["status"] == "Approved"]
sub_f = scoped_f if (include_drafts or approved_f.empty) else approved_f
if approved_f.empty and not include_drafts:
  st.warning("SEED / DRAFT SENSITIVITY MODE: No Approved rows match this scope; showing Draft/seeded rows for exploration.")
elif include_drafts:
  st.warning("DRAFT / SENSITIVITY MODE ACTIVE: Unverified Draft rows are included in headline outputs.")

scoped_b = bugs_df.copy() if scope.startswith("ALL FACILITIES") else bugs_df[bugs_df["fac"] == scope].copy()
sub_b = scoped_b if include_drafts else scoped_b[scoped_b["status"] == "Approved"].copy()
if not sub_b.empty:
  sub_b["Res_%"] = (sub_b["rn"] / sub_b["tst"].replace(0, 1) * 100).round(1)
  sub_b["Spend_TZS"] = sub_b["rn"] * sub_b["tzs"] * uplift

pop = float(sub_f["pop"].sum()) if not sub_f.empty else 18000.0
herd = float(sub_f["herd"].sum()) if not sub_f.empty else 6000.0
rural_share = float(sub_f["is_rural"].mean()) if not sub_f.empty else 0.65
ps = float(np.clip(sub_f["susc"].sum() / max(1.0, pop), 0.01, 0.6)) if not sub_f.empty else 0.18
pr = float(np.clip(sub_f["res"].sum() / max(1.0, pop), 0.01, 0.5)) if not sub_f.empty else 0.13
mis = float((sub_f["susc"] * sub_f["cs"]).sum() / max(1.0, sub_f["susc"].sum())) * uplift / fx if not sub_f.empty else 95.0
mir = float((sub_f["res"] * sub_f["cr"]).sum() / max(1.0, sub_f["res"].sum())) * uplift / fx if not sub_f.empty else 410.0
fac_count = max(1, len(sub_f))

rr, cp, ca, sr, fc, acc_g, cap_s = PKGS[pkg]
base = simulate_markov(pop, herd, ps, pr, mis, mir, rr, cp, ca, sr, fc * fac_count, cap_s, persp, met, wtp_usd, dr, ir, uplift, p_cfg, rural_share, env_coupling)
base_tr_df = pd.DataFrame(base["tr"])

fp = db_fingerprint(DB_PATH)
fdf, eff_matrix, cost_matrix = cached_frontier_and_psa(
    fp, pop, herd, ps, pr, mis, mir, fac_count, persp, met, wtp_usd, dr, ir, uplift,
    rural_share, env_coupling, n_psa, json.dumps(p_cfg, sort_keys=True),
)

pkg_names = list(PKGS.keys())
nmb_matrix = eff_matrix * wtp_usd - cost_matrix
active_idx = pkg_names.index(pkg)
sq_idx = pkg_names.index("Status Quo (No New Package)")
prob_ce = float((nmb_matrix[:, active_idx] > nmb_matrix[:, sq_idx]).mean() * 100)
evpi = float(np.maximum(0.0, nmb_matrix.max(axis=1)).mean() - max(0.0, nmb_matrix.mean(axis=0).max()))
acc_n = min(85.0, float(sub_f["acc"].mean()) + acc_g) if not sub_f.empty else 60.0
fmt = lambda v: "N/A" if pd.isna(v) else (f"TZS {v*fx:,.0f}" if curr == "TZS" else f"${v:,.1f}")

k1, k2, k3 = st.columns(3)
k1.metric("10-Yr Disc. (3%) ΔC", fmt(base["cd"]))
k2.metric(f"10-Yr {met}", f"{base['eff']:,.1f}")
k3.metric("ICER", fmt(base["icer"]))
k4, k5, k6 = st.columns(3)
k4.metric("Net Monetary Benefit", fmt(base["nmb"]))
k5.metric("WHO Access Share", f"{acc_n:.1f}% (≥60%)")
k6.metric("PSA Prob CE vs SQ | EVPI", f"{prob_ce:.1f}% | {fmt(evpi)}")

tab0, tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "0. Ministerial Brief",
    "1. Frontier, CEAC & CEAF",
    "2. Multi-Payer BIA & Export",
    "3. Validation & Equity",
    "4. One Health Import & QA",
    "5. Params, Scoped Sign-Off & Auth",
])

with tab0:
  fiscal_pct = (base["gross10_nom"] * fx) / NAP_AMR_ENVELOPE_TZS * 100.0
  st.subheader("Executive Ask — Minister of Health, Treasury & Donors")
  e1, e2, e3 = st.columns(3)
  e1.metric("Year-1 Gross Ask", fmt(base["yr1_gross_usd"]))
  e2.metric("10-Yr Nominal BIA vs NAP-AMR Ref", f"{fiscal_pct:.1f}% of TZS 61.54B")
  e3.metric("30-Day CFR Reduction", f"{base['cfr0']:.1f}% → {base['cfr1']:.1f}%")
  brief_md = (
      f"# Tanzania AMR HTA Executive Brief ({scope})\n"
      f"- **Package:** {pkg} | **Perspective:** {persp} | **Mode:** {'Draft/Sensitivity' if include_drafts else 'Approved-first'}\n"
      f"- **The Ask:** Year-1 gross outlay {fmt(base['yr1_gross_usd'])}; 10-yr nominal BIA {fmt(base['gross10_nom'])} ({fiscal_pct:.1f}% of TZS 61.54B NAP-AMR 2023–2028 reference).\n"
      f"- **Expected Return:** {base['eff']:,.1f} {met}; ICER {fmt(base['icer'])}; Rural-equity NMB {fmt(base['eq_nmb'])}.\n"
      f"- **Governance & Risks:** Transition donor share to domestic NHIF/MoH over Years 3–7; archive `.xlsx` + `.db` snapshots after sign-offs.\n"
  )
  st.markdown(brief_md)
  st.download_button("📄 Download Executive Brief (.md)", brief_md, "Tanzania_AMR_Executive_Brief.md")
  st.dataframe(GUIDANCE_STANDARDS, use_container_width=True)

with tab1:
  st.scatter_chart(fdf, x="Effect", y="Inc_Cost_USD", color="Status")
  st.table(fdf)
  ceaf_rows = []
  for w in [0, 101, 250, 500, 800, 1319, 1362, 2000]:
    nmb_w = eff_matrix * w - cost_matrix
    best_idx = nmb_w.argmax(axis=1)
    probs = {k: round(float((best_idx == j).mean() * 100), 1) for j, k in enumerate(pkg_names)}
    opt_idx = int(nmb_w.mean(axis=0).argmax())
    ceaf_rows.append({"WTP_USD": w, "CEAF_Optimal_Pkg": pkg_names[opt_idx], "CEAF_Prob_%": probs[pkg_names[opt_idx]], f"{pkg}_Prob_%": probs[pkg]})
  ceaf_df = pd.DataFrame(ceaf_rows)
  st.line_chart(ceaf_df.set_index("WTP_USD")[["CEAF_Prob_%", f"{pkg}_Prob_%"]])
  st.table(ceaf_df)
  tornado_rows = []
  for k_p in ["inapp_sq", "cfr_inapp_add", "daly_ir", "prod_loss_usd", "equity_weight_rural"]:
    p_lo = {k: dict(v) for k, v in p_cfg.items()}; p_lo[k_p]["value"] = float(p_cfg[k_p]["value"]) * 0.8
    p_hi = {k: dict(v) for k, v in p_cfg.items()}; p_hi[k_p]["value"] = float(p_cfg[k_p]["value"]) * 1.2
    n_lo = simulate_markov(pop, herd, ps, pr, mis, mir, rr, cp, ca, sr, fc * fac_count, cap_s, persp, met, wtp_usd, dr, ir, uplift, p_lo, rural_share, env_coupling)["nmb"]
    n_hi = simulate_markov(pop, herd, ps, pr, mis, mir, rr, cp, ca, sr, fc * fac_count, cap_s, persp, met, wtp_usd, dr, ir, uplift, p_hi, rural_share, env_coupling)["nmb"]
    tornado_rows.append({"Parameter": k_p, "Swing_USD": round(abs(n_hi - n_lo), 1)})
  st.bar_chart(pd.DataFrame(tornado_rows).sort_values("Swing_USD", ascending=False).set_index("Parameter"))

with tab2:
  bia_basis = st.radio("BIA Basis", ["Nominal (Inflation-Adjusted)", f"Real (Constant {cfg['meta']['base_year']})"], horizontal=True)
  cols = ["Net_BIA_Nom_USD"] if bia_basis.startswith("Nominal") else ["CapEx_Real_USD", "OpEx_Real_USD", "Net_BIA_Real_USD"]
  st.bar_chart(base_tr_df.set_index("Year")[cols])
  gross_base = base["gross10_nom"] if bia_basis.startswith("Nominal") else base["gross10_real"]
  p1, p2, p3, p4 = st.columns(4)
  s_moh = p1.number_input("MoH / Treasury %", 0, 100, 45)
  s_nhif = p2.number_input("NHIF / Insurance %", 0, 100, 20)
  s_donor = p3.number_input("CDC / WHO / Donors %", 0, 100, 30)
  s_oop = max(0, 100 - s_moh - s_nhif - s_donor)
  p4.metric("Out-of-Pocket %", f"{s_oop}%")
  payer_df = pd.DataFrame([
      {"Funding Source": "MoH / Treasury", "Share_%": s_moh, "10Yr_Outlay": fmt(gross_base * s_moh / 100.0)},
      {"Funding Source": "NHIF / Insurance", "Share_%": s_nhif, "10Yr_Outlay": fmt(gross_base * s_nhif / 100.0)},
      {"Funding Source": "CDC / WHO / Donors", "Share_%": s_donor, "10Yr_Outlay": fmt(gross_base * s_donor / 100.0)},
      {"Funding Source": "Out-of-Pocket", "Share_%": s_oop, "10Yr_Outlay": fmt(gross_base * s_oop / 100.0)},
  ])
  st.table(payer_df)
  buf = io.BytesIO()
  with pd.ExcelWriter(buf, engine="openpyxl") as w:
    scoped_f.to_excel(w, sheet_name="Facilities", index=False)
    sub_b.to_excel(w, sheet_name="Bug_Drug_AWaRe", index=False)
    env_df.to_excel(w, sheet_name="One_Health_Tricycle", index=False)
    fdf.to_excel(w, sheet_name="Frontier_ICER", index=False)
    base_tr_df.to_excel(w, sheet_name="Trajectory_BIA", index=False)
    payer_df.to_excel(w, sheet_name="Multi_Payer_BIA", index=False)
    CHEERS_2022_TABLE.to_excel(w, sheet_name="CHEERS_2022", index=False)
    audit_df.to_excel(w, sheet_name="Audit_Log", index=False)
  st.download_button("📥 Export Complete 8-Sheet HTA Dossier (.xlsx)", buf.getvalue(), "Tanzania_AMR_HTA_Golden.xlsx")

with tab3:
  st.write(f"Observed AMR rate: **{pr*100:.1f}%** | 30-day CFR: **{base['cfr0']:.1f}% → {base['cfr1']:.1f}%** | Rural share: **{rural_share*100:.1f}%**")
  st.write(f"Standard NMB: **{fmt(base['nmb'])}** | Rural-Equity-Weighted NMB: **{fmt(base['eq_nmb'])}**")
  st.dataframe(CHEERS_2022_TABLE, use_container_width=True)
  st.download_button("Download CHEERS 2022 Table (.csv)", CHEERS_2022_TABLE.to_csv(index=False), "CHEERS_2022_checklist.csv")

with tab4:
  raw = st.text_area("Paste WHONET rows (fac,bug,d1,aw1,tst,rn,d2,aw2,tzs,dys,sector,origin,specimen,ast_std,loinc,atc1,atc2,ddd)")
  if st.button("Validate & Import WHONET"):
    c = get_conn(DB_PATH); ok_n = 0
    for ln in raw.strip().splitlines():
      if not ln.strip():
        continue
      parts = ln.split("\t") if "\t" in ln else ln.split(",")
      ok, msg = validate_whonet_row(parts)
      if not ok:
        st.error(msg); continue
      tst, rn = float(parts[4]), float(parts[5])
      flags = []
      if tst < 30: flags.append("LOW_N<30")
      if len(parts) < 16 or not parts[14].strip() or not parts[15].strip(): flags.append("MISSING_LOINC_ATC")
      try:
        ddd_val = float(parts[17]) if len(parts) > 17 and parts[17].strip() else 0.0
      except ValueError:
        ddd_val = 0.0
      c.execute(
          "INSERT OR IGNORE INTO bugs(fac,bug,d1,aw1,tst,rn,d2,aw2,tzs,dys,sector,origin,specimen,ast_std,loinc_code,atc_d1,atc_d2,ddd_per_1k,ref_status,status) "
          "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,'Draft')",
          (parts[0].strip(), parts[1].strip(), parts[2].strip(), parts[3].strip(), tst, rn, parts[6].strip(), parts[7].strip(),
           float(parts[8]), float(parts[9]), parts[10].strip(), parts[11].strip(), parts[12].strip(), parts[13].strip(),
           parts[14].strip() if len(parts) > 14 else "", parts[15].strip() if len(parts) > 15 else "",
           parts[16].strip() if len(parts) > 16 else "", ddd_val,
           ",".join(flags) if flags else "OK"),
      )
      ok_n += 1
    c.commit(); c.close()
    if ok_n:
      log_audit(usr["u"], "WHONET_IMPORT", f"Imported {ok_n} strict rows into {scope}"); st.rerun()

  up_facs = st.file_uploader("Empirical Data Swap: Upload Verified Facilities CSV", type=["csv"], key="fac_csv")
  if up_facs is not None and usr["role"] in {"Admin", "Executive"}:
    df_up = pd.read_csv(up_facs)
    req_cols = {"name", "reg", "tier", "pop", "herd", "susc", "res", "cs", "cr", "acc", "is_rural"}
    if req_cols.issubset(df_up.columns) and st.button("Upsert Facilities as Draft"):
      c = get_conn(DB_PATH)
      for r in df_up.itertuples(index=False):
        c.execute(
            "INSERT OR REPLACE INTO facs(name,reg,tier,pop,herd,susc,res,cs,cr,acc,is_rural,status) VALUES(?,?,?,?,?,?,?,?,?,?,?,'Draft')",
            (r.name, r.reg, r.tier, float(r.pop), float(r.herd), float(r.susc), float(r.res), float(r.cs), float(r.cr), float(r.acc), int(r.is_rural)),
        )
      c.commit(); c.close()
      log_audit(usr["u"], "FAC_IMPORT", f"Upserted {len(df_up)} facilities as Draft"); st.rerun()

  if not sub_b.empty:
    st.dataframe(sub_b[["fac", "bug", "sector", "specimen", "ast_std", "tst", "rn", "ref_status", "status"]], use_container_width=True)
  st.dataframe(env_df, use_container_width=True)

with tab5:
  st.info(f"SQLite path: `{DB_PATH}`. Download the `.db` snapshot and `.xlsx` dossier after password rotations or approvals.")
  if os.path.exists(DB_PATH):
    with open(DB_PATH, "rb") as dbf:
      st.download_button("🗄️ Download SQLite DB Snapshot (.db)", dbf.read(), "tanzania_35_hospitals_snapshot.db")
  st.download_button("⚙️ Export params.json", json.dumps(cfg, indent=2), "params.json")

  st.subheader("Password Management (Self-Service)")
  cur_pw = st.text_input("Current Password", type="password", key="pw_cur")
  new_pw = st.text_input("New Password (min 10 chars)", type="password", key="pw_new")
  new_pw2 = st.text_input("Confirm New Password", type="password", key="pw_new2")
  if st.button("Change My Password"):
    live_users, _ = get_users()
    rec = live_users.get(usr["u"])
    if not rec or not verify_password(cur_pw, rec["hash"]):
      st.error("Current password is incorrect.")
    elif len(new_pw) < 10 or new_pw != new_pw2:
      st.error("New passwords must match and be at least 10 characters.")
    else:
      update_user_password(usr["u"], new_pw, usr["u"], "PASSWORD_CHANGE")
      st.session_state["usr"]["must_change"] = False
      st.success("Password updated.")
      st.rerun()

  if usr["role"] == "Admin" and not auth_users_df.empty:
    st.subheader("Admin Account & Password Reset")
    st.dataframe(auth_users_df, use_container_width=True)
    target_u = st.selectbox("Select Account", auth_users_df["username"].tolist())
    reset_pw = st.text_input("Reset Password (min 10 chars)", type="password", key="pw_admin_reset")
    if st.button("Reset User Password") and len(reset_pw) >= 10:
      update_user_password(target_u, reset_pw, usr["u"], "ADMIN_PASSWORD_RESET")
      st.success(f"Password rotated for {target_u}.")
      st.rerun()

  st.subheader("Model Parameters Registry")
  st.dataframe(params_df, use_container_width=True)
  if usr["role"] in {"Admin", "Executive"}:
    p_key = st.selectbox("Update Parameter", params_df["key"].tolist())
    p_val = st.number_input("New Value", value=float(p_cfg[p_key]["value"]))
    p_cit = st.text_input("Citation / Source Note", value=str(p_cfg[p_key]["citation"]))
    if st.button("Save Parameter Update"):
      c = get_conn(DB_PATH)
      c.execute("UPDATE params_registry SET value=?, citation=?, updated_at=? WHERE key=?", (p_val, p_cit, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), p_key))
      c.commit(); c.close()
      log_audit(usr["u"], "UPDATE_PARAM", f"{p_key}={p_val} ({p_cit})"); st.rerun()

    st.subheader(f"Scoped Sign-Off ({scope})")
    confirm_signoff = st.checkbox("I confirm I have reviewed the scoped records and QA flags before approving.")
    sc1, sc2 = st.columns(2)
    if sc1.button("Approve Scoped Draft Antibiograms", disabled=not confirm_signoff):
      c = get_conn(DB_PATH)
      if scope.startswith("ALL FACILITIES"):
        c.execute("UPDATE bugs SET status='Approved' WHERE status='Draft'")
      else:
        c.execute("UPDATE bugs SET status='Approved' WHERE status='Draft' AND fac=?", (scope,))
      c.commit(); c.close()
      log_audit(usr["u"], "APPROVE_BUGS_SCOPED", f"Approved draft antibiograms in {scope}"); st.rerun()
    if sc2.button("Approve Scoped Draft Facilities", disabled=not confirm_signoff):
      c = get_conn(DB_PATH)
      if scope.startswith("ALL FACILITIES"):
        c.execute("UPDATE facs SET status='Approved' WHERE status='Draft'")
      else:
        c.execute("UPDATE facs SET status='Approved' WHERE status='Draft' AND name=?", (scope,))
      c.commit(); c.close()
      log_audit(usr["u"], "APPROVE_FACS_SCOPED", f"Approved draft facilities in {scope}"); st.rerun()

  st.subheader("Audit Log")
  st.dataframe(audit_df, use_container_width=True)
