import io, sqlite3
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Tanzania National AMR HTA & AMS", page_icon="🇹🇿", layout="wide", initial_sidebar_state="collapsed")
DB = "tanzania_35_hospitals.db"

USERS = {
    "hepia_admin": ("HEPIA2026", "Lead Health Economist", "HEPIA Consultancy", "Admin", "ALL"),
    "moh_tanzania": ("MOH2026", "NAP-AMR Coordinator", "Ministry of Health Tanzania", "Executive", "ALL"),
    "cdc_who_partner": ("PARTNER2026", "AMR Technical Advisor", "CDC / WHO Tanzania", "Executive", "ALL"),
    "dodoma_rrh": ("DODOMA2026", "AMS Lead Pharmacist", "Dodoma Regional Referral Hospital", "Facility", "Dodoma Regional Referral Hospital"),
    "bmh_dodoma": ("BMH2026", "Clinical Pharmacist", "Benjamin Mkapa Hospital (BMH)", "Facility", "Benjamin Mkapa Hospital (BMH)"),
    "mnh_dar": ("MNH2026", "Clinical Microbiologist", "Muhimbili National Hospital (MNH)", "Facility", "Muhimbili National Hospital (MNH)"),
}

PKGS = {
    "IPC Bundle (WHO Core)": (0.72, 6.8, 0.0, 0.00, 14000.0, 5.0),
    "Hospital AMS (TZ & WHO AWaRe)": (0.68, 8.5, 0.0, 0.00, 16500.0, 14.0),
    "Rapid Culture/AST (CDC)": (0.64, 13.2, 0.0, 0.00, 24000.0, 18.0),
    "Vet Biosecurity (One Health)": (0.84, 0.0, 3.2, 0.45, 18000.0, 4.0),
    "Integrated One Health (NAP-AMR)": (0.54, 19.5, 3.2, 0.65, 36000.0, 22.0),
}

SEED_FACS = [
    ("Muhimbili National Hospital (MNH)", "Dar es Salaam", "National", 35000, 4000, 6300, 4900, 285000, 1250000, 48.0),
    ("Benjamin Mkapa Hospital (BMH)", "Dodoma", "Zonal", 26000, 5500, 4680, 3510, 275000, 1200000, 50.0),
    ("Bugando Medical Centre (BMC)", "Mwanza", "Zonal", 28000, 5000, 5040, 3780, 270000, 1180000, 50.0),
    ("Kilimanjaro Christian Medical Centre (KCMC)", "Kilimanjaro", "Zonal", 24000, 4500, 4320, 3120, 265000, 1150000, 54.0),
    ("Mbeya Zonal Referral Hospital (MZRH)", "Mbeya", "Zonal", 23000, 5200, 4140, 2990, 265000, 1150000, 51.0),
    ("Mtwara Southern Zone Referral Hospital", "Mtwara", "Zonal", 18000, 4000, 3240, 2250, 260000, 1120000, 53.0),
    ("Mnazi Mmoja Referral Hospital", "Unguja (Zanzibar)", "National/Zonal", 22000, 3500, 3960, 2860, 270000, 1180000, 51.0),
    ("Dodoma Regional Referral Hospital", "Dodoma", "Regional Referral", 18000, 6000, 3240, 2340, 262200, 1131600, 52.0),
    ("Amana Regional Referral Hospital", "Dar es Salaam", "Regional Referral", 21000, 2500, 3780, 2835, 268000, 1160000, 49.0),
    ("Mwananyamala Regional Referral Hospital", "Dar es Salaam", "Regional Referral", 20000, 2200, 3600, 2700, 268000, 1160000, 49.0),
    ("Temeke Regional Referral Hospital", "Dar es Salaam", "Regional Referral", 22000, 2400, 3960, 2970, 268000, 1160000, 48.0),
    ("Mount Meru Regional Referral Hospital", "Arusha", "Regional Referral", 19000, 7500, 3420, 2470, 265000, 1145000, 52.0),
    ("Mawenzi Regional Referral Hospital", "Kilimanjaro", "Regional Referral", 16000, 5000, 2880, 2000, 260000, 1120000, 55.0),
    ("Bombo Regional Referral Hospital", "Tanga", "Regional Referral", 18500, 5500, 3330, 2405, 262000, 1130000, 53.0),
    ("Morogoro Regional Referral Hospital", "Morogoro", "Regional Referral", 19500, 6200, 3510, 2535, 262000, 1135000, 51.0),
    ("Tumbi Regional Referral Hospital", "Pwani", "Regional Referral", 17500, 4800, 3150, 2275, 264000, 1140000, 52.0),
    ("Sekou-Toure Regional Referral Hospital", "Mwanza", "Regional Referral", 19000, 5800, 3420, 2470, 262000, 1130000, 51.0),
    ("Bukoba Regional Referral Hospital", "Kagera", "Regional Referral", 16500, 6500, 2970, 2060, 258000, 1110000, 54.0),
    ("Musoma Regional Referral Hospital", "Mara", "Regional Referral", 16000, 7000, 2880, 2080, 258000, 1115000, 52.0),
    ("Shinyanga Regional Referral Hospital", "Shinyanga", "Regional Referral", 17000, 8500, 3060, 2210, 260000, 1120000, 51.0),
    ("Geita Regional Referral Hospital", "Geita", "Regional Referral", 17500, 6800, 3150, 2275, 260000, 1125000, 50.0),
    ("Simiyu Regional Referral Hospital", "Simiyu", "Regional Referral", 15000, 8200, 2700, 1950, 256000, 1105000, 53.0),
    ("Singida Regional Referral Hospital", "Singida", "Regional Referral", 15500, 7800, 2790, 1940, 258000, 1110000, 54.0),
    ("Kitete Regional Referral Hospital", "Tabora", "Regional Referral", 17500, 8000, 3150, 2275, 260000, 1120000, 52.0),
    ("Maweni Regional Referral Hospital", "Kigoma", "Regional Referral", 16500, 5200, 2970, 2060, 258000, 1110000, 54.0),
    ("Katavi Regional Referral Hospital", "Katavi", "Regional Referral", 13500, 6500, 2430, 1690, 255000, 1100000, 55.0),
    ("Manyara Regional Referral Hospital", "Manyara", "Regional Referral", 14500, 8800, 2610, 1810, 256000, 1105000, 54.0),
    ("Iringa Regional Referral Hospital", "Iringa", "Regional Referral", 16500, 5400, 2970, 2145, 260000, 1125000, 53.0),
    ("Mbeya Regional Referral Hospital", "Mbeya", "Regional Referral", 17500, 5600, 3150, 2275, 262000, 1130000, 51.0),
    ("Njombe Regional Referral Hospital", "Njombe", "Regional Referral", 14000, 4600, 2520, 1750, 258000, 1110000, 55.0),
    ("Songwe Regional Referral Hospital", "Songwe", "Regional Referral", 14500, 5800, 2610, 1810, 256000, 1105000, 54.0),
    ("Songea Regional Referral Hospital", "Ruvuma", "Regional Referral", 16000, 5100, 2880, 2000, 258000, 1115000, 53.0),
    ("Sumbawanga Regional Referral Hospital", "Rukwa", "Regional Referral", 15000, 6400, 2700, 1875, 256000, 1105000, 54.0),
    ("Sokoine Regional Referral Hospital", "Lindi", "Regional Referral", 14500, 4200, 2610, 1810, 256000, 1105000, 54.0),
    ("Ligula Regional Referral Hospital", "Mtwara", "Regional Referral", 15500, 4400, 2790, 1940, 258000, 1110000, 53.0),
]

c = sqlite3.connect(DB)
c.execute("CREATE TABLE IF NOT EXISTS facs(name TEXT PRIMARY KEY, reg TEXT, tier TEXT, pop REAL, herd REAL, susc REAL, res REAL, cs REAL, cr REAL, acc REAL)")
c.execute("CREATE TABLE IF NOT EXISTS bugs(id INTEGER PRIMARY KEY AUTOINCREMENT, fac TEXT, bug TEXT, d1 TEXT, aw1 TEXT, tst REAL, rn REAL, d2 TEXT, aw2 TEXT, tzs REAL, dys REAL)")
if c.execute("SELECT COUNT(*) FROM facs").fetchone()[0] == 0:
  c.executemany("INSERT INTO facs VALUES(?,?,?,?,?,?,?,?,?,?)", SEED_FACS)
if c.execute("SELECT COUNT(*) FROM bugs").fetchone()[0] == 0:
  c.executemany("INSERT INTO bugs(fac,bug,d1,aw1,tst,rn,d2,aw2,tzs,dys) VALUES(?,?,?,?,?,?,?,?,?,?)", [
      ("Dodoma Regional Referral Hospital", "Klebsiella pneumoniae", "Ceftriaxone", "Watch", 420, 265, "Meropenem", "Reserve", 480000, 6.5),
      ("Benjamin Mkapa Hospital (BMH)", "Klebsiella pneumoniae", "Ceftriaxone", "Watch", 560, 355, "Meropenem", "Reserve", 500000, 7.0),
      ("Muhimbili National Hospital (MNH)", "Klebsiella pneumoniae", "Ceftriaxone", "Watch", 890, 610, "Meropenem", "Reserve", 520000, 7.5),
      ("Bugando Medical Centre (BMC)", "Escherichia coli", "Ceftriaxone", "Watch", 640, 385, "Meropenem", "Reserve", 495000, 6.0),
      ("Kilimanjaro Christian Medical Centre (KCMC)", "Klebsiella pneumoniae", "Ceftriaxone", "Watch", 480, 275, "Meropenem", "Reserve", 475000, 6.0),
  ])
c.commit(); c.close()

if "usr" not in st.session_state:
  st.title("🇹🇿 Tanzania National AMR HTA & AMS System")
  u = st.text_input("Username", placeholder="hepia_admin")
  p = st.text_input("Password", type="password")
  if st.button("Sign In", type="primary"):
    info = USERS.get(u.strip())
    if info and info[0] == p: st.session_state["usr"] = {"u": u.strip(), "name": info[1], "org": info[2], "role": info[3], "fac": info[4]}; st.rerun()
    else: st.error("Invalid credentials")
  st.info("**Demo:** `hepia_admin` / `HEPIA2026` | `moh_tanzania` / `MOH2026` | `dodoma_rrh` / `DODOMA2026` | `bmh_dodoma` / `BMH2026`")
  st.stop()

usr = st.session_state["usr"]
st.title("🇹🇿 Tanzania National AMR HTA & AMS System")
st.caption(f"User: **{usr['name']}** | {usr['org']} (`{usr['role']}`)")
if st.button("🚪 Sign Out"): del st.session_state["usr"]; st.rerun()

c = sqlite3.connect(DB)
all_df = pd.read_sql_query("SELECT * FROM facs", c)
bugs_df = pd.read_sql_query("SELECT * FROM bugs", c)
c.close()

opts = [usr["fac"]] if usr["role"] == "Facility" else ["ALL FACILITIES (35 Referral Hospitals)"] + all_df["name"].tolist()
c1, c2 = st.columns(2)
scope = c1.selectbox("🏥 Facility / Scope", opts)
pkg = c1.selectbox("💊 NAP-AMR / AMS Package", list(PKGS.keys()), index=4)
curr = c1.selectbox("💱 Currency", ["TZS", "USD"])
persp = c2.selectbox("🌐 Perspective", ["Societal (One Health)", "Healthcare Payer"])
met = c2.selectbox("📊 Metric", ["DALYs Averted", "QALYs Gained"])
fx = c2.number_input("BoT FX (TZS/USD)", value=2760, step=10)
sub = all_df if scope.startswith("ALL FACILITIES") else all_df[all_df["name"] == scope]
sub_bugs = bugs_df.copy() if scope.startswith("ALL FACILITIES") else bugs_df[bugs_df["fac"] == scope].copy()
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
  dalys, qalys, cd, cu, av, rows = 0.0, 0.0, 0.0, 0.0, 0.0, []
  for t in range(1, 11):
    s0, is0, ir0, r0 = max(0.0, s0 * (0.988 - ps - p_res)) + r0 * 0.1, s0 * ps, s0 * p_res, r0 * 0.888 + is0 * 0.943 + ir0 * (0.988 - cfr0)
    s1, is1, ir1, r1 = max(0.0, s1 * (0.988 - ps - pr_i)) + r1 * 0.1, s1 * ps, s1 * pr_i, r1 * 0.888 + is1 * 0.943 + ir1 * (0.988 - cfr1)
    df = 1.0 / (1.03 ** (t - 0.5))
    da = ((ir0 * 4.8 + is0 * 0.45) - (ir1 * 4.8 + is1 * 0.45)) * df
    qg = ((s1 * 0.88 + is1 * 0.72 + ir1 * 0.5 + r1 * 0.88) - (s0 * 0.88 + is0 * 0.72 + ir0 * 0.5 + r0 * 0.88)) * df
    off = ((is0 * mis + ir0 * (c_res + prod)) - (is1 * mis + ir1 * (c_res + prod))) + live
    nu = prog - off
    dalys += da; qalys += qg; cd += nu * df; cu += nu; av += ir0 - ir1
    rows.append({"Year": f"Yr {t:02d}", "Ir_SQ": round(ir0, 1), "Ir_Int": round(ir1, 1), "DALYs": round(da, 1), "Outlay_USD": round(prog, 1), "Offsets_USD": round(off, 1), "Net_BIA_USD": round(nu, 1)})
  eff = dalys if met == "DALYs Averted" else qalys
  return cd, cu, prog * 10, dalys, eff, (cd / dalys if dalys > 0 else 0.0), (eff * 1250 - cd), av, in_sq * 100, in_iv * 100, cfr0 * 100, cfr1 * 100, min(85.0, float(sub["acc"].mean()) + acc_g), pd.DataFrame(rows)

rr, cp, ca, sr, fc, acc_g = PKGS[pkg]
cd, cu, gross10, dalys, eff, icer, nmb, av, in0, in1, cfr0, cfr1, acc_n, df_tr = run_hta(rr, cp, ca, sr, fc * len(sub), acc_g)
rng = np.random.default_rng(42)
psa = [{"Effect": round(x[4], 1), "Inc_Cost_USD": round(x[0], 1)} for _ in range(250) for x in [run_hta(np.clip(rr * np.exp(rng.normal(0, 0.12)), 0.25, 0.98), cp, ca, sr, fc * len(sub), acc_g, np.clip(pr + rng.normal(0, 0.02), 0.02, 0.45), mir * np.exp(rng.normal(0, 0.15)))]]
psa_df = pd.DataFrame(psa)
prob = float(((psa_df["Effect"] * 1250 - psa_df["Inc_Cost_USD"]) > 0).mean() * 100)
fmt = lambda v: f"TZS {v*fx:,.0f}" if curr == "TZS" else f"${v:,.1f}"

st.divider()
k1, k2, k3 = st.columns(3)
k1.metric("10-Yr Inc. Cost (ΔC)", fmt(cd)); k2.metric(f"10-Yr {met}", f"{eff:,.1f}"); k3.metric("ICER / DALY Averted", fmt(icer))
k4, k5, k6 = st.columns(3)
k4.metric("Net Monetary Benefit", fmt(nmb)); k5.metric("WHO Access Share", f"{acc_n:.1f}% (≥60%)"); k6.metric("PSA Prob. Cost-Effective", f"{prob:.1f}%")

st.divider()
sec = st.radio("Module", ["1. Bug-Drug & Facilities", "2. Decision Tree & Markov", "3. CE Plane & Tornado", "4. National Tier Scaling", "5. BIA & Export"], horizontal=True)

if sec == "1. Bug-Drug & Facilities":
  if not sub_bugs.empty:
    st.bar_chart(sub_bugs.groupby("bug")["Spend_TZS"].sum() / (fx if curr == "USD" else 1))
    st.table(sub_bugs[["fac", "bug", "d1", "aw1", "Res_%", "d2", "aw2", "Spend_TZS", "BedDays"]])
  st.subheader(f"Active Referral Hospitals ({len(sub)})")
  st.table(sub[["name", "reg", "tier", "pop", "res", "cr", "acc"]])
  if usr["role"] != "Executive":
    f_txt = st.text_area("Paste Facility Rows (Name, Region, Tier, Pop, Herd, Susc, Res, Susc_TZS, Res_TZS, Access_%)")
    if st.button("💾 Save Facilities"):
      c = sqlite3.connect(DB); n = 0
      for ln in f_txt.strip().splitlines():
        p = ln.split("\t") if "\t" in ln else ln.split(",")
        if len(p) >= 10: c.execute("INSERT OR REPLACE INTO facs VALUES(?,?,?,?,?,?,?,?,?,?)", (p[0].strip(), p[1].strip(), p[2].strip(), float(p[3]), float(p[4]), float(p[5]), float(p[6]), float(p[7]), float(p[8]), float(p[9]))); n += 1
      c.commit(); c.close()
      if n > 0: st.success(f"Saved {n} facilities!"); st.rerun()
              b_txt = st.text_area("Paste WHONET Antibiogram Rows (Facility, Pathogen, Drug1, AWaRe1, Tested, Res_N, Drug2, AWaRe2, Extra_TZS, Extra_Days)")
    if st.button("💾 Save Antibiograms"):
      c = sqlite3.connect(DB); nb = 0
      for ln in b_txt.strip().splitlines():
        p = ln.split("\t") if "\t" in ln else ln.split(",")
        if len(p) >= 10:
          c.execute("INSERT INTO bugs(fac,bug,d1,aw1,tst,rn,d2,aw2,tzs,dys) VALUES(?,?,?,?,?,?,?,?,?,?)", (p[0].strip(), p[1].strip(), p[2].strip(), p[3].strip(), float(p[4]), float(p[5]), p[6].strip(), p[7].strip(), float(p[8]), float(p[9])))
          nb += 1
      c.commit(); c.close()
      if nb > 0: st.success(f"Saved {nb} antibiogram rows!"); st.rerun()

    if st.button("💾 Save Antibiograms"):
      c = sqlite3.connect(DB); nb = 0
      for ln in b_txt.strip().splitlines():
        p = ln.split("\t") if "\t" in ln else ln.split(",")
        if len(p) >= 10:
          c.execute("INSERT INTO bugs(fac,bug,d1,aw1,tst,rn,d2,aw2,tzs,dys) VALUES(?,?,?,?,?,?,?,?,?,?)", (p[0].strip(), p[1].strip(), p[2].strip(), p[3].strip(), float(p[4]), float(p[5]), p[6].strip(), p[7].strip(), float(p[8]), float(p[9])))
          nb += 1
      c.commit(); c.close()
      if nb > 0: st.success(f"Saved {nb} antibiogram rows!"); st.rerun()

elif sec == "2. Decision Tree & Markov":
  st.table(pd.DataFrame([("Inappropriate Empirical Therapy", f"{in0:.1f}%", f"{in1:.1f}%"), ("30-Day Resistant Sepsis CFR", f"{cfr0:.1f}%", f"{cfr1:.1f}%"), ("10-Yr Resistant Cases Averted", "0", f"{av:,.0f}")], columns=["Clinical Node", "Status Quo", pkg]))
  st.line_chart(df_tr.set_index("Year")[["Ir_SQ", "Ir_Int"]])
elif sec == "3. CE Plane & Tornado":
  fdf = pd.DataFrame([{"Package": k, "Inc_Cost_USD": round(x[0], 1), "DALYs": round(x[3], 1), "ICER_USD": round(x[5], 1), "NMB_USD": round(x[6], 1)} for k, v in PKGS.items() for x in [run_hta(v[0], v[1], v[2], v[3], v[4] * len(sub), v[5])]]).sort_values("NMB_USD", ascending=False)
  st.scatter_chart(fdf, x="DALYs", y="Inc_Cost_USD", color="Package")
  st.table(fdf)
  dsa = pd.DataFrame([
      {"Parameter": "Intervention RR (0.42–0.85)", "Low_NMB": round(run_hta(0.85, cp, ca, sr, fc * len(sub), acc_g)[6], 0), "High_NMB": round(run_hta(0.42, cp, ca, sr, fc * len(sub), acc_g)[6], 0)},
      {"Parameter": "Resistant Case Cost (±35%)", "Low_NMB": round(run_hta(rr, cp, ca, sr, fc * len(sub), acc_g, pr, mir * 0.65)[6], 0), "High_NMB": round(run_hta(rr, cp, ca, sr, fc * len(sub), acc_g, pr, mir * 1.35)[6], 0)},
      {"Parameter": "Baseline AMR Rate (±30%)", "Low_NMB": round(run_hta(rr, cp, ca, sr, fc * len(sub), acc_g, pr * 0.70, mir)[6], 0), "High_NMB": round(run_hta(rr, cp, ca, sr, fc * len(sub), acc_g, min(0.45, pr * 1.30), mir)[6], 0)},
  ])
  st.bar_chart(dsa.set_index("Parameter")[["Low_NMB", "High_NMB"]], horizontal=True)
  ceac = pd.DataFrame([{"WTP_USD": w, "Prob_CE_%": round(((psa_df["Effect"] * w - psa_df["Inc_Cost_USD"]) > 0).mean() * 100, 1)} for w in [0, 250, 500, 625, 800, 1000, 1250, 1500, 2000]])
  st.line_chart(ceac.set_index("WTP_USD"))
elif sec == "4. National Tier Scaling":
  sc1, sc2, sc3 = st.columns(3)
  cov_z = sc1.slider("National & Zonal (7) Coverage %", 0, 100, 100)
  cov_r = sc2.slider("Regional Referral (28) Coverage %", 0, 100, 85)
  cov_d = sc3.slider("District Hospitals (184) Coverage %", 0, 100, 50)
  tiers = [("National & Zonal Referral Hospitals", 7, cov_z, 25000), ("Regional Referral Hospitals (28 RRHs)", 28, cov_r, 17500), ("District & Council Hospitals", 184, cov_d, 8000)]
  s_rows = []
  for t_name, tot_f, cov_p, coh_f in tiers:
    cov_f = round(tot_f * cov_p / 100.0)
    t_pop = cov_f * coh_f
    sf = t_pop / max(1.0, pop)
    s_rows.append({"Tanzania Tier": t_name, "Covered_Facilities": f"{cov_f}/{tot_f}", "Covered_Pop": t_pop, "10Yr_Gross_Cost": fmt(sf * gross10), "10Yr_Net_Fiscal": fmt(sf * cu), "10Yr_DALYs_Averted": round(sf * dalys, 0)})
  st.table(pd.DataFrame(s_rows))
elif sec == "5. BIA & Export":
  st.bar_chart(df_tr.set_index("Year")[["Outlay_USD", "Offsets_USD", "Net_BIA_USD"]])
  buf = io.BytesIO()
  with pd.ExcelWriter(buf, engine="openpyxl") as w:
    sub.to_excel(w, sheet_name="Facilities", index=False); sub_bugs.to_excel(w, sheet_name="Bug_Drug_AWaRe", index=False); df_tr.to_excel(w, sheet_name="Markov_BIA_10Yr", index=False); psa_df.to_excel(w, sheet_name="PSA_Draws", index=False)
  st.download_button("📥 Download Complete HTA & AMS Dossier (.xlsx)", buf.getvalue(), file_name="Tanzania_National_AMR_HTA.xlsx")
