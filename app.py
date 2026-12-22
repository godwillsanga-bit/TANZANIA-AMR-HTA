import io, sqlite3
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Tanzania One Health AMR HTA & AMS DSS",
    page_icon="🇹🇿",
    layout="wide",
    initial_sidebar_state="collapsed",
)
DB = "amr_hta_v2.db"

USERS = {
    "hepia_admin": (
        "HEPIA2026",
        "Lead Health Economist",
        "HEPIA Consultancy",
        "Admin",
        "ALL",
    ),
    "moh_tanzania": (
        "MOH2026",
        "NAP-AMR Coordinator",
        "Ministry of Health",
        "Executive",
        "ALL",
    ),
    "cdc_who_partner": (
        "PARTNER2026",
        "AMR & AMS Advisor",
        "CDC / WHO Tanzania",
        "Executive",
        "ALL",
    ),
    "dodoma_rrh": (
        "DODOMA2026",
        "AMS Lead Pharmacist",
        "Dodoma Regional Referral Hospital",
        "Facility",
        "Dodoma Regional Referral Hospital",
    ),
    "mnh_dar": (
        "MNH2026",
        "Clinical Microbiologist",
        "Muhimbili National Hospital",
        "Facility",
        "Muhimbili National Hospital",
    ),
}

PKGS = {
    "IPC Bundle (WHO Core)": (0.72, 6.8, 0.0, 0.00, 14000.0),
    "Hospital AMS (WHO AWaRe)": (0.68, 8.5, 0.0, 0.00, 16500.0),
    "Rapid Blood Culture/AST": (0.64, 13.2, 0.0, 0.00, 24000.0),
    "Veterinary Biosecurity (FAO/WOAH)": (0.84, 0.0, 3.2, 0.45, 18000.0),
    "Integrated One Health (NAP-AMR)": (0.54, 19.5, 3.2, 0.65, 36000.0),
}

def init_db():
  c = sqlite3.connect(DB)
  c.execute(
      "CREATE TABLE IF NOT EXISTS facs(name TEXT PRIMARY KEY, reg TEXT, tier"
      " TEXT, pop REAL, herd REAL, susc REAL, res REAL, cs REAL, cr REAL)"
  )
  c.execute(
      "CREATE TABLE IF NOT EXISTS bugs(id INTEGER PRIMARY KEY AUTOINCREMENT,"
      " fac TEXT, bug TEXT, drug1 TEXT, aware1 TEXT, tested REAL, res_n REAL,"
      " drug2 TEXT, aware2 TEXT, drug_cost_tzs REAL, extra_days REAL)"
  )
  if c.execute("SELECT COUNT(*) FROM facs").fetchone()[0] == 0:
    c.executemany(
        "INSERT INTO facs VALUES(?,?,?,?,?,?,?,?,?)",
        [
            (
                "Dodoma Regional Referral Hospital",
                "Dodoma",
                "Regional Referral",
                18000,
                6000,
                3240,
                2340,
                262200,
                1131600,
            ),
            (
                "Muhimbili National Hospital",
                "Dar es Salaam",
                "National/Zonal",
                35000,
                4000,
                6300,
                4900,
                285000,
                1250000,
            ),
            (
                "Bugando Medical Centre",
                "Mwanza",
                "National/Zonal",
                28000,
                5000,
                5040,
                3780,
                270000,
                1180000,
            ),
            (
                "KCMC Referral Hospital",
                "Kilimanjaro",
                "National/Zonal",
                24000,
                4500,
                4320,
                3120,
                265000,
                1150000,
            ),
        ],
    )
  if c.execute("SELECT COUNT(*) FROM bugs").fetchone()[0] == 0:
    c.executemany(
        "INSERT INTO"
        " bugs(fac,bug,drug1,aware1,tested,res_n,drug2,aware2,drug_cost_tzs,extra_days)"
        " VALUES(?,?,?,?,?,?,?,?,?,?)",
        [
            (
                "Dodoma Regional Referral Hospital",
                "Klebsiella pneumoniae",
                "Ceftriaxone",
                "Watch",
                420,
                265,
                "Meropenem",
                "Reserve",
                480000,
                6.5,
            ),
            (
                "Dodoma Regional Referral Hospital",
                "Escherichia coli",
                "Ciprofloxacin",
                "Watch",
                510,
                290,
                "Amikacin",
                "Access",
                210000,
                4.0,
            ),
            (
                "Dodoma Regional Referral Hospital",
                "Staphylococcus aureus (MRSA)",
                "Cloxacillin",
                "Access",
                310,
                145,
                "Vancomycin",
                "Watch",
                390000,
                5.5,
            ),
            (
                "Muhimbili National Hospital",
                "Klebsiella pneumoniae",
                "Ceftriaxone",
                "Watch",
                890,
                610,
                "Meropenem",
                "Reserve",
                520000,
                7.5,
            ),
            (
                "Muhimbili National Hospital",
                "Pseudomonas aeruginosa",
                "Meropenem",
                "Reserve",
                340,
                135,
                "Colistin",
                "Reserve",
                980000,
                9.0,
            ),
            (
                "Muhimbili National Hospital",
                "Staphylococcus aureus (MRSA)",
                "Cloxacillin",
                "Access",
                620,
                310,
                "Vancomycin",
                "Watch",
                410000,
                6.0,
            ),
            (
                "Bugando Medical Centre",
                "Escherichia coli",
                "Ceftriaxone",
                "Watch",
                640,
                385,
                "Meropenem",
                "Reserve",
                495000,
                6.0,
            ),
            (
                "KCMC Referral Hospital",
                "Klebsiella pneumoniae",
                "Ceftriaxone",
                "Watch",
                480,
                275,
                "Meropenem",
                "Reserve",
                475000,
                6.0,
            ),
        ],
    )
  c.commit()
  c.close()

init_db()

if "usr" not in st.session_state:
  st.title("🇹🇿 Tanzania One Health AMR HTA & AMS System")
  st.caption(
      "HEPIA Consultancy | WHO AWaRe, CDC Core Elements, iDSI Reference Case &"
      " CHEERS 2022"
  )
  u = st.text_input("Username", placeholder="hepia_admin")
  p = st.text_input("Password", type="password")
  if st.button("Sign In", type="primary"):
    info = USERS.get(u.strip())
    if info and info[0] == p:
      st.session_state["usr"] = {
          "u": u.strip(),
          "name": info[1],
          "org": info[2],
          "role": info[3],
          "fac": info[4],
      }
      st.rerun()
    else:
      st.error("Invalid username or password")
  st.info(
      "**Demo Accounts:** `hepia_admin` / `HEPIA2026` | `moh_tanzania` /"
      " `MOH2026` | `cdc_who_partner` / `PARTNER2026` | `dodoma_rrh` /"
      " `DODOMA2026`"
  )
  st.stop()

usr = st.session_state["usr"]
st.title("🇹🇿 Tanzania One Health AMR HTA & AMS System")
st.caption(f"Logged in: **{usr['name']}** ({usr['org']} — `{usr['role']}`)")
if st.button("🚪 Sign Out"):
  del st.session_state["usr"]
  st.rerun()

c = sqlite3.connect(DB)
all_df = pd.read_sql_query("SELECT * FROM facs", c)
bugs_df = pd.read_sql_query("SELECT * FROM bugs", c)
c.close()

opts = (
    [usr["fac"]]
    if usr["role"] == "Facility"
    else ["ALL FACILITIES"] + all_df["name"].tolist()
)
col1, col2 = st.columns(2)
scope = col1.selectbox("🏥 Facility / Scope", opts)
pkg = col1.selectbox("💊 NAP-AMR / AMS Package", list(PKGS.keys()), index=4)
curr = col1.selectbox("💱 Currency", ["TZS", "USD"])
persp = col2.selectbox(
    "🌐 HTA Perspective", ["Societal (One Health)", "Healthcare Payer"]
)
met = col2.selectbox("📊 Outcome Metric", ["DALYs Averted", "QALYs Gained"])
fx = col2.number_input("BoT FX (TZS/USD)", value=2760, step=10)

sub = all_df if scope == "ALL FACILITIES" else all_df[all_df["name"] == scope]
sub_bugs = bugs_df if scope == "ALL FACILITIES" else bugs_df[bugs_df["fac"] == scope].copy()
if not sub_bugs.empty:
  sub_bugs["Res_Rate_%"] = (
      sub_bugs["res_n"] / sub_bugs["tested"].replace(0, 1) * 100
  ).round(1)
  sub_bugs["Annual_Excess_Spend_TZS"] = (
      sub_bugs["res_n"] * sub_bugs["drug_cost_tzs"]
  )
  sub_bugs["Annual_Excess_BedDays"] = sub_bugs["res_n"] * sub_bugs["extra_days"]

pop, herd = float(sub["pop"].sum()), float(sub["herd"].sum())
susc, res_c = float(sub["susc"].sum()), float(sub["res"].sum())
ps, pr = np.clip(susc / max(1, pop), 0.01, 0.6), np.clip(
    res_c / max(1, pop), 0.01, 0.5
)
mis = float((sub["susc"] * sub["cs"]).sum() / max(1, susc)) / fx

# Incorporate empirical pathogen-drug escalation cost if facility antibiogram data exists
base_mir = float((sub["res"] * sub["cr"]).sum() / max(1, res_c)) / fx
if not sub_bugs.empty and sub_bugs["res_n"].sum() > 0:
  bug_excess_usd = (
      float(
          (
              sub_bugs["Annual_Excess_Spend_TZS"]
              + sub_bugs["Annual_Excess_BedDays"] * 85000
          ).sum()
          / sub_bugs["res_n"].sum()
      )
      / fx
  )
  mir = max(base_mir, bug_excess_usd)
else:
  mir = base_mir

def calc(rr, cp, ca, sr, fc, p_res=pr, c_res=mir):
  pr_i = min(0.95, p_res * rr * (1 - 0.1 * sr))
  prog = pop * cp + herd * ca + fc
  prod = 580.0 if persp == "Societal (One Health)" else 0.0
  live = 42000.0 * sr if persp == "Societal (One Health)" else 0.0
  s0, is0, ir0, r0 = pop, 0.0, 0.0, 0.0
  s1, is1, ir1, r1 = pop, 0.0, 0.0, 0.0
  dalys, qalys, cd, av_ir = 0.0, 0.0, 0.0, 0.0
  rows = []
  for t in range(1, 11):
    s0, is0, ir0, r0 = (
        max(0.0, s0 * (0.988 - ps - p_res)) + r0 * 0.1,
        s0 * ps,
        s0 * p_res,
        r0 * 0.888 + is0 * 0.943 + ir0 * 0.748,
    )
    s1, is1, ir1, r1 = (
        max(0.0, s1 * (0.988 - ps - pr_i)) + r1 * 0.1,
        s1 * ps,
        s1 * pr_i,
        r1 * 0.888 + is1 * 0.943 + ir1 * 0.748,
    )
    df = 1.0 / (1.03 ** (t - 0.5))
    da = ((ir0 * 4.8 + is0 * 0.45) - (ir1 * 4.8 + is1 * 0.45)) * df
    qg = (
