import io, sqlite3
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Tanzania Universal AMR HTA & AMS", page_icon="🇹🇿", layout="wide", initial_sidebar_state="collapsed")
DB = "universal_amr_hta_v3.db"

USERS = {
    "hepia_admin": ("HEPIA2026", "Lead Health Economist", "HEPIA Consultancy", "Admin", "ALL"),
    "moh_tanzania": ("MOH2026", "NAP-AMR Coordinator", "Ministry of Health Tanzania", "Executive", "ALL"),
    "cdc_who_partner": ("PARTNER2026", "AMR Technical Advisor", "CDC / WHO Country Office", "Executive", "ALL"),
    "dodoma_rrh": ("DODOMA2026", "AMS Lead Pharmacist", "Dodoma Regional Referral Hospital", "Facility", "Dodoma Regional Referral Hospital"),
    "mnh_dar": ("MNH2026", "Clinical Microbiologist", "Muhimbili National Hospital", "Facility", "Muhimbili National Hospital"),
}

PKGS = {
    "IPC Bundle (WHO Core)": (0.72, 6.8, 0.0, 0.00, 14000.0, 5.0),
    "Hospital AMS (TZ & WHO AWaRe)": (0.68, 8.5, 0.0, 0.00, 16500.0, 14.0),
    "Rapid Culture/AST (CDC Tracking)": (0.64, 13.2, 0.0, 0.00, 24000.0, 18.0),
    "Veterinary Biosecurity (One Health)": (0.84, 0.0, 3.2, 0.45, 18000.0, 4.0),
    "Integrated One Health (NAP-AMR)": (0.54, 19.5, 3.2, 0.65, 36000.0, 22.0),
}

def init_db():
  c = sqlite3.connect(DB)
  c.execute("CREATE TABLE IF NOT EXISTS facs(name TEXT PRIMARY KEY, reg TEXT, tier TEXT, pop REAL, herd REAL, susc REAL, res REAL, cs REAL, cr REAL, access_pct REAL, cdc_score REAL)")
  c.execute("CREATE TABLE IF NOT EXISTS bugs(id INTEGER PRIMARY KEY AUTOINCREMENT, fac TEXT, bug TEXT, drug1 TEXT, aware1 TEXT, tested REAL, res_n REAL, drug2 TEXT, aware2 TEXT, drug_tzs REAL, days REAL)")
  if c.execute("SELECT COUNT(*) FROM facs").fetchone()[0] == 0:
    c.executemany("INSERT INTO facs VALUES(?,?,?,?,?,?,?,?,?,?,?)", [
        ("Dodoma Regional Referral Hospital", "Dodoma", "Regional Referral", 18000, 6000, 3240, 2340, 262200, 1131600, 52.0, 71.0),
        ("Muhimbili National Hospital", "Dar es Salaam", "National/Zonal", 35000, 4000, 6300, 4900, 285000, 1250000, 48.0, 82.0),
        ("Bugando Medical Centre", "Mwanza", "National/Zonal", 28000, 5000, 5040, 3780, 270000, 1180000, 50.0, 76.0),
        ("KCMC Referral Hospital", "Kilimanjaro", "National/Zonal", 24000, 4500, 4320, 3120, 265000, 1150000, 54.0, 79.0),
    ])
  if c.execute("SELECT COUNT(*) FROM bugs").fetchone()[0] == 0:
    c.executemany("INSERT INTO bugs(fac,bug,drug1,aware1,tested,res_n,drug2,aware2,drug_tzs,days) VALUES(?,?,?,?,?,?,?,?,?,?)", [
        ("Dodoma Regional Referral Hospital", "Klebsiella pneumoniae", "Ceftriaxone", "Watch", 420, 265, "Meropenem", "Reserve", 480000, 6.5),
        ("Dodoma Regional Referral Hospital", "Escherichia coli", "Ciprofloxacin", "Watch", 510, 290, "Amikacin", "Access", 210000, 4.0),
        ("Dodoma Regional Referral Hospital", "Staphylococcus aureus (MRSA)", "Cloxacillin", "Access", 310, 145, "Vancomycin", "Watch", 390000, 5.5),
        ("Muhimbili National Hospital", "Klebsiella pneumoniae", "Ceftriaxone", "Watch", 890, 610, "Meropenem", "Reserve", 520000, 7.5),
        ("Muhimbili National Hospital", "Pseudomonas aeruginosa", "Meropenem", "Reserve", 340, 135, "Colistin", "Reserve", 980000, 9.0),
        ("Bugando Medical Centre", "Escherichia coli", "Ceftriaxone", "Watch", 640, 385, "Meropenem", "Reserve", 495000, 6.0),
        ("KCMC Referral Hospital", "Klebsiella pneumoniae", "Ceftriaxone", "Watch", 480, 275, "Meropenem", "Reserve", 475000, 6.0),
    ])
  c.commit()
  c.close()

init_db()

if "usr" not in st.session_state:
  st.title("🇹🇿 Universal One Health AMR HTA & AMS System")
  st.caption("WHO AWaRe & One Health | Tanzania NAP-AMR & AMS | CDC Core Elements | iDSI & CHEERS 2022")
  u = st.text_input("Username", placeholder="hepia_admin")
  p = st.text_input("Password", type="password")
  if st.button("Sign In", type="primary"):
    info = USERS.get(u.strip())
    if info and info[0] == p:
      st.session_state["usr"] = {"u": u.strip(), "name": info[1], "org": info[2], "role": info[3], "fac": info[4]}
      st.rerun()
    else:
      st.error("Invalid username or password")
  st.info("**Accounts:** `hepia_admin` / `HEPIA2026` | `moh_tanzania` / `MOH2026` | `cdc_who_partner` / `PARTNER2026` | `dodoma_rrh` / `DODOMA2026`")
  st.stop()

usr = st.session_state["usr"]
st.title("🇹🇿 Universal One Health AMR HTA & AMS System")
st.caption(f"User: **{usr['name']}** | {usr['org']} (`{usr['role']}`)")
if st.button("🚪 Sign Out"):
  del st.session_state["usr"]
  st.rerun()

c = sqlite3.connect(DB)
all_df = pd.read_sql_query("SELECT * FROM facs", c)
bugs_df = pd.read_sql_query("SELECT * FROM bugs", c)
c.close()

opts = [usr["fac"]] if usr["role"] == "Facility" else ["ALL FACILITIES"] + all_df["name"].tolist()
c1, c2 = st.columns(2)
scope = c1.selectbox("🏥 Facility / Scope", opts)
pkg = c1.selectbox("💊 NAP-AMR / AMS Package", list(PKGS.keys()), index=4)
curr = c1.selectbox("💱 Currency", ["TZS", "USD"])
persp = c2.selectbox("🌐 HTA Perspective", ["Societal (One Health)", "Healthcare Payer"])
met = c2.selectbox("📊 Outcome Metric", ["DALYs Averted", "QALYs Gained"])
fx = c2.number_input("BoT FX (TZS/USD)", value=2760, step=10)

sub = all_df if scope == "ALL FACILITIES" else all_df[all_df["name"] == scope]
sub_bugs = bugs_df.copy() if scope == "ALL FACILITIES" else bugs_df[bugs_df["fac"] == scope].copy()
if not sub_bugs.empty:
  sub_bugs["Res_%"] = (sub_bugs["res_n"] / sub_bugs["tested"].replace(0, 1) * 100).round(1)
  sub_bugs["Drug_Spend_TZS"] = sub_bugs["res_n"] * sub_bugs["drug_tzs"]
  sub_bugs["BedDays_Lost"] = sub_bugs["res_n"] * sub_bugs["days"]

pop, herd = float(sub["pop"].sum()), float(sub["herd"].sum())
susc, res_c = float(sub["susc"].sum()), float(sub["res"].sum())
ps, pr = np.clip(susc / max(1, pop), 0.01, 0.6), np.clip(res_c / max(1, pop), 0.01, 0.5)
mis = float((sub["susc"] * sub["cs"]).sum() / max(1, susc)) / fx
base_mir = float((sub["res"] * sub["cr"]).sum() / max(1, res_c)) / fx
if not sub_bugs.empty and sub_bugs["res_n"].sum() > 0:
  b_usd = float((sub_bugs["Drug_Spend_TZS"] + sub_bugs["BedDays_Lost"] * 85000).sum() / sub_bugs["res_n"].sum()) / fx
  mir = max(base_mir, b_usd)
else:
  mir = base_mir

def run_hybrid_hta(rr, cp, ca, sr, fc, acc_gain, p_res=pr, c_res=mir):
  inapp_sq, inapp_int = 0.48, max(0.08, 0.48 * rr)
  cfr_r_sq, cfr_r_int = 0.16 + 0.18 * inapp_sq, 0.16 + 0.18 * inapp_int
  pr_i = min(0.95, p_res * rr * (1 - 0.1 * sr))
  c_human, c_ams_staff, c_vet = pop * cp * 0.65, pop * cp * 0.35, herd * ca
  prog = c_human + c_ams_staff + c_vet + fc
  prod = 580.0 if persp == "Societal (One Health)" else 0.0
  live = 42000.0 * sr if persp == "Societal (One Health)" else 0.0
  s0, is0, ir0, r0 = pop, 0.0, 0.0, 0.0
  s1, is1, ir1, r1 = pop, 0.0, 0.0, 0.0
  dalys, qalys, cd, cu, av_ir = 0.0, 0.0, 0.0, 0.0, 0.0
  rows = []
  for t in range(1, 11):
    s0, is0, ir0, r0 = max(0.0, s0 * (0.988 - ps - p_res)) + r0 * 0.1, s0 * ps, s0 * p_res, r0 * 0.888 + is0 * 0.943 + ir0 * (1.0 - cfr_r_sq - 0.012)
    s1, is1, ir1, r1 = max(0.0, s1 * (0.988 - ps - pr_i)) + r1 * 0.1, s1 * ps, s1 * pr_i, r1 * 0.888 + is1 * 0.943 + ir1 * (1.0 - cfr_r_int - 0.012)
    df = 1.0 / (1.03 ** (t - 0.5))
    da = ((ir0 * 4.8 + is0 * 0.45) - (ir1 * 4.8 + is1 * 0.45)) * df
    qg = ((s1 * 0.88 + is1 * 0.72 + ir1 * 0.5 + r1 * 0.88) - (s0 * 0.88 + is0 * 0.72 + ir0 * 0.5 + r0 * 0.88)) * df
    off = ((is0 * mis + ir0 * (c_res + prod)) - (is1 * mis + ir1 * (c_res + prod))) + live
    nu = prog - off
    nd = nu * df
    dalys += da
    qalys += qg
    cd += nd
    cu += nu
    av_ir += ir0 - ir1
    rows.append({"Year": f"Yr {t:02d}", "Ir_SQ": round(ir0, 1), "Ir_Int": round(ir1, 1), "DALYs": round(da, 1), "Outlay_USD": round(prog, 1), "Offsets_USD": round(off, 1), "Net_BIA_USD": round(nu, 1)})
  eff = dalys if met == "DALYs Averted" else qalys
  return {
      "cd": cd, "cu": cu, "dalys": dalys, "eff": eff,
      "icer": (cd / dalys if dalys > 0 else 0.0), "nmb": (eff * 1250 - cd), "av_ir": av_ir,
      "cfr_sq": cfr_r_sq * 100, "cfr_int": cfr_r_int * 100,
      "inapp_sq": inapp_sq * 100, "inapp_int": inapp_int * 100,
      "acc_new": min(85.0, float(sub["access_pct"].mean()) + acc_gain),
      "df": pd.DataFrame(rows),
      "cost_split": pd.DataFrame({"Category": ["Diagnostics & Commodities", "AMS Staff & Training", "One Health Vet Biosecurity", "Fixed Governance"], "Annual_USD": [c_human, c_ams_staff, c_vet, fc]}),
  }

rr, cp, ca, sr, fc, acc_g = PKGS[pkg]
res = run_hybrid_hta(rr, cp, ca, sr, fc * len(sub), acc_g)

rng = np.random.default_rng(42)
psa_draws = []
for _ in range(250):
  sim = run_hybrid_hta(np.clip(rr * np.exp(rng.normal(0, 0.12)), 0.25, 0.98), cp, ca, sr, fc * len(sub), acc_g, np.clip(pr + rng.normal(0, 0.02), 0.02, 0.45), mir * np.exp(rng.normal(0, 0.15)))
  psa_draws.append((sim["eff"], sim["cd"]))

prob_1x = np.mean([(e * 1250 - c) > 0 for e, c in psa_draws]) * 100
fmt = lambda v: f"TZS {v*fx:,.0f}" if curr == "TZS" else f"${v:,.1f}"

st.divider()
k1, k2, k3 = st.columns(3)
k1.metric("10-Yr Inc. Cost (ΔC)", fmt(res["cd"]))
k2.metric(f"10-Yr {met}", f"{res['eff']:,.1f}")
k3.metric("ICER / DALY Averted", fmt(res["icer"]))
k4, k5, k6 = st.columns(3)
k4.metric("Net Monetary Benefit", fmt(res["nmb"]))
k5.metric("WHO Access Share", f"{res['acc_new']:.1f}% (Target ≥60%)")
k6.metric("PSA Prob. Cost-Effective", f"{prob_1x:.1f}%")

st.divider()
sec = st.radio("HTA & Stewardship Module", ["1. Bug-Drug & WHO AWaRe", "2. Decision Tree & Markov", "3. Micro-Costing & BIA", "4. Efficiency Frontier", "5. PSA/CEAC & Guidelines"], horizontal=True)

if sec == "1. Bug-Drug & WHO AWaRe":
  st.subheader(f"Pathogen–Drug Resistance & WHO AWaRe Escalation ({scope})")
  if not sub_bugs.empty:
    st.bar_chart(sub_bugs.groupby("bug")["Drug_Spend_TZS"].sum() / (fx if curr == "USD" else 1))
    st.table(sub_bugs[["fac", "bug", "drug1", "aware1", "Res_%", "drug2", "aware2", "Drug_Spend_TZS", "BedDays_Lost"]])
  if usr["role"] != "Executive":
