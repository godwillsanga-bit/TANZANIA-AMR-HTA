import io, sqlite3
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Tanzania Universal AMR HTA & AMS", page_icon="🇹🇿", layout="wide", initial_sidebar_state="collapsed")
DB = "universal_amr_v8.db"

USERS = {
    "hepia_admin": ("HEPIA2026", "Lead Health Economist", "HEPIA Consultancy", "Admin", "ALL"),
    "moh_tanzania": ("MOH2026", "NAP-AMR Coordinator", "Ministry of Health", "Executive", "ALL"),
    "cdc_who_partner": ("PARTNER2026", "AMR Advisor", "CDC / WHO Tanzania", "Executive", "ALL"),
    "dodoma_rrh": ("DODOMA2026", "AMS Pharmacist", "Dodoma Regional Referral Hospital", "Facility", "Dodoma Regional Referral Hospital"),
    "mnh_dar": ("MNH2026", "Microbiologist", "Muhimbili National Hospital", "Facility", "Muhimbili National Hospital"),
}

PKGS = {
    "IPC Bundle (WHO Core)": (0.72, 6.8, 0.0, 0.00, 14000.0, 5.0),
    "Hospital AMS (TZ & WHO AWaRe)": (0.68, 8.5, 0.0, 0.00, 16500.0, 14.0),
    "Rapid Culture/AST (CDC)": (0.64, 13.2, 0.0, 0.00, 24000.0, 18.0),
    "Vet Biosecurity (One Health)": (0.84, 0.0, 3.2, 0.45, 18000.0, 4.0),
    "Integrated One Health (NAP-AMR)": (0.54, 19.5, 3.2, 0.65, 36000.0, 22.0),
}

c = sqlite3.connect(DB)
c.execute("CREATE TABLE IF NOT EXISTS facs(name TEXT PRIMARY KEY, reg TEXT, tier TEXT, pop REAL, herd REAL, susc REAL, res REAL, cs REAL, cr REAL, acc REAL)")
c.execute("CREATE TABLE IF NOT EXISTS bugs(id INTEGER PRIMARY KEY AUTOINCREMENT, fac TEXT, bug TEXT, d1 TEXT, aw1 TEXT, tst REAL, rn REAL, d2 TEXT, aw2 TEXT, tzs REAL, dys REAL)")
if c.execute("SELECT COUNT(*) FROM facs").fetchone()[0] == 0:
  c.executemany("INSERT INTO facs VALUES(?,?,?,?,?,?,?,?,?,?)", [("Dodoma Regional Referral Hospital", "Dodoma", "Regional Referral", 18000, 6000, 3240, 2340, 262200, 1131600, 52.0), ("Muhimbili National Hospital", "Dar es Salaam", "National/Zonal", 35000, 4000, 6300, 4900, 285000, 1250000, 48.0), ("Bugando Medical Centre", "Mwanza", "National/Zonal", 28000, 5000, 5040, 3780, 270000, 1180000, 50.0), ("KCMC Referral Hospital", "Kilimanjaro", "National/Zonal", 24000, 4500, 4320, 3120, 265000, 1150000, 54.0)])
if c.execute("SELECT COUNT(*) FROM bugs").fetchone()[0] == 0:
  c.executemany("INSERT INTO bugs(fac,bug,d1,aw1,tst,rn,d2,aw2,tzs,dys) VALUES(?,?,?,?,?,?,?,?,?,?)", [("Dodoma Regional Referral Hospital", "Klebsiella pneumoniae", "Ceftriaxone", "Watch", 420, 265, "Meropenem", "Reserve", 480000, 6.5), ("Dodoma Regional Referral Hospital", "Escherichia coli", "Ciprofloxacin", "Watch", 510, 290, "Amikacin", "Access", 210000, 4.0), ("Dodoma Regional Referral Hospital", "S. aureus (MRSA)", "Cloxacillin", "Access", 310, 145, "Vancomycin", "Watch", 390000, 5.5), ("Muhimbili National Hospital", "Klebsiella pneumoniae", "Ceftriaxone", "Watch", 890, 610, "Meropenem", "Reserve", 520000, 7.5), ("Muhimbili National Hospital", "Pseudomonas aeruginosa", "Meropenem", "Reserve", 340, 135, "Colistin", "Reserve", 980000, 9.0), ("Bugando Medical Centre", "Escherichia coli", "Ceftriaxone", "Watch", 640, 385, "Meropenem", "Reserve", 495000, 6.0), ("KCMC Referral Hospital", "Klebsiella pneumoniae", "Ceftriaxone", "Watch", 480, 275, "Meropenem", "Reserve", 475000, 6.0)])
c.commit(); c.close()

if "usr" not in st.session_state:
  st.title("🇹🇿 Universal One Health AMR HTA & AMS System")
  u = st.text_input("Username", placeholder="hepia_admin")
  p = st.text_input("Password", type="password")
  if st.button("Sign In", type="primary"):
    info = USERS.get(u.strip())
    if info and info[0] == p: st.session_state["usr"] = {"u": u.strip(), "name": info[1], "org": info[2], "role": info[3], "fac": info[4]}; st.rerun()
    else: st.error("Invalid credentials")
  st.info("**Demo:** `hepia_admin` / `HEPIA2026` | `moh_tanzania` / `MOH2026` | `cdc_who_partner` / `PARTNER2026` | `dodoma_rrh` / `DODOMA2026`")
  st.stop()

usr = st.session_state["usr"]
st.title("🇹🇿 Universal One Health AMR HTA & AMS System")
st.caption(f"User: **{usr['name']}** | {usr['org']} (`{usr['role']}`)")
if st.button("🚪 Sign Out"): del st.session_state["usr"]; st.rerun()

c = sqlite3.connect(DB)
all_df = pd.read_sql_query("SELECT * FROM facs", c)
bugs_df = pd.read_sql_query("SELECT * FROM bugs", c)
c.close()

opts = [usr["fac"]] if usr["role"] == "Facility" else ["ALL FACILITIES"] + all_df["name"].tolist()
c1, c2 = st.columns(2)
scope = c1.selectbox("🏥 Facility / Scope", opts)
pkg = c1.selectbox("💊 NAP-AMR / AMS Package", list(PKGS.keys()), index=4)
curr = c1.selectbox("💱 Currency", ["TZS", "USD"])
persp = c2.selectbox("🌐 Perspective", ["Societal (One Health)", "Healthcare Payer"])
met = c2.selectbox("📊 Metric", ["DALYs Averted", "QALYs Gained"])
fx = c2.number_input("BoT FX (TZS/USD)", value=2760, step=10)
