import io, sqlite3
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Tanzania Universal AMR HTA & AMS", page_icon="🇹🇿", layout="wide", initial_sidebar_state="collapsed")
DB = "universal_amr_v6.db"

USERS = {
    "hepia_admin": ("HEPIA2026", "Lead Health Economist", "HEPIA Consultancy", "Admin", "ALL"),
    "moh_tanzania": ("MOH2026", "NAP-AMR Coordinator", "Ministry of Health Tanzania", "Executive", "ALL"),
    "cdc_who_partner": ("PARTNER2026", "AMR Technical Advisor", "CDC / WHO Tanzania", "Executive", "ALL"),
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

c = sqlite3.connect(DB)
c.execute("CREATE TABLE IF NOT EXISTS facs(name TEXT PRIMARY KEY, reg TEXT, tier TEXT, pop REAL, herd REAL, susc REAL, res REAL, cs REAL, cr REAL, acc REAL)")
c.execute("CREATE TABLE IF NOT EXISTS bugs(id INTEGER PRIMARY KEY AUTOINCREMENT, fac TEXT, bug TEXT, d1 TEXT, aw1 TEXT, tst REAL, rn REAL, d2 TEXT, aw2 TEXT, tzs REAL, dys REAL)")
if c.execute("SELECT COUNT(*) FROM facs").fetchone()[0] == 0:
  c.executemany("INSERT INTO facs VALUES(?,?,?,?,?,?,?,?,?,?)", [("Dodoma Regional Referral Hospital", "Dodoma", "Regional Referral", 18000, 6000, 3240, 2340, 262200, 1131600, 52.0), ("Muhimbili National Hospital", "Dar es Salaam", "National/Zonal", 35000, 4000, 6300, 4900, 285000, 1250000, 48.0), ("Bugando Medical Centre", "Mwanza", "National/Zonal", 28000, 5000, 5040, 3780, 270000, 1180000, 50.0), ("KCMC Referral Hospital", "Kilimanjaro", "National/Zonal", 24000, 4500, 4320, 3120, 265000, 1150000, 54.0)])
if c.execute("SELECT COUNT(*) FROM bugs").fetchone()[0] == 0:
  c.executemany("INSERT INTO bugs(fac,bug,d1,aw1,tst,rn,d2,aw2,tzs,dys) VALUES(?,?,?,?,?,?,?,?,?,?)", [("Dodoma Regional Referral Hospital", "Klebsiella pneumoniae", "Ceftriaxone", "Watch", 420, 265, "Meropenem", "Reserve", 480000, 6.5), ("Dodoma Regional Referral Hospital", "Escherichia coli", "Ciprofloxacin", "Watch", 510, 290, "Amikacin", "Access", 210000, 4.0), ("Dodoma Regional Referral Hospital", "Staphylococcus aureus (MRSA)", "Cloxacillin", "Access", 310, 145, "Vancomycin", "Watch", 390000, 5.5), ("Muhimbili National Hospital", "Klebsiella pneumoniae", "Ceftriaxone", "Watch", 890, 610, "Meropenem", "Reserve", 520000, 7.5), ("Muhimbili National Hospital", "Pseudomonas aeruginosa", "Meropenem", "Reserve", 340, 135, "Colistin", "Reserve", 980000, 9.0), ("Bugando Medical Centre", "Escherichia coli", "Ceftriaxone", "Watch", 640, 385, "Meropenem", "Reserve", 495000, 6.0), ("KCMC Referral Hospital", "Klebsiella pneumoniae", "Ceftriaxone", "Watch", 480, 275, "Meropenem", "Reserve", 475000, 6.0)])
c.commit(); c.close()

if "usr" not in st.session_state:
  st.title("🇹🇿 Universal One Health AMR HTA & AMS System")
  st.caption("WHO AWaRe & One Health | Tanzania NAP-AMR & AMS | CDC Core Elements | iDSI & CHEERS 2022")
  u = st.text_input("Username", placeholder="hepia_admin")
  p = st.text_input("Password", type="password")
  if st.button("Sign In", type="primary"):
    info = USERS.get(u.strip())
    if info and info[0] == p: st.session_state["usr"] = {"u": u.strip(), "name": info[1], "org": info[2], "role": info[3], "fac": info[4]}; st.rerun()
    else: st.error("Invalid credentials")
  st.info("**Accounts:** `hepia_admin` / `HEPIA2026` | `moh_tanzania` / `MOH2026` | `cdc_who_partner` / `PARTNER2026` | `dodoma_rrh` / `DODOMA2026`")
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
persp = c2.selectbox("🌐 HTA Perspective", ["Societal (One Health)", "Healthcare Payer"])
met = c2.selectbox("📊 Outcome Metric", ["DALYs Averted", "QALYs Gained"])
fx = c2.number_input("BoT FX (TZS/USD)", value=2760, step=10)

sub = all_df if scope == "ALL FACILITIES" else all_df[all_df["name"] == scope]
sub_bugs = bugs_df.copy() if scope == "ALL FACILITIES" else bugs_df[bugs_df["fac"] == scope].copy()
if not sub_bugs.empty:
  sub_bugs["Res_%"] = (sub_bugs["rn"] / sub_bugs["tst"].replace(0, 1) * 100).round(1)
  sub_bugs["Spend_TZS"] = sub_bugs["rn"] * sub_bugs["tzs"]
  sub_bugs["BedDays"] = sub_bugs["rn"] * sub_bugs["dys"]

pop, herd, susc, res_c = float(sub["pop"].sum()), float(sub["herd"].sum()), float(sub["susc"].sum()), float(sub["res"].sum())
ps, pr = np.clip(susc / max(1, pop), 0.01, 0.6), np.clip(res_c / max(1, pop), 0.01, 0.5)
mis = float((sub["susc"] * sub["cs"]).sum() / max(1, susc)) / fx
base_mir = float((sub["res"] * sub["cr"]).sum() / max(1, res_c)) / fx
mir = max(base_mir, float((sub_bugs["Spend_TZS"] + sub_bugs["BedDays"] * 85000).sum() / sub_bugs["rn"].sum()) / fx) if (not sub_bugs.empty and sub_bugs["rn"].sum() > 0) else base_mir

def run_hta(rr, cp, ca, sr, fc, acc_g, p_res=pr, c_res=mir):
  in_sq, in_iv = 0.48, max(0.08, 0.48 * rr)
  cfr0, cfr1 = 0.16 + 0.18 * in_sq, 0.16 + 0.18 * in_iv
  pr_i = min(0.95, p_res * rr * (1 - 0.1 * sr))
  prog = pop * cp + herd * ca + fc
  prod = 580.0 if persp == "Societal (One Health)" else 0.0
  live = 42000.0 * sr if persp == "Societal (One Health)" else 0.0
  s0, is0, ir0, r0, s1, is1, ir1, r1 = pop, 0.0, 0.0, 0.0, pop, 0.0, 0.0, 0.0
  dalys, qalys, cd, av, rows = 0.0, 0.0, 0.0, 0.0, []
  for t in range(1, 11):
    s0, is0, ir0, r0 = max(0.0, s0 * (0.988 - ps - p_res)) + r0 * 0.1, s0 * ps, s0 * p_res, r0 * 0.888 + is0 * 0.943 + ir0 * (0.988 - cfr0)
    s1, is1, ir1, r1 = max(0.0, s1 * (0.988 - ps - pr_i)) + r1 * 0.1, s1 * ps, s1 * pr_i, r1 * 0.888 + is1 * 0.943 + ir1 * (0.988 - cfr1)
    df = 1.0 / (1.03 ** (t - 0.5))
    da = ((ir0 * 4.8 + is0 * 0.45) - (ir1 * 4.8 + is1 * 0.45)) * df
    qg = ((s1 * 0.88 + is1 * 0.72 + ir1 * 0.5 + r1 * 0.88) - (s0 * 0.88 + is0 * 0.72 + ir0 * 0.5 + r0 * 0.88)) * df
    off = ((is0 * mis + ir0 * (c_res + prod)) - (is1 * mis + ir1 * (c_res + prod))) + live
    nu = prog - off
    dalys += da; qalys += qg; cd += nu * df; av += ir0 - ir1
    rows.append({"Year": f"Yr {t:02d}", "Ir_SQ": round(ir0, 1), "Ir_Int": round(ir1, 1), "DALYs": round(da, 1), "Outlay_USD": round(prog, 1), "Offsets_USD": round(off, 1), "Net_BIA_USD": round(nu, 1)})
  eff = dalys if met == "DALYs Averted" else qalys
  return cd, dalys, eff, (cd / dalys if dalys > 0 else 0.0), (eff * 1250 - cd), av, in_sq * 100, in_iv * 100, cfr0 * 100, cfr1 * 100, min(85.0, float(sub["acc"].mean()) + acc_g), pd.DataFrame(rows)

rr, cp, ca, sr, fc, acc_g = PKGS[pkg]
cd, dalys, eff, icer, nmb, av, in0, in1, cfr0, cfr1, acc_n, df_tr = run_hta(rr, cp, ca, sr, fc * len(sub), acc_g)
rng = np.random.default_rng(42)
psa = [(x[2], x[0]) for _ in range(250) for x in [run_hta(np.clip(rr * np.exp(rng.normal(0, 0.12)), 0.25, 0.98), cp, ca, sr, fc * len(sub), acc_g, np.clip(pr + rng.normal(0, 0.02), 0.02, 0.45), mir * np.exp(rng.normal(0, 0.15)))]]
prob = np.mean([(e * 1250 - c) > 0 for e, c in psa]) * 100
fmt = lambda v: f"TZS {v*fx:,.0f}" if curr == "TZS" else f"${v:,.1f}"

st.divider()
k1, k2, k3 = st.columns(3)
k1.metric("10-Yr Inc. Cost (ΔC)", fmt(cd))
k2.metric(f"10-Yr {met}", f"{eff:,.1f}")
k3.metric("ICER / DALY Averted", fmt(icer))
k4, k5, k6 = st.columns(3)
k4.metric("Net Monetary Benefit", fmt(nmb))
k5.metric("WHO Access Share", f"{acc_n:.1f}% (≥60%)")
k6.metric("PSA Prob. Cost-Effective", f"{prob:.1f}%")

st.divider()
sec = st.radio("Module", ["1. Bug-Drug & AWaRe", "2. Decision Tree & Markov", "3. Costing & BIA", "4. Frontier", "5. PSA/CEAC & Export"], horizontal=True)

if sec == "1. Bug-Drug & AWaRe":
  if not sub_bugs.empty:
    st.bar_chart(sub_bugs.groupby("bug")["Spend_TZS"].sum() / (fx if curr == "USD" else 1))
    st.table(sub_bugs[["fac", "bug", "d1", "aw1", "Res_%", "d2", "aw2", "Spend_TZS", "BedDays"]])
  if usr["role"] != "Executive":
    b_txt = st.text_area("Paste WHONET Rows (Facility, Pathogen, Drug1, AWaRe1, Tested, Res_N, Drug2, AWaRe2, Extra_TZS, Extra_Days)")
    if st.button("💾 Save Antibiogram Rows"):
      c = sqlite3.connect(DB); n = 0
      for ln in b_txt.strip().splitlines():
        p = ln.split("\t") if "\t" in ln else ln.split(",")
        if len(p) >= 10: c.execute("INSERT INTO bugs(fac,bug,d1,aw1,tst,rn,d2,aw2,tzs,dys) VALUES(?,?,?,?,?,?,?,?,?,?)", (p[0].strip(), p[1].strip(), p[2].strip(), p[3].strip(), float(p[4]), float(p[5]), p[6].strip(), p[7].strip(), float(p[8]), float(p[9]))); n += 1
      c.commit(); c.close()
      if n > 0: st.success(f"Saved {n} rows!"); st.rerun()
elif sec == "2. Decision Tree & Markov":
  if not st.session_state.get("edited_tree_markup"):
    st.info("Ensure all conditional logic blocks are properly indented.")
  st.table(pd.DataFrame([("Inappropriate Empirical Therapy", f"{in0:.1f}%", f"{in1:.1f}%"), ("30-Day Resistant Sepsis CFR", f"{cfr0:.1f}%", f"{cfr1:.1f}%"), ("10-Yr Resistant Cases Averted", "0", f"{av:,.0f}")], columns=["Decision Tree Node", "Status Quo", pkg]))
