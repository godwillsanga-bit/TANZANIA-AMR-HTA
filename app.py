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

DB_PATH = os.environ.get("AMR_DB_PATH", "tanzania_35_hospitals_v2.db")
DEFAULT_NAP_AMR_ENVELOPE_TZS = 61_541_380_950.0  # Tanzania NAP-AMR 2023–2028 costed envelope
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
        "Application": "Access/Watch/Reserve stewardship framing, >=60% WHO Access target tracking, bundle CapEx/OpEx separation.",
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

SEED_DRUG_COSTS = [
    ("Ceftriaxone", "Watch", 32000.0, 7.0, "1g IV BD x 7d (MSD/BoT ref)"),
    ("Meropenem", "Reserve", 480000.0, 10.0, "1g IV TDS x 10d (Reserve)"),
    ("Oxacillin", "Access", 22000.0, 7.0, "500mg-1g IV QDS x 7d"),
    ("Amoxicillin-Clavulanate", "Access", 45000.0, 7.0, "1.2g IV TDS x 7d"),
    ("Ciprofloxacin", "Watch", 18000.0, 7.0, "500mg PO BD x 7d"),
    ("Vancomycin", "Watch", 320000.0, 10.0, "1g IV BD x 10d"),
]

CHEERS_2022_TABLE = pd.DataFrame([
    {"Item": "1–2. Title & Abstract", "Status": "Compliant", "Notes": "Tanzania AMR HTA: Decision Tree + 10-yr Markov + One Health"},
    {"Item": "5. Perspective", "Status": "Compliant", "Notes": "Societal (One Health) & Healthcare Payer"},
    {"Item": "13. Discounting & Inflation", "Status": "Compliant", "Notes": "3% real discounting; separate nominal BIA uplift"},
    {"Item": "15. Model Structure", "Status": "Compliant", "Notes": "Explicit acute S/I/R Decision Tree linked to 10-yr Markov cohort"},
    {"Item": "16. Analytics & Uncertainty", "Status": "Compliant", "Notes": "Cached PSA, CEAC, CEAF, EVPI, Tornado, Frontier"},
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
    cur.execute(
        "CREATE TABLE IF NOT EXISTS facs("
        "name TEXT PRIMARY KEY, reg TEXT, tier TEXT, pop REAL, herd REAL, "
        "susc REAL, res REAL, cs REAL, cr REAL, acc REAL, is_rural INTEGER DEFAULT 1, status TEXT DEFAULT 'Draft')"
    )
    cur.execute(
        "CREATE TABLE IF NOT EXISTS sir_data("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, fac TEXT, bug TEXT, drug TEXT, aware TEXT, "
        "s_cnt REAL, i_cnt REAL, r_cnt REAL, cost_tzs REAL, los_days REAL, sector TEXT, status TEXT DEFAULT 'Draft')"
    )
    cur.execute(
        "CREATE TABLE IF NOT EXISTS drug_costs("
        "drug TEXT PRIMARY KEY, aware TEXT, course_cost_tzs REAL, duration_days REAL, source_note TEXT, updated_at TEXT)"
    )
    cur.execute(
        "CREATE TABLE IF NOT EXISTS ministry_config("
        "key TEXT PRIMARY KEY, val_text TEXT, updated_at TEXT)"
    )
    cur.execute(
        "CREATE TABLE IF NOT EXISTS donor_config("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, donor_name TEXT, commitment_tzs REAL, focus_area TEXT, active INTEGER DEFAULT 1, updated_at TEXT)"
    )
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
        "org TEXT NOT NULL, role TEXT NOT NULL, fac TEXT NOT NULL, updated_at TEXT NOT NULL)"
    )

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if cur.execute("SELECT COUNT(*) FROM facs").fetchone()[0] == 0:
        cur.executemany("INSERT OR IGNORE INTO facs VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", SEED_FACS)
    if cur.execute("SELECT COUNT(*) FROM sir_data").fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO sir_data(fac,bug,drug,aware,s_cnt,i_cnt,r_cnt,cost_tzs,los_days,sector,status) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            SEED_SIR,
        )
    if cur.execute("SELECT COUNT(*) FROM drug_costs").fetchone()[0] == 0:
        cur.executemany(
            "INSERT OR IGNORE INTO drug_costs(drug,aware,course_cost_tzs,duration_days,source_note,updated_at) "
            "VALUES(?,?,?,?,?,?)",
            [(d, a, c, dy, s, now) for d, a, c, dy, s in SEED_DRUG_COSTS],
        )
    if cur.execute("SELECT COUNT(*) FROM ministry_config").fetchone()[0] == 0:
        cur.executemany(
            "INSERT OR IGNORE INTO ministry_config(key,val_text,updated_at) VALUES(?,?,?)",
            [
                ("nap_amr_envelope_tzs", str(DEFAULT_NAP_AMR_ENVELOPE_TZS), now),
                ("fx_tzs_per_usd", str(DEFAULT_PARAMS_CFG["meta"]["default_fx_tzs_per_usd"]), now),
                ("moh_share_pct", "60", now),
                ("nhif_share_pct", "25", now),
                ("oop_share_pct", "15", now),
                ("policy_note", "Tanzania NAP-AMR 2023–2028 domestic priority budget.", now),
            ],
        )
    if cur.execute("SELECT COUNT(*) FROM params_registry").fetchone()[0] == 0:
        rows = [
            (k, float(m["value"]), m["dist"], float(m["p1"]), float(m["p2"]), m["citation"], now)
            for k, m in DEFAULT_PARAMS_CFG["model_params"].items()
        ]
        cur.executemany("INSERT OR IGNORE INTO params_registry VALUES(?,?,?,?,?,?,?)", rows)
    if cur.execute("SELECT COUNT(*) FROM auth_users").fetchone()[0] == 0:
        seed_starter_auth_users(cur, overwrite=False)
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


def get_users() -> tuple[dict, str]:
    users = {}
    source = "sqlite_starter_hashed"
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
    conn.execute(
        "UPDATE auth_users SET hash=?, updated_at=? WHERE username=?",
        (hash_password(new_password), datetime.now().strftime("%Y-%m-%d %H:%M:%S"), username),
    )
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


def compute_decision_tree(sir_df: pd.DataFrame, drug_costs_df: pd.DataFrame, p_cfg: dict, fx: float, uplift: float):
    if sir_df.empty:
        return {
            "p_s": 0.40, "p_i": 0.15, "p_r": 0.45,
            "cfr_s": float(p_cfg["cfr_base"]["value"]),
            "cfr_i": float(p_cfg["cfr_base"]["value"]) + float(p_cfg["cfr_intermediate_add"]["value"]),
            "cfr_r": float(p_cfg["cfr_base"]["value"]) + float(p_cfg["cfr_inapp_add"]["value"]),
            "cost_s_usd": 45.0, "cost_i_usd": 95.0, "cost_r_usd": 220.0,
            "expected_cfr": 0.25, "expected_cost_usd": 120.0, "total_isolates": 0,
        }
    cost_map = dict(zip(drug_costs_df["drug"].str.lower(), drug_costs_df["course_cost_tzs"]))
    df = sir_df.copy()
    df["live_cost_tzs"] = df.apply(
        lambda r: float(cost_map.get(str(r["drug"]).strip().lower(), r["cost_tzs"])) * uplift,
        axis=1,
    )
    tot_s = float(df["s_cnt"].sum())
    tot_i = float(df["i_cnt"].sum())
    tot_r = float(df["r_cnt"].sum())
    tot = max(1.0, tot_s + tot_i + tot_r)

    p_s, p_i, p_r = tot_s / tot, tot_i / tot, tot_r / tot
    avg_drug_tzs = float((df["live_cost_tzs"] * (df["s_cnt"] + df["i_cnt"] + df["r_cnt"])).sum() / tot)
    cost_s_usd = avg_drug_tzs / fx
    cost_i_usd = (avg_drug_tzs * 1.8) / fx
    cost_r_usd = (avg_drug_tzs * 3.5) / fx

    cfr_s = float(p_cfg["cfr_base"]["value"])
    cfr_i = min(0.95, cfr_s + float(p_cfg["cfr_intermediate_add"]["value"]))
    cfr_r = min(0.95, cfr_s + float(p_cfg["cfr_inapp_add"]["value"]))

    expected_cfr = p_s * cfr_s + p_i * cfr_i + p_r * cfr_r
    expected_cost_usd = p_s * cost_s_usd + p_i * cost_i_usd + p_r * cost_r_usd
    return {
        "p_s": p_s, "p_i": p_i, "p_r": p_r,
        "cfr_s": cfr_s, "cfr_i": cfr_i, "cfr_r": cfr_r,
        "cost_s_usd": cost_s_usd, "cost_i_usd": cost_i_usd, "cost_r_usd": cost_r_usd,
        "expected_cfr": expected_cfr, "expected_cost_usd": expected_cost_usd,
        "total_isolates": int(tot_s + tot_i + tot_r),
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


def simulate_markov(
    pop, herd, ps, pr, mis, mir, rr, cp, ca, sr, fc, capex_share,
    persp, met, wtp_usd, dr, ir, uplift, p_cfg, rural_share=0.65, env_coupling=0.0,
    dt_cfr_sq=None,
):
    in_sq = float(p_cfg["inapp_sq"]["value"])
    cfr0 = dt_cfr_sq if dt_cfr_sq is not None else float(p_cfg["cfr_base"]["value"]) + float(p_cfg["cfr_inapp_add"]["value"]) * in_sq
    cfr1 = max(float(p_cfg["cfr_base"]["value"]) * 0.85, cfr0 * (0.65 + 0.35 * rr))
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
    uplift: float, rural_share: float, env_coupling: float, n_psa: int, p_cfg_json: str, dt_cfr: float,
):
    p_cfg = json.loads(p_cfg_json)
    pkg_names = list(PKGS.keys())
    frontier_rows = []
    for k in pkg_names:
        rv, cpv, cav, srv, fcv, _, caps_v = PKGS[k]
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
            rv, cpv, cav, srv, fcv, _, caps_v = PKGS[k]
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
    st.title("🇹🇿 Tanzania National AMR HTA & One Health")
    st.caption(DATA_VINTAGE_NOTE)
    with st.expander("Starter Accounts (Salted PBKDF2-HMAC — Rotate in Tab 5)"):
        st.dataframe(
            pd.DataFrame(
                [(u, pw, org, role, fac) for u, pw, _, org, role, fac in STARTER_ACCOUNTS],
                columns=["Username", "Starter Password", "Organization", "Role", "Scope"],
            ),
            use_container_width=True,
        )
    u = st.text_input("Username", placeholder="hepia_admin")
    pw = st.text_input("Password", type="password")
    if st.button("Sign In", type="primary"):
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
top_l, top_r = st.columns([5, 1])
top_l.title("🇹🇿 Tanzania National AMR HTA & One Health")
top_l.caption(f"**{usr['name']}** | {usr['org']} (`{usr['role']}`) | LIVE DB: `{DB_PATH}` | {DATA_VINTAGE_NOTE}")
if top_r.button("Sign Out"):
    del st.session_state["usr"]
    st.rerun()

conn = get_conn(DB_PATH)
facs_df = pd.read_sql_query("SELECT * FROM facs", conn)
sir_df = pd.read_sql_query("SELECT * FROM sir_data", conn)
drug_costs_df = pd.read_sql_query("SELECT * FROM drug_costs", conn)
min_cfg_df = pd.read_sql_query("SELECT * FROM ministry_config", conn)
donor_df = pd.read_sql_query("SELECT * FROM donor_config", conn)
params_df = pd.read_sql_query("SELECT * FROM params_registry", conn)
audit_df = pd.read_sql_query("SELECT * FROM audit_log ORDER BY id DESC LIMIT 150", conn)
auth_users_df = pd.read_sql_query("SELECT username, name, org, role, fac, updated_at FROM auth_users", conn)
conn.close()

min_map = dict(zip(min_cfg_df["key"], min_cfg_df["val_text"]))
nap_env_tzs = float(min_map.get("nap_amr_envelope_tzs", DEFAULT_NAP_AMR_ENVELOPE_TZS))
saved_fx = float(min_map.get("fx_tzs_per_usd", DEFAULT_PARAMS_CFG["meta"]["default_fx_tzs_per_usd"]))

pkg_opts = [k for k in PKGS if k != "Status Quo (No New Package)"]
c1, c2, c3, c4 = st.columns(4)
scope_opts = [usr["fac"]] if usr["role"] == "Facility" else ["ALL FACILITIES"] + facs_df["name"].tolist()
scope = c1.selectbox("1. Scope", scope_opts)
pkg = c2.selectbox("2. Policy Package", pkg_opts, index=min(4, len(pkg_opts) - 1))
wtp_key = c3.selectbox("3. WTP Benchmark", list(cfg["wtp_benchmarks_usd"].keys()), index=1)
wtp_usd = c4.number_input("WTP (USD/unit)", value=float(cfg["wtp_benchmarks_usd"][wtp_key]["value"]), min_value=10.0, step=25.0)

b1, b2, b3, b4 = st.columns(4)
curr = b1.selectbox("Currency", ["TZS", "USD"])
persp = b2.selectbox("Perspective", ["Societal (One Health)", "Healthcare Payer"])
met = b3.selectbox("Health Metric", ["DALYs Averted", "QALYs Gained"])
fx = b4.number_input("BoT FX (TZS/USD)", value=saved_fx, step=10.0)

i1, i2, i3, i4, i5 = st.columns(5)
dr = i1.number_input("Discount Rate", value=float(cfg["meta"]["discount_rate"]), min_value=0.0, max_value=0.12, step=0.005)
ir = i2.number_input("Inflation (BIA)", value=float(cfg["meta"]["default_inflation_rate"]), min_value=0.0, max_value=0.25, step=0.005)
uplift = i3.number_input("Cost Uplift", value=1.0, min_value=0.5, max_value=3.0, step=0.01)
n_psa = i4.selectbox("PSA Draws", [200, 500, 1000], index=0)
include_drafts = i5.checkbox("Include Drafts", value=True)

scoped_f = facs_df if scope == "ALL FACILITIES" else facs_df[facs_df["name"] == scope]
sub_f = scoped_f if include_drafts else scoped_f[scoped_f["status"] == "Approved"]
if sub_f.empty:
    sub_f = scoped_f

scoped_sir = sir_df if scope == "ALL FACILITIES" else sir_df[sir_df["fac"] == scope]
sub_sir = scoped_sir if include_drafts else scoped_sir[scoped_sir["status"] == "Approved"]

dt = compute_decision_tree(sub_sir, drug_costs_df, p_cfg, fx, uplift)

pop = float(sub_f["pop"].sum()) if not sub_f.empty else 18000.0
herd = float(sub_f["herd"].sum()) if not sub_f.empty else 6000.0
rural_share = float(sub_f["is_rural"].mean()) if not sub_f.empty else 0.65
ps = float(np.clip(dt["p_s"] * 0.30, 0.01, 0.6))
pr = float(np.clip((dt["p_r"] + 0.5 * dt["p_i"]) * 0.30, 0.01, 0.5))
mis = dt["cost_s_usd"]
mir = dt["cost_r_usd"]
fac_count = max(1, len(sub_f))

rr, cp, ca, sr, fc, acc_g, cap_s = PKGS[pkg]
base = simulate_markov(pop, herd, ps, pr, mis, mir, rr, cp, ca, sr, fc * fac_count, cap_s, persp, met, wtp_usd, dr, ir, uplift, p_cfg, rural_share, 0.0, dt["expected_cfr"])
base_tr_df = pd.DataFrame(base["tr"])

fp = db_fingerprint(DB_PATH)
fdf, eff_matrix, cost_matrix = cached_frontier_and_psa(
    fp, pop, herd, ps, pr, mis, mir, fac_count, persp, met, wtp_usd, dr, ir, uplift,
    rural_share, 0.0, n_psa, json.dumps(p_cfg, sort_keys=True), dt["expected_cfr"],
)

pkg_names = list(PKGS.keys())
nmb_matrix = eff_matrix * wtp_usd - cost_matrix
active_idx = pkg_names.index(pkg)
sq_idx = pkg_names.index("Status Quo (No New Package)")
prob_ce = float((nmb_matrix[:, active_idx] > nmb_matrix[:, sq_idx]).mean() * 100)
fmt = lambda v: "N/A" if pd.isna(v) else (f"TZS {v*fx:,.0f}" if curr == "TZS" else f"${v:,.1f}")

k1, k2, k3, k4 = st.columns(4)
k1.metric("Decision Tree Isolates (S/I/R)", f"{dt['total_isolates']:,} ({dt['p_s']*100:.0f}%/{dt['p_i']*100:.0f}%/{dt['p_r']*100:.0f}%)")
k2.metric("10-Yr Disc. (3%) ΔC", fmt(base["cd"]))
k3.metric(f"10-Yr {met}", f"{base['eff']:,.1f}")
k4.metric("ICER | PSA CE%", f"{fmt(base['icer'])} | {prob_ce:.1f}%")

tab0, tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "0. Decision Tree + Brief",
    "1. Markov Frontier & PSA",
    "2. Budget Impact & Export",
    "3. CHEERS 2022",
    "4. Facility S/I/R & Drug Costs",
    "5. Ministry, Optional Donors & Auth",
])

with tab0:
    st.subheader("Explicit Acute-Care Decision Tree (Live S/I/R Linked to Markov)")
    dt_mermaid = f"""
```mermaid
flowchart LR
    A[Suspected Infection<br/>n = {dt['total_isolates']:,}] --> B[Susceptible (S)<br/>{dt['p_s']*100:.1f}%]
    A --> C[Intermediate (I)<br/>{dt['p_i']*100:.1f}%]
    A --> D[Resistant (R)<br/>{dt['p_r']*100:.1f}%]
    B --> B1[Survive: {(1-dt['cfr_s'])*100:.1f}%<br/>Cost: {fmt(dt['cost_s_usd'])}]
    B --> B2[Death: {dt['cfr_s']*100:.1f}%]
    C --> C1[Survive: {(1-dt['cfr_i'])*100:.1f}%<br/>Cost: {fmt(dt['cost_i_usd'])}]
    C --> C2[Death: {dt['cfr_i']*100:.1f}%]
    D --> D1[Survive: {(1-dt['cfr_r'])*100:.1f}%<br/>Cost: {fmt(dt['cost_r_usd'])}]
    D --> D2[Death: {dt['cfr_r']*100:.1f}%]
