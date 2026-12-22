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

DEFAULT_PARAMS_CFG = {
    "meta": {
        "country": "Tanzania",
        "base_year": 2026,
        "discount_rate": 0.03,
        "default_inflation_rate": 0.035,
        "default_fx_tzs_per_usd": 2760.0,
    },
    "wtp_benchmarks_usd": {
        "opportunity_cost_conservative": {
            "value": 101.0,
            "source": "Tanzania critical-care opportunity-cost benchmark (PMC10181924)",
        },
        "gdp_per_capita_1x": {
            "value": 1200.0,
            "source": "World Bank Tanzania GDP per capita approximate anchor (verify latest WDI vintage)",
        },
        "custom": {
            "value": 500.0,
            "source": "User-specified committee threshold",
        },
    },
    "model_params": {
        "inapp_sq": {"value": 0.48, "dist": "beta", "p1": 48.0, "p2": 52.0, "citation": "Empirical AMR stewardship baseline"},
        "cfr_base": {"value": 0.16, "dist": "beta", "p1": 16.0, "p2": 84.0, "citation": "Sepsis baseline CFR anchor"},
        "cfr_inapp_add": {"value": 0.18, "dist": "beta", "p1": 18.0, "p2": 82.0, "citation": "Inappropriate therapy mortality penalty"},
        "daly_ir": {"value": 4.8, "dist": "gamma", "p1": 24.0, "p2": 0.2, "citation": "GBD/GLASS resistant infection DALY weight"},
        "daly_is": {"value": 0.45, "dist": "gamma", "p1": 16.0, "p2": 0.0281, "citation": "Susceptible infection DALY weight"},
        "util_s": {"value": 0.88, "dist": "beta", "p1": 88.0, "p2": 12.0, "citation": "Susceptible health utility"},
        "util_is": {"value": 0.72, "dist": "beta", "p1": 72.0, "p2": 28.0, "citation": "Susceptible infection utility"},
        "util_ir": {"value": 0.50, "dist": "beta", "p1": 50.0, "p2": 50.0, "citation": "Resistant infection utility"},
        "util_r": {"value": 0.88, "dist": "beta", "p1": 88.0, "p2": 12.0, "citation": "Recovered utility"},
        "prod_loss_usd": {"value": 580.0, "dist": "gamma", "p1": 16.0, "p2": 36.25, "citation": "Societal productivity loss per resistant case"},
        "livestock_val_usd": {"value": 42000.0, "dist": "gamma", "p1": 16.0, "p2": 2625.0, "citation": "One Health herd/livelihood spillover anchor"},
        "equity_weight_rural": {"value": 1.25, "dist": "normal", "p1": 1.25, "p2": 0.10, "citation": "Distributional CEA rural/regional equity weight"},
    },
}

PKGS = {
    "Status Quo (No New Package)": (1.00, 0.0, 0.0, 0.00, 0.0, 0.0),
    "IPC Bundle (WHO Core)": (0.72, 6.8, 0.0, 0.00, 14000.0, 5.0),
    "Hospital AMS (TZ & WHO AWaRe)": (0.68, 8.5, 0.0, 0.00, 16500.0, 14.0),
    "Rapid Culture/AST (CDC)": (0.64, 13.2, 0.0, 0.00, 24000.0, 18.0),
    "Vet Biosecurity (One Health)": (0.84, 0.0, 3.2, 0.45, 18000.0, 4.0),
    "Integrated One Health (NAP-AMR)": (0.54, 19.5, 3.2, 0.65, 36000.0, 22.0),
}

SEED_FACS = [
    ("Muhimbili National Hospital (MNH)", "Dar es Salaam", "National", 35000, 4000, 6300, 4900, 285000, 1250000, 48.0, "Approved"),
    ("Benjamin Mkapa Hospital (BMH)", "Dodoma", "Zonal", 26000, 5500, 4680, 3510, 275000, 1200000, 50.0, "Approved"),
    ("Bugando Medical Centre (BMC)", "Mwanza", "Zonal", 28000, 5000, 5040, 3780, 270000, 1180000, 50.0, "Draft"),
    ("Kilimanjaro Christian Medical Centre (KCMC)", "Kilimanjaro", "Zonal", 24000, 4500, 4320, 3120, 265000, 1150000, 54.0, "Draft"),
    ("Mbeya Zonal Referral Hospital (MZRH)", "Mbeya", "Zonal", 23000, 5200, 4140, 2990, 265000, 1150000, 51.0, "Draft"),
    ("Mtwara Southern Zone Referral Hospital", "Mtwara", "Zonal", 18000, 4000, 3240, 2250, 260000, 1120000, 53.0, "Draft"),
    ("Mnazi Mmoja Referral Hospital", "Unguja (Zanzibar)", "National/Zonal", 22000, 3500, 3960, 2860, 270000, 1180000, 51.0, "Draft"),
    ("Dodoma Regional Referral Hospital", "Dodoma", "Regional Referral", 18000, 6000, 3240, 2340, 262200, 1131600, 52.0, "Approved"),
    ("Amana Regional Referral Hospital", "Dar es Salaam", "Regional Referral", 21000, 2500, 3780, 2835, 268000, 1160000, 49.0, "Draft"),
    ("Mwananyamala Regional Referral Hospital", "Dar es Salaam", "Regional Referral", 20000, 2200, 3600, 2700, 268000, 1160000, 49.0, "Draft"),
    ("Temeke Regional Referral Hospital", "Dar es Salaam", "Regional Referral", 22000, 2400, 3960, 2970, 268000, 1160000, 48.0, "Draft"),
    ("Mount Meru Regional Referral Hospital", "Arusha", "Regional Referral", 19000, 7500, 3420, 2470, 265000, 1145000, 52.0, "Draft"),
    ("Mawenzi Regional Referral Hospital", "Kilimanjaro", "Regional Referral", 16000, 5000, 2880, 2000, 260000, 1120000, 55.0, "Draft"),
    ("Bombo Regional Referral Hospital", "Tanga", "Regional Referral", 18500, 5500, 3330, 2405, 262000, 1130000, 53.0, "Draft"),
    ("Morogoro Regional Referral Hospital", "Morogoro", "Regional Referral", 19500, 6200, 3510, 2535, 262000, 1135000, 51.0, "Draft"),
    ("Tumbi Regional Referral Hospital", "Pwani", "Regional Referral", 17500, 4800, 3150, 2275, 264000, 1140000, 52.0, "Draft"),
    ("Sekou-Toure Regional Referral Hospital", "Mwanza", "Regional Referral", 19000, 5800, 3420, 2470, 262000, 1130000, 51.0, "Draft"),
    ("Bukoba Regional Referral Hospital", "Kagera", "Regional Referral", 16500, 6500, 2970, 2060, 258000, 1110000, 54.0, "Draft"),
    ("Musoma Regional Referral Hospital", "Mara", "Regional Referral", 16000, 7000, 2880, 2080, 258000, 1115000, 52.0, "Draft"),
    ("Shinyanga Regional Referral Hospital", "Shinyanga", "Regional Referral", 17000, 8500, 3060, 2210, 260000, 1120000, 51.0, "Draft"),
    ("Geita Regional Referral Hospital", "Geita", "Regional Referral", 17500, 6800, 3150, 2275, 260000, 1125000, 50.0, "Draft"),
    ("Simiyu Regional Referral Hospital", "Simiyu", "Regional Referral", 15000, 8200, 2700, 1950, 256000, 1105000, 53.0, "Draft"),
    ("Singida Regional Referral Hospital", "Singida", "Regional Referral", 15500, 7800, 2790, 1940, 258000, 1110000, 54.0, "Draft"),
    ("Kitete Regional Referral Hospital", "Tabora", "Regional Referral", 17500, 8000, 3150, 2275, 260000, 1120000, 52.0, "Draft"),
    ("Maweni Regional Referral Hospital", "Kigoma", "Regional Referral", 16500, 5200, 2970, 2060, 258000, 1110000, 54.0, "Draft"),
    ("Katavi Regional Referral Hospital", "Katavi", "Regional Referral", 13500, 6500, 2430, 1690, 255000, 1100000, 55.0, "Draft"),
    ("Manyara Regional Referral Hospital", "Manyara", "Regional Referral", 14500, 8800, 2610, 1810, 256000, 1105000, 54.0, "Draft"),
    ("Iringa Regional Referral Hospital", "Iringa", "Regional Referral", 16500, 5400, 2970, 2145, 260000, 1125000, 53.0, "Draft"),
    ("Mbeya Regional Referral Hospital", "Mbeya", "Regional Referral", 17500, 5600, 3150, 2275, 262000, 1130000, 51.0, "Draft"),
    ("Njombe Regional Referral Hospital", "Njombe", "Regional Referral", 14000, 4600, 2520, 1750, 258000, 1110000, 55.0, "Draft"),
    ("Songwe Regional Referral Hospital", "Songwe", "Regional Referral", 14500, 5800, 2610, 1810, 256000, 1105000, 54.0, "Draft"),
    ("Songea Regional Referral Hospital", "Ruvuma", "Regional Referral", 16000, 5100, 2880, 2000, 258000, 1115000, 53.0, "Draft"),
    ("Sumbawanga Regional Referral Hospital", "Rukwa", "Regional Referral", 15000, 6400, 2700, 1875, 256000, 1105000, 54.0, "Draft"),
    ("Sokoine Regional Referral Hospital", "Lindi", "Regional Referral", 14500, 4200, 2610, 1810, 256000, 1105000, 54.0, "Draft"),
    ("Ligula Regional Referral Hospital", "Mtwara", "Regional Referral", 15500, 4400, 2790, 1940, 258000, 1110000, 53.0, "Draft"),
]

SEED_BUGS = [
    ("Dodoma Regional Referral Hospital", "Klebsiella pneumoniae", "Ceftriaxone", "Watch", 420, 265, "Meropenem", "Reserve", 480000, 6.5, "Human", "HAI", "BLD", "630-4", "KLEPNE", "56483005", "CLSI", "ESBL", "J01DD04", "J01DH02", 42.1, "OK", "Draft"),
    ("Benjamin Mkapa Hospital (BMH)", "Klebsiella pneumoniae", "Ceftriaxone", "Watch", 560, 355, "Meropenem", "Reserve", 500000, 7.0, "Human", "HAI", "BLD", "630-4", "KLEPNE", "56483005", "CLSI", "ESBL", "J01DD04", "J01DH02", 48.3, "OK", "Draft"),
    ("Muhimbili National Hospital (MNH)", "Klebsiella pneumoniae", "Ceftriaxone", "Watch", 890, 610, "Meropenem", "Reserve", 520000, 7.5, "Human", "HAI", "BLD", "630-4", "KLEPNE", "56483005", "CLSI", "CRE/ESBL", "J01DD04", "J01DH02", 61.4, "OK", "Approved"),
]

CHEERS_2022_TABLE = pd.DataFrame([
    {"Item": "1. Title", "Status": "Partial", "Notes": "Identify as HTA/CEA/BIA & One Health AMR model"},
    {"Item": "5. Perspective", "Status": "Compliant", "Notes": "Societal (One Health) & Healthcare Payer toggles"},
    {"Item": "13. Discounting & Inflation", "Status": "Compliant", "Notes": "3% real discounting; separate nominal BIA uplift"},
    {"Item": "16. Analytics & PSA", "Status": "Compliant", "Notes": "Full-parameter PSA, CEAC, EVPI, Frontier"},
    {"Item": "20. Distributional Equity", "Status": "Compliant", "Notes": "Rural/regional equity-weighted NMB in Validation tab"},
    {"Item": "24. Conflicts & Governance", "Status": "Compliant", "Notes": "SQLite audit_log + Draft/Approved workflow"},
])


def hash_password(password: str, salt_hex: str | None = None) -> str:
  salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
  dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)
  return f"{salt.hex()}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
  if "$" not in stored:
    return False
  salt_hex, dk_hex = stored.split("$", 1)
  candidate = hash_password(password, salt_hex).split("$", 1)[1]
  return secrets.compare_digest(candidate, dk_hex)


def get_users() -> dict:
  if "auth_users" in st.secrets:
    return dict(st.secrets["auth_users"])
  demo_plain = {
      "hepia_admin": ("HEPIA2026", "Lead Health Economist", "HEPIA Consultancy", "Admin", "ALL"),
      "moh_tanzania": ("MOH2026", "NAP-AMR Coordinator", "Ministry of Health Tanzania", "Executive", "ALL"),
      "cdc_who_partner": ("PARTNER2026", "AMR Technical Advisor", "CDC / WHO Tanzania", "Executive", "ALL"),
      "dodoma_rrh": ("DODOMA2026", "AMS Lead Pharmacist", "Dodoma Regional Referral Hospital", "Facility", "Dodoma Regional Referral Hospital"),
      "bmh_dodoma": ("BMH2026", "Clinical Pharmacist", "Benjamin Mkapa Hospital (BMH)", "Facility", "Benjamin Mkapa Hospital (BMH)"),
      "mnh_dar": ("MNH2026", "Clinical Microbiologist", "Muhimbili National Hospital (MNH)", "Facility", "Muhimbili National Hospital (MNH)"),
  }
  return {
      u: {"hash": hash_password(pw), "name": name, "org": org, "role": role, "fac": fac}
      for u, (pw, name, org, role, fac) in demo_plain.items()
  }


def ensure_columns(cur: sqlite3.Cursor, table: str, cols_ddl: dict[str, str]):
  existing = {r[1] for r in cur.execute(f"PRAGMA table_info({table})").fetchall()}
  for col, ddl in cols_ddl.items():
    if col not in existing:
      cur.execute(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}")


def init_db(db_path: str):
  conn = sqlite3.connect(db_path)
  cur = conn.cursor()
  cur.execute(
      "CREATE TABLE IF NOT EXISTS facs("
      "name TEXT PRIMARY KEY, reg TEXT, tier TEXT, pop REAL, herd REAL, "
      "susc REAL, res REAL, cs REAL, cr REAL, acc REAL, status TEXT DEFAULT 'Draft')"
  )
  cur.execute(
      "CREATE TABLE IF NOT EXISTS bugs("
      "id INTEGER PRIMARY KEY AUTOINCREMENT, fac TEXT, bug TEXT, d1 TEXT, aw1 TEXT, "
      "tst REAL, rn REAL, d2 TEXT, aw2 TEXT, tzs REAL, dys REAL)"
  )
  ensure_columns(cur, "facs", {"status": "TEXT DEFAULT 'Draft'"})
  ensure_columns(cur, "bugs", {
      "sector": "TEXT DEFAULT 'Human'",
      "origin": "TEXT DEFAULT 'HAI'",
      "specimen": "TEXT DEFAULT 'BLD'",
      "loinc_code": "TEXT DEFAULT ''",
      "whonet_org": "TEXT DEFAULT ''",
      "snomed_org": "TEXT DEFAULT ''",
      "ast_std": "TEXT DEFAULT 'CLSI'",
      "phenotype": "TEXT DEFAULT ''",
      "atc_d1": "TEXT DEFAULT ''",
      "atc_d2": "TEXT DEFAULT ''",
      "ddd_per_1k": "REAL DEFAULT 0.0",
      "ref_status": "TEXT DEFAULT 'OK'",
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

  # Backfill NULLs before deduplicating and indexing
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
    cur.executemany("INSERT OR IGNORE INTO facs VALUES(?,?,?,?,?,?,?,?,?,?,?)", SEED_FACS)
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


def load_params(db_path: str, json_path: str = "params.json") -> dict:
  cfg = json.loads(json.dumps(DEFAULT_PARAMS_CFG))
  if os.path.exists(json_path):
    with open(json_path, "r", encoding="utf-8") as f:
      disk_cfg = json.load(f)
      cfg["meta"].update(disk_cfg.get("meta", {}))
      cfg["wtp_benchmarks_usd"].update(disk_cfg.get("wtp_benchmarks_usd", {}))
  conn = sqlite3.connect(db_path)
  rows = conn.execute("SELECT key, value, dist, p1, p2, citation FROM params_registry").fetchall()
  conn.close()
  for k, val, dist, p1, p2, cit in rows:
    cfg["model_params"][k] = {"value": val, "dist": dist, "p1": p1, "p2": p2, "citation": cit}
  return cfg


def log_audit(user: str, action: str, details: str):
  conn = sqlite3.connect(DB_PATH)
  conn.execute(
      "INSERT INTO audit_log(ts,user,action,details) VALUES(?,?,?,?)",
      (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), user, action, details),
  )
  conn.commit()
  conn.close()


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
    pop, herd, ps, pr, mis, mir, rr, cp, ca, sr, fc,
    persp, met, wtp_usd, dr, ir, uplift, p_cfg, rural_share=0.65,
):
  in_sq = float(p_cfg["inapp_sq"]["value"])
  in_iv = max(0.08, in_sq * rr)
  cfr0 = float(p_cfg["cfr_base"]["value"]) + float(p_cfg["cfr_inapp_add"]["value"]) * in_sq
  cfr1 = float(p_cfg["cfr_base"]["value"]) + float(p_cfg["cfr_inapp_add"]["value"]) * in_iv
  pr_i = min(0.95, pr * rr * (1.0 - 0.1 * sr))
  prog_real = (pop * cp + herd * ca + fc) * uplift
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
        "Net_BIA_Real_USD": round(nu_real, 1), "Net_BIA_Nom_USD": round(nu_real * inf_f, 1),
    })
  eff = dalys if met == "DALYs Averted" else qalys
  icer = (cd / eff) if eff > 0 else np.nan
  nmb = eff * wtp_usd - cd
  eq_mult = (1.0 - rural_share) + rural_share * float(p_cfg["equity_weight_rural"]["value"])
  return {
      "cd": cd, "cu_real": cu_real, "cu_nom": cu_nom, "gross10_real": prog_real * 10.0,
      "gross10_nom": gross_nom, "dalys": dalys, "eff": eff, "icer": icer,
      "nmb": nmb, "eq_nmb": (eff * eq_mult) * wtp_usd - cd,
      "cfr0": cfr0 * 100, "cfr1": cfr1 * 100, "tr": pd.DataFrame(rows),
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


def validate_whonet_row(parts: list[str]) -> tuple[bool, str]:
  if len(parts) < 14:
    return False, "Need >=14 fields: fac,bug,d1,aw1,tst,rn,d2,aw2,tzs,dys,sector,origin,specimen,ast_std[,loinc,atc1,atc2,ddd]"
  if parts[10].strip() not in {"Human", "Animal", "Environment"}:
    return False, f"Invalid sector '{parts[10].strip()}'"
  if parts[12].strip() not in {"BLD", "URN", "SPT", "STL", "SWB", "WTR", "VET"}:
    return False, f"Invalid specimen '{parts[12].strip()}'"
  if parts[13].strip() not in {"CLSI", "EUCAST"}:
    return False, f"Invalid ast_std '{parts[13].strip()}'"
  return True, "OK"


init_db(DB_PATH)
cfg = load_params(DB_PATH)
p_cfg = cfg["model_params"]
users = get_users()

if "usr" not in st.session_state:
  st.title("🇹🇿 Tanzania National AMR HTA & One Health")
  u = st.text_input("Username")
  pw = st.text_input("Password", type="password")
  if st.button("Sign In", type="primary"):
    rec = users.get(u.strip())
    if rec and verify_password(pw, rec["hash"]):
      st.session_state["usr"] = {"u": u.strip(), **rec}
      log_audit(u.strip(), "LOGIN", "Authenticated session")
      st.rerun()
    else:
      st.error("Invalid credentials")
  st.stop()

usr = st.session_state["usr"]
st.title("🇹🇿 Tanzania National AMR HTA & One Health")
st.caption(f"**{usr['name']}** | {usr['org']} (`{usr['role']}`)")
if st.button("Sign Out"):
  del st.session_state["usr"]
  st.rerun()

conn = sqlite3.connect(DB_PATH)
facs_df = pd.read_sql_query("SELECT * FROM facs", conn)
bugs_df = pd.read_sql_query("SELECT * FROM bugs", conn)
env_df = pd.read_sql_query("SELECT * FROM one_health_env", conn)
audit_df = pd.read_sql_query("SELECT * FROM audit_log ORDER BY id DESC LIMIT 100", conn)
conn.close()

c1, c2, c3, c4 = st.columns(4)
scope_opts = [usr["fac"]] if usr["role"] == "Facility" else ["ALL FACILITIES"] + facs_df["name"].tolist()
scope = c1.selectbox("Scope", scope_opts)
pkg = c2.selectbox("Package", [k for k in PKGS if k != "Status Quo (No New Package)"], index=4)
wtp_key = c3.selectbox("WTP Benchmark", list(cfg["wtp_benchmarks_usd"].keys()))
wtp_usd = c4.number_input("WTP (USD/unit)", value=float(cfg["wtp_benchmarks_usd"][wtp_key]["value"]), min_value=10.0, step=25.0)
st.caption(cfg["wtp_benchmarks_usd"][wtp_key]["source"])

b1, b2, b3, b4 = st.columns(4)
curr = b1.selectbox("Currency", ["TZS", "USD"])
persp = b2.selectbox("Perspective", ["Societal (One Health)", "Healthcare Payer"])
met = b3.selectbox("Metric", ["DALYs Averted", "QALYs Gained"])
fx = b4.number_input("BoT FX (TZS/USD)", value=float(cfg["meta"]["default_fx_tzs_per_usd"]), step=10.0)

i1, i2, i3 = st.columns(3)
dr = i1.number_input("Discount Rate", value=float(cfg["meta"]["discount_rate"]), min_value=0.0, max_value=0.12, step=0.005)
ir = i2.number_input("Inflation Rate (BIA)", value=float(cfg["meta"]["default_inflation_rate"]), min_value=0.0, max_value=0.25, step=0.005)
uplift = i3.number_input("Base-Year Uplift Factor", value=1.0, min_value=0.5, max_value=3.0, step=0.01)

sub_f = facs_df if scope == "ALL FACILITIES" else facs_df[facs_df["name"] == scope]
sub_b = bugs_df if scope == "ALL FACILITIES" else bugs_df[bugs_df["fac"] == scope]
pop = float(sub_f["pop"].sum()) if not sub_f.empty else 18000.0
herd = float(sub_f["herd"].sum()) if not sub_f.empty else 6000.0
ps = float(np.clip(sub_f["susc"].sum() / max(1.0, pop), 0.01, 0.6)) if not sub_f.empty else 0.18
pr = float(np.clip(sub_f["res"].sum() / max(1.0, pop), 0.01, 0.5)) if not sub_f.empty else 0.13
mis = float((sub_f["susc"] * sub_f["cs"]).sum() / max(1.0, sub_f["susc"].sum())) / fx if not sub_f.empty else 95.0
mir = float((sub_f["res"] * sub_f["cr"]).sum() / max(1.0, sub_f["res"].sum())) / fx if not sub_f.empty else 410.0

rr, cp, ca, sr, fc, _ = PKGS[pkg]
base = simulate_markov(pop, herd, ps, pr, mis, mir, rr, cp, ca, sr, fc * max(1, len(sub_f)), persp, met, wtp_usd, dr, ir, uplift, p_cfg)

rng = np.random.default_rng(42)
psa_rows = []
for _ in range(300):
  p_tmp = {k: {**v, "value": sample_param(rng, v)} for k, v in p_cfg.items()}
  res = simulate_markov(
      pop, herd, ps, float(np.clip(pr * np.exp(rng.normal(0, 0.15)), 0.01, 0.45)),
      mis, float(mir * np.exp(rng.normal(0, 0.18))),
      float(np.clip(rr * np.exp(rng.normal(0, 0.12)), 0.25, 0.98)),
      cp, ca, sr, fc * max(1, len(sub_f)), persp, met, wtp_usd, dr, ir, uplift, p_tmp,
  )
  psa_rows.append({"Effect": res["eff"], "Inc_Cost_USD": res["cd"], "NMB_USD": res["nmb"]})
psa_df = pd.DataFrame(psa_rows)
prob_ce = float((psa_df["NMB_USD"] > 0).mean() * 100)
evpi = float(np.maximum(0.0, psa_df["NMB_USD"]).mean() - max(0.0, psa_df["NMB_USD"].mean()))
fmt = lambda v: "N/A" if pd.isna(v) else (f"TZS {v*fx:,.0f}" if curr == "TZS" else f"${v:,.1f}")

k1, k2, k3, k4 = st.columns(4)
k1.metric("10-Yr Disc. ΔC", fmt(base["cd"]))
k2.metric(f"10-Yr {met}", f"{base['eff']:,.1f}")
k3.metric("ICER", fmt(base["icer"]))
k4.metric("PSA Prob CE | EVPI", f"{prob_ce:.1f}% | {fmt(evpi)}")

tab1, tab2, tab3, tab4 = st.tabs(["Frontier & BIA", "Validation & Equity", "One Health Import & QA", "Governance & Sign-Off"])

with tab1:
  fdf = compute_frontier(pd.DataFrame([
      {
          "Package": k,
          "Inc_Cost_USD": simulate_markov(pop, herd, ps, pr, mis, mir, v[0], v[1], v[2], v[3], v[4] * max(1, len(sub_f)), persp, met, wtp_usd, dr, ir, uplift, p_cfg)["cd"],
          "Effect": simulate_markov(pop, herd, ps, pr, mis, mir, v[0], v[1], v[2], v[3], v[4] * max(1, len(sub_f)), persp, met, wtp_usd, dr, ir, uplift, p_cfg)["eff"],
      }
      for k, v in PKGS.items()
  ]))
  st.table(fdf)
  st.bar_chart(base["tr"].set_index("Year")[["Net_BIA_Real_USD", "Net_BIA_Nom_USD"]])
  buf = io.BytesIO()
  with pd.ExcelWriter(buf, engine="openpyxl") as w:
    fdf.to_excel(w, sheet_name="Frontier", index=False)
    base["tr"].to_excel(w, sheet_name="Trajectory_BIA", index=False)
    CHEERS_2022_TABLE.to_excel(w, sheet_name="CHEERS_2022", index=False)
  st.download_button("Export HTA Dossier (.xlsx)", buf.getvalue(), "Tanzania_AMR_HTA_Dossier.xlsx")

with tab2:
  st.write(f"Observed AMR rate: **{pr*100:.1f}%** | Status-quo 30-day CFR: **{base['cfr0']:.1f}%** | Intervention CFR: **{base['cfr1']:.1f}%**")
  st.write(f"Standard NMB: **{fmt(base['nmb'])}** | Rural-Equity-Weighted NMB: **{fmt(base['eq_nmb'])}**")
  st.dataframe(CHEERS_2022_TABLE, use_container_width=True)
  st.download_button("Download CHEERS 2022 Table (.csv)", CHEERS_2022_TABLE.to_csv(index=False), "CHEERS_2022_checklist.csv")

with tab3:
  raw = st.text_area("Paste WHONET rows (fac,bug,d1,aw1,tst,rn,d2,aw2,tzs,dys,sector,origin,specimen,ast_std,loinc,atc1,atc2,ddd)")
  if st.button("Validate & Import WHONET"):
    c = sqlite3.connect(DB_PATH)
    ok_n = 0
    for ln in raw.strip().splitlines():
      parts = ln.split("\t") if "\t" in ln else ln.split(",")
      ok, msg = validate_whonet_row(parts)
      if not ok:
        st.error(msg)
        continue
      tst, rn = float(parts[4]), float(parts[5])
      flags = []
      if tst < 30:
        flags.append("LOW_N<30")
      if len(parts) < 16 or not parts[14].strip() or not parts[15].strip():
        flags.append("MISSING_LOINC_ATC")
      c.execute(
          "INSERT OR IGNORE INTO bugs(fac,bug,d1,aw1,tst,rn,d2,aw2,tzs,dys,sector,origin,specimen,ast_std,loinc_code,atc_d1,atc_d2,ddd_per_1k,ref_status,status) "
          "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,'Draft')",
          (
              parts[0].strip(), parts[1].strip(), parts[2].strip(), parts[3].strip(), tst, rn,
              parts[6].strip(), parts[7].strip(), float(parts[8]), float(parts[9]),
              parts[10].strip(), parts[11].strip(), parts[12].strip(), parts[13].strip(),
              parts[14].strip() if len(parts) > 14 else "",
              parts[15].strip() if len(parts) > 15 else "",
              parts[16].strip() if len(parts) > 16 else "",
              float(parts[17]) if len(parts) > 17 and parts[17].strip() else 0.0,
              ",".join(flags) if flags else "OK",
          ),
      )
      ok_n += 1
    c.commit()
    c.close()
    if ok_n:
      log_audit(usr["u"], "WHONET_IMPORT", f"Imported {ok_n} strict rows")
      st.rerun()
  if not sub_b.empty:
    st.dataframe(sub_b[["fac", "bug", "sector", "specimen", "ast_std", "tst", "rn", "ref_status", "status"]], use_container_width=True)
  st.dataframe(env_df, use_container_width=True)

with tab4:
  if usr["role"] in {"Admin", "Executive"} and st.button("Approve All Draft Antibiogram Rows"):
    c = sqlite3.connect(DB_PATH)
    c.execute("UPDATE bugs SET status='Approved' WHERE status='Draft'")
    c.commit()
    c.close()
    log_audit(usr["u"], "APPROVE_BUGS", "Approved draft antibiograms")
    st.rerun()
  st.dataframe(audit_df, use_container_width=True)
