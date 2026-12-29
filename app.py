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
      @import url('https://googleapis.com');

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
        max-width: 1440px;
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
        padding: 14px 18px 10px 18px;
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
      .brief-box {
        background: #ffffff;
        border: 1px solid #cbd5e1;
        border-top: 5px solid #093d33;
        border-radius: 14px;
        padding: 22px 26px;
        box-shadow: 0 8px 24px rgba(15, 36, 33, 0.06);
      }
      .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        background: #e7f0ed;
        padding: 6px;
        border-radius: 14px;
        border: 1px solid #d2e2dd;
        flex-wrap: wrap;
      }
      .stTabs [data-baseweb="tab"] {
        height: 40px;
        border-radius: 10px;
        padding: 0 14px;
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
    "Anchors: USD/TZS ~2,791.95 | WB GDP/cap ~$1,319 (2025) | "
    "NAP-AMR 2023–2028 ref TZS 61.54B | TZ Policy Guidelines for Implementing AMS (June 2020)."
)

STARTER_ACCOUNTS = [
    ("hepia_admin", "HEPIA2026", "Lead Health Economist", "HEPIA Consultancy", "Admin", "ALL"),
    ("moh_tanzania", "MOH2026", "NAP-AMR Coordinator", "Ministry of Health Tanzania", "Executive", "ALL"),
    ("mlf_moa_onehealth", "ONEHEALTH2026", "MCC One Health Focal Person", "PMO-One Health / MLF / MoA", "Executive", "ALL"),
    ("cdc_who_partner", "PARTNER2026", "AMR Technical Advisor", "CDC / WHO / FAO Tanzania", "Executive", "ALL"),
    ("dodoma_rrh", "DODOMA2026", "AMS Lead Pharmacist", "Dodoma Regional Referral Hospital", "Facility", "Dodoma Regional Referral Hospital"),
    ("bmh_dodoma", "BMH2026", "Clinical Pharmacist", "Benjamin Mkapa Hospital (BMH)", "Facility", "Benjamin Mkapa Hospital (BMH)"),
    ("mnh_dar", "MNH2026", "Clinical Microbiologist", "Muhimbili National Hospital (MNH)", "Facility", "Muhimbili National Hospital (MNH)"),
]

GUIDANCE_STANDARDS = pd.DataFrame([
    {"Framework": "Health Economics (CHEERS 2022 / iDSI)", "Application": "3% real discounting for CUA; separate nominal BIA with inflation; strict/extended dominance; CEAC/CEAF; rural equity NMB."},
    {"Framework": "STEDI & STRIDES AMR Value Frameworks", "Application": "Captures Spectrum, Transmission, Enablement, Diversity, and Insurance externalities for antibiotics & rapid/AST diagnostics."},
    {"Framework": "TZ Policy Guidelines for Implementing AMS (June 2020)", "Application": "6 Value-Chain Pillars (4.1 R&D, 4.2 Feed/Effluents, 4.3 STG/NEMLIT, 4.4 Supply Chain/ADDOs, 4.5 32 AST Labs, 4.6 Facility AMS) & Annex II 28 Core Elements."},
    {"Framework": "WHO GLASS, AWaRe & Tricycle One Health", "Application": "Human/Animal/Crop/Environment stratification, >=60% WHO Access target tracking, LOINC/ATC traceability."},
    {"Framework": "Tanzania NAP-AMR 2023–2028 & MCC Governance", "Application": "Cross-ministerial fiscal reconciliation (MoH, PO-RALG, MLF, MoA, NEMC, NHIF, MSD/TMDA/TPRI) against national envelope."},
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
        "custom": {"value": 500.0, "source": "MCC / Committee-specified threshold"},
    },
    "model_params": {
        "inapp_sq": {"value": 0.48, "dist": "beta", "p1": 48.0, "p2": 52.0, "citation": "TZ RUM / Empirical AMS baseline (67.7% prescribing)"},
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
        "livestock_val_usd": {"value": 42000.0, "dist": "gamma", "p1": 16.0, "p2": 2625.0, "citation": "One Health herd/poultry productivity & trade spillover"},
        "equity_weight_rural": {"value": 1.25, "dist": "normal", "p1": 1.25, "p2": 0.10, "citation": "Distributional CEA rural/regional equity weight"},
        "env_effluent_spill_weight": {"value": 0.18, "dist": "beta", "p1": 18.0, "p2": 82.0, "citation": "Environmental water/soil & feed-residue AMR spillover factor"},
        "addo_oop_fail_tzs": {"value": 28500.0, "dist": "gamma", "p1": 16.0, "p2": 1781.25, "citation": "ADDO failed OTC repeat-visit out-of-pocket cost (Ch. 2.1)"},
    },
}

PKGS = {
    "Status Quo (No New Package)": (1.00, 0.0, 0.0, 0.00, 0.0, 0.0, 0.25, 0.22, 0.00, "Baseline (Ch. 2 Situational Analysis)", "Baseline"),
    "Hospital AMS Bundle (Sec. 4.6 & Annex IV)": (0.68, 8.5, 0.0, 0.00, 16500.0, 16.0, 0.25, 0.45, 0.20, "Sec. 4.3, 4.6, 5.2 & Annex IV (Audit/Feedback, 48-72h Time-Out, IV-to-Oral, AWaRe)", "Module A: Hospital AMS Bundle"),
    "Scaling AST & Rapid Diagnostics (Sec. 4.4–4.5)": (0.64, 13.2, 0.0, 0.00, 24000.0, 18.0, 0.55, 0.80, 0.32, "Sec. 4.4 & 4.5 (32 AST Labs Reagent Ring-Fence, SLMTA/SADCAS, Rapid Diagnostics)", "Module B: Scaling AST Diagnostics"),
    "IPC & Surgical Prophylaxis Stop-Orders (Annex IV)": (0.72, 6.8, 0.0, 0.00, 14000.0, 6.0, 0.35, 0.28, 0.09, "Sec. 4.6 & Annex IV (IPC Core + Automatic Stop Orders)", "Module A: Hospital AMS Bundle"),
    "Livestock Feed Ban & Withdrawal Policy (Sec. 4.2)": (0.81, 0.0, 3.4, 0.55, 19500.0, 5.0, 0.40, 0.32, 0.08, "Sec. 4.2, 4.3 & 5.1K (Feed Growth-Promoter Ban, Vet STGs, Withdrawal & Effluent Control)", "Module C: Livestock Feed & Residue Policy"),
    "Integrated One Health Full Guidelines (Sec. 4.1–4.6)": (0.52, 19.5, 3.4, 0.72, 38500.0, 24.0, 0.35, 0.85, 0.36, "All 6 Pillars (Sec. 4.1–4.6: Hospital AMS + AST Scale-Up + Feed/ADDO/Effluent Enforcement)", "All Modules (A + B + C)"),
}

RESEARCH_PROTOCOL_MATRIX = pd.DataFrame([
    {
        "Protocol Dimension": "Guideline Anchor",
        "Module A: Hospital-Level AMS Bundle": "Sec. 4.3, 4.6, 5.2 & Annex IV (Persuasive & Restrictive tools)",
        "Module B: Scaling AST & Rapid Diagnostics": "Sec. 4.4, 4.5 & Annex IV (Lab capacity, reagents & antibiograms)",
        "Module C: Livestock Feed & Residue Policy": "Sec. 4.2, 4.3 & 5.1K (Feed growth promoters, withdrawal periods, effluents)",
    },
    {
        "Protocol Dimension": "Population & Setting",
        "Module A: Hospital-Level AMS Bundle": "Inpatients in RRHs & District Hospitals (ICU, surgical & medical wards)",
        "Module B: Scaling AST & Rapid Diagnostics": "Suspected bacterial infections in RRHs/Districts & Vet Investigation Centers (VICs)",
        "Module C: Livestock Feed & Residue Policy": "Poultry/livestock farms (up to 90% self-treat), feed mills, ADDOs & water/soil systems",
    },
    {
        "Protocol Dimension": "Intervention Package",
        "Module A: Hospital-Level AMS Bundle": "MTC audit & feedback, 48–72h time-out, IV-to-oral switch, AWaRe Watch/Reserve restriction",
        "Module B: Scaling AST & Rapid Diagnostics": "Ring-fenced reagent supply, SLMTA/SADCAS accreditation, rapid POC tests, facility antibiograms",
        "Module C: Livestock Feed & Residue Policy": "Enforced ban on feed growth promoters, vet STGs, withdrawal training, farm/hospital effluent control",
    },
    {
        "Protocol Dimension": "Comparator",
        "Module A: Hospital-Level AMS Bundle": "Standard empirical prescribing without structured AMS review or formulary restriction",
        "Module B: Scaling AST & Rapid Diagnostics": "Empirical broad-spectrum therapy without culture/AST (status quo outside 32 AST labs)",
        "Module C: Livestock Feed & Residue Policy": "Unregulated OTC vet sales (92.3% ADDOs), missed withdrawal periods, untreated runoff",
    },
    {
        "Protocol Dimension": "Economic Evaluation Method",
        "Module A: Hospital-Level AMS Bundle": "Cost-Effectiveness Analysis (CEA) & Facility Budget Impact Analysis (BIA)",
        "Module B: Scaling AST & Rapid Diagnostics": "Cost-Utility Analysis (CUA) + STRIDES Diagnostic Value Framework",
        "Module C: Livestock Feed & Residue Policy": "Cross-Sectoral Cost-Benefit Analysis (CBA) + Multi-Criteria Decision Analysis (MCDA)",
    },
    {
        "Protocol Dimension": "Primary Outcomes",
        "Module A: Hospital-Level AMS Bundle": "Cost per STG-compliant prescription, Watch/Reserve DDD reduction, LOS & inpatient mortality",
        "Module B: Scaling AST & Rapid Diagnostics": "ICER (Cost/DALY averted), time to targeted therapy (STEDI Spectrum), broad-spectrum waste averted",
        "Module C: Livestock Feed & Residue Policy": "Net Monetary Benefit (NMB), avoided human AMR admissions, meat/egg residue & water E. coli rates",
    },
])
DEFAULT_ABC_ITEMS = [
    ("1. Governance & Coordination", "National MCC & AMS TWG oversight; Hospital MTC standing agenda (Sec. 5.1, 5.2)", "Committee sitting allowances, annual AMU audit compilation (Sec. 6)", 4, 3_500_000.0, "PMO-One Health / MoH / MLF", "Module A+B+C"),
    ("2. Clinical & AMS Personnel Time", "Multidisciplinary AMS team ward rounds, 48–72h time-outs, audit & feedback (Sec. 5.1 B–D)", "Dedicated % FTE salary equivalent (Prescriber, Pharmacist, Nurse, Microbiologist)", 12, 2_800_000.0, "MoH / PO-RALG (Hospital HR)", "Module A: Hospital AMS Bundle"),
    ("3. Diagnostics & Lab Capacity", "Culture, AST discs, antibiogram updates, residue testing, SLMTA/SADCAS (Sec. 4.5)", "Culture media, AST reagents, rapid POC kits, EQA fees & equipment maintenance", 12, 4_200_000.0, "Hospital Lab / MSD / NHLQATC / CVL", "Module B: Scaling AST Diagnostics"),
    ("4. Medicines & Supply Chain", "Shifting Watch/Reserve to Access (AWaRe); digital AMU tracking database (Sec. 4.3–4.4)", "Net drug procurement adjustment + TMDA/TPRI/MSD supply-chain tracking IT", 1, 9_500_000.0, "MSD / TMDA / TPRI / NHIF", "Module A+B"),
    ("5. Education & Behavioral Tools", "Induction/CPD training, printing STG/NEMLIT, standardized prescription charts (Sec. 5.2 Step 8)", "Staff workshops, e-learning, printed STG/NEMLIT, ward posters & stop-order forms", 2, 3_200_000.0, "Hospital / Councils (MCT, PC, VCT)", "Module A: Hospital AMS Bundle"),
    ("6. Veterinary, Farm & Environment", "Feed growth-promoter ban enforcement, farm biosecurity, withdrawal & effluent control (Sec. 4.2)", "Vet inspections, feed reformulation/probiotics, farmer extension, waste/effluent treatment", 4, 5_600_000.0, "MLF / MoA / NEMC / Producers", "Module C: Livestock Feed & Residue Policy"),
]

ANNEX_II_INDICATORS = [
    ("1", "Leadership Commitment", "AMS identified as a formal priority in facility management KPIs with allocated resources"),
    ("2", "Leadership Commitment", "Health-care facility AMS action plan endorsed with measurable accountability"),
    ("3", "Leadership Commitment", "Dedicated, sustainable budgeted financial support for AMS (salary, training, IT)"),
    ("4", "Accountability", "Multidisciplinary AMS leadership committee in place with clear Terms of Reference"),
    ("5", "Accountability", "Dedicated AMS leader/champion identified for the health-care facility"),
    ("6", "Accountability", "Multidisciplinary AMS team (clinician, pharmacist, nurse, microbiologist) operational"),
    ("7", "Accountability", "Other health professionals (ICU, surgery, internal medicine, IT) involved in AMS"),
    ("8", "Accountability", "Clearly defined collaboration between AMS and IPC programmes"),
    ("9a", "AMS Actions", "Regular descriptive activity reports on AMS implementation produced"),
    ("9b", "AMS Actions", "Regular outcome/impact reports with short- and long-term targets disseminated"),
    ("10", "AMS Actions", "Up-to-date Standard Treatment Guidelines (STG/NEMLIT) available at point of care"),
    ("11", "AMS Actions", "Regular AMS team review/audit of specified antibiotic therapy or wards"),
    ("12", "AMS Actions", "Advice/feedback from AMS team easily accessible to all prescribers"),
    ("13", "AMS Actions", "AMS team conducts regular ward rounds and bedside interventions"),
    ("14a", "AMS Actions", "Facility formulary with approved antibiotics aligned to WHO AWaRe/NEMLIT"),
    ("14b", "AMS Actions", "Facility formulary enforces pre-authorization for Watch & Reserve antibiotics"),
    ("15", "AMS Actions", "Timely, quality-assured laboratory (AST) & imaging services accessible"),
    ("16", "AMS Actions", "Facility access to IT services to track antibiotic consumption (AMC)"),
    ("17a", "AMS Actions", "Standardized facility prescription charts and medical records in use"),
    ("17b", "AMS Actions", "Written policy requiring documented indication, dose, route, and review date"),
    ("18", "Education & Training", "Basic induction training in optimal antibiotic use for new clinical staff"),
    ("19", "Education & Training", "Continued professional development (CPD) training on infection management"),
    ("20", "Education & Training", "Initial and regular specialized training for the AMS team"),
    ("21", "Monitoring & Surveillance", "Monitoring appropriateness of antibiotic use via audits or Point Prevalence Surveys (PPS)"),
    ("22", "Monitoring & Surveillance", "Monitoring quantity and types of antibiotics purchased/prescribed/dispensed"),
    ("23", "Monitoring & Surveillance", "Monitoring antibiotic susceptibility and resistance rates for priority bacteria (GLASS)"),
    ("24", "Monitoring & Surveillance", "Monitoring compliance with specific AMS interventions (e.g., 48–72h time-out)"),
    ("25–28", "Reporting & Feedback", "Regular sharing of AMU/resistance findings with prescribers & updated facility antibiogram"),
]

SEED_FACS = [
    ("Muhimbili National Hospital (MNH)", "Dar es Salaam", "National", 35000, 4000, 6300, 4900, 285000, 1250000, 48.0, 0, "Approved"),
    ("Benjamin Mkapa Hospital (BMH)", "Dodoma", "Zonal", 26000, 5500, 4680, 3510, 275000, 1200000, 50.0, 1, "Approved"),
    ("Dodoma Regional Referral Hospital", "Dodoma", "Regional Referral", 18000, 6000, 3240, 2340, 262200, 1131600, 52.0, 1, "Approved"),
    ("Bugando Medical Centre (BMC)", "Mwanza", "Zonal", 28000, 5000, 5040, 3780, 270000, 1180000, 50.0, 1, "Draft"),
    ("Kilimanjaro Christian Medical Centre (KCMC)", "Kilimanjaro", "Zonal", 24000, 4500, 4320, 3120, 265000, 1150000, 54.0, 1, "Draft"),
    ("Mbeya Zonal Referral Hospital (MZRH)", "Mbeya", "Zonal", 23000, 5200, 4140, 2990, 265000, 1150000, 51.0, 1, "Draft"),
    ("Amana Regional Referral Hospital", "Dar es Salaam", "Regional Referral", 21000, 2500, 3780, 2835, 268000, 1160000, 49.0, 0, "Draft"),
    ("Mount Meru Regional Referral Hospital", "Arusha", "Regional Referral", 19000, 7500, 3420, 2470, 265000, 114500, 52.0, 1, "Draft"),
    ("Morogoro Regional Referral Hospital", "Morogoro", "Regional Referral", 19500, 6200, 3510, 2535, 262000, 1135000, 51.0, 1, "Draft"),
    ("Sekou-Toure Regional Referral Hospital", "Mwanza", "Regional Referral", 19000, 5800, 3420, 2470, 262000, 1130000, 51.0, 1, "Draft"),
]

SEED_FACS = [
    ("Muhimbili National Hospital (MNH)", "Dar es Salaam", "National", 35000, 4000, 6300, 4900, 285000, 1250000, 48.0, 0, "Approved"),
    ("Muhimbili National Hospital - Mloganzila", "Dar es Salaam", "National", 24000, 3500, 4320, 3240, 280000, 1220000, 49.0, 0, "Approved"),
    ("Benjamin Mkapa Hospital (BMH)", "Dodoma", "Zonal", 26000, 5500, 4680, 3510, 275000, 1200000, 50.0, 1, "Approved"),
    ("Bugando Medical Centre (BMC)", "Mwanza", "Zonal", 28000, 5000, 5040, 3780, 270000, 1180000, 50.0, 1, "Approved"),
    ("Kilimanjaro Christian Medical Centre (KCMC)", "Kilimanjaro", "Zonal", 24000, 4500, 4320, 3120, 265000, 1150000, 54.0, 1, "Approved"),
    ("Mbeya Zonal Referral Hospital (MZRH)", "Mbeya", "Zonal", 23000, 5200, 4140, 2990, 265000, 1150000, 51.0, 1, "Approved"),
    ("Mtwara Zonal Referral Hospital", "Mtwara", "Zonal", 18500, 5400, 3330, 2405, 260000, 1125000, 52.0, 1, "Draft"),
    ("Chato Zonal Referral Hospital", "Geita", "Zonal", 18000, 6200, 3240, 2340, 260000, 1120000, 53.0, 1, "Draft"),
    ("Dodoma Regional Referral Hospital", "Dodoma", "Regional Referral", 18000, 6000, 3240, 2340, 262200, 1131600, 52.0, 1, "Approved"),
    ("Amana Regional Referral Hospital", "Dar es Salaam", "Regional Referral", 21000, 2500, 3780, 2835, 268000, 1160000, 49.0, 0, "Approved"),
    ("Mwananyamala Regional Referral Hospital", "Dar es Salaam", "Regional Referral", 20500, 2400, 3690, 2768, 268000, 1160000, 49.0, 0, "Draft"),
    ("Temeke Regional Referral Hospital", "Dar es Salaam", "Regional Referral", 21500, 2600, 3870, 2902, 268000, 1160000, 49.0, 0, "Draft"),
    ("Mount Meru Regional Referral Hospital", "Arusha", "Regional Referral", 19000, 7500, 3420, 2470, 265000, 1145000, 52.0, 1, "Draft"),
    ("Morogoro Regional Referral Hospital", "Morogoro", "Regional Referral", 19500, 6200, 3510, 2535, 262000, 1135000, 51.0, 1, "Draft"),
    ("Sekou-Toure Regional Referral Hospital", "Mwanza", "Regional Referral", 19000, 5800, 3420, 2470, 262000, 1130000, 51.0, 1, "Draft"),
    ("Tanga Regional Referral Hospital (Bombo)", "Tanga", "Regional Referral", 18500, 5600, 3330, 2405, 262000, 1130000, 52.0, 1, "Draft"),
    ("Mawenzi Regional Referral Hospital", "Kilimanjaro", "Regional Referral", 17500, 4800, 3150, 2275, 262000, 1130000, 53.0, 1, "Draft"),
    ("Tumbi Regional Referral Hospital", "Pwani", "Regional Referral", 17500, 5900, 3150, 2275, 262000, 1130000, 52.0, 1, "Draft"),
    ("Iringa Regional Referral Hospital", "Iringa", "Regional Referral", 17000, 5400, 3060, 2210, 260000, 1120000, 53.0, 1, "Draft"),
    ("Songea Regional Referral Hospital", "Ruvuma", "Regional Referral", 16500, 5800, 2970, 2145, 260000, 1120000, 53.0, 1, "Draft"),
    ("Ligula Regional Referral Hospital", "Mtwara", "Regional Referral", 16500, 5200, 2970, 2145, 260000, 1120000, 53.0, 1, "Draft"),
    ("Sokoine Regional Referral Hospital", "Lindi", "Regional Referral", 15500, 5000, 2790, 2015, 258000, 1115000, 54.0, 1, "Draft"),
    ("Kitete Regional Referral Hospital", "Tabora", "Regional Referral", 18000, 7200, 3240, 2340, 260000, 1120000, 53.0, 1, "Draft"),
    ("Shinyanga Regional Referral Hospital", "Shinyanga", "Regional Referral", 17500, 7400, 3150, 2275, 260000, 1120000, 53.0, 1, "Draft"),
    ("Singida Regional Referral Hospital", "Singida", "Regional Referral", 16500, 6800, 2970, 2145, 258000, 1115000, 54.0, 1, "Draft"),
    ("Musoma Regional Referral Hospital", "Mara", "Regional Referral", 17500, 6500, 3150, 2275, 260000, 1120000, 53.0, 1, "Draft"),
    ("Bukoba Regional Referral Hospital", "Kagera", "Regional Referral", 18000, 6100, 3240, 2340, 260000, 1120000, 53.0, 1, "Draft"),
    ("Maweni Regional Referral Hospital", "Kigoma", "Regional Referral", 17500, 5700, 3150, 2275, 260000, 1120000, 54.0, 1, "Draft"),
    ("Sumbawanga Regional Referral Hospital", "Rukwa", "Regional Referral", 16000, 6300, 2880, 2080, 258000, 1115000, 54.0, 1, "Draft"),
    ("Manyara Regional Referral Hospital", "Manyara", "Regional Referral", 16000, 7100, 2880, 2080, 258000, 1115000, 54.0, 1, "Draft"),
    ("Geita Regional Referral Hospital", "Geita", "Regional Referral", 17500, 6400, 3150, 2275, 260000, 1120000, 53.0, 1, "Draft"),
    ("Simiyu Regional Referral Hospital (Bariadi)", "Simiyu", "Regional Referral", 16500, 6900, 2970, 2145, 258000, 1115000, 54.0, 1, "Draft"),
    ("Njombe Regional Referral Hospital", "Njombe", "Regional Referral", 15500, 5100, 2790, 2015, 258000, 1115000, 54.0, 1, "Draft"),
    ("Katavi Regional Referral Hospital (Mpanda)", "Katavi", "Regional Referral", 15000, 5900, 2700, 1950, 258000, 1110000, 55.0, 1, "Draft"),
    ("Songwe Regional Referral Hospital (Vwawa)", "Songwe", "Regional Referral", 15500, 5600, 2790, 2015, 258000, 1115000, 54.0, 1, "Draft"),
]


TZ_ANTIBIOTIC_CATALOG = [
    # --- ACCESS (Tanzania STG / NEMLIT) ---
    ("Amoxicillin", "Access", 14000.0, 5.0, "PO 500mg TDS x 5d (STG primary care)"),
    ("Amoxicillin-Clavulanate", "Access", 45000.0, 7.0, "PO/IV 625mg-1.2g TDS x 7d"),
    ("Ampicillin", "Access", 24000.0, 7.0, "IV 1-2g QDS x 7d (neonatal/sepsis)"),
    ("Ampicillin-Cloxacillin", "Access", 21000.0, 7.0, "PO/IV 500mg QDS x 7d (common TZ combo)"),
    ("Benzathine benzylpenicillin", "Access", 18000.0, 1.0, "IM 1.2-2.4 MU stat (syphilis/rheumatic fever)"),
    ("Benzylpenicillin (Penicillin G)", "Access", 26000.0, 7.0, "IV 1.2-2.4g QDS x 7d"),
    ("Phenoxymethylpenicillin (Penicillin V)", "Access", 12000.0, 7.0, "PO 500mg QDS x 7d (pharyngitis)"),
    ("Cloxacillin", "Access", 20000.0, 7.0, "PO/IV 500mg QDS x 7d (MSSA/skin)"),
    ("Flucloxacillin", "Access", 24000.0, 7.0, "PO/IV 500mg QDS x 7d (staphylococcal skin/soft tissue)"),
    ("Oxacillin", "Access", 22000.0, 7.0, "IV 1-2g QDS x 7d"),
    ("Cefalexin", "Access", 25000.0, 7.0, "PO 500mg TDS x 7d"),
    ("Cefadroxil", "Access", 26000.0, 7.0, "PO 500mg BD x 7d"),
    ("Cefazolin", "Access", 38000.0, 2.0, "IV surgical prophylaxis / skin"),
    ("Metronidazole", "Access", 15000.0, 7.0, "PO/IV 400-500mg TDS x 7d (anaerobic)"),
    ("Tinidazole", "Access", 16000.0, 3.0, "PO 2g OD x 3d (protozoal/anaerobic)"),
    ("Gentamicin", "Access", 16000.0, 5.0, "IV/IM 5-7mg/kg OD x 5d"),
    ("Amikacin", "Access", 65000.0, 7.0, "IV/IM 15mg/kg OD x 7d (ESBL/aminoglycoside)"),
    ("Kanamycin", "Access", 40000.0, 7.0, "IM (legacy / One Health reference)"),
    ("Doxycycline", "Access", 13000.0, 7.0, "PO 100mg BD x 7d (atypicals/STI)"),
    ("Tetracycline", "Access", 15000.0, 7.0, "PO / Veterinary feed & poultry reference"),
    ("Oxytetracycline", "Access", 14000.0, 7.0, "IM/PO (One Health / livestock STG)"),
    ("Clindamycin", "Access", 36000.0, 7.0, "PO/IV 300-600mg TDS x 7d (anaerobic/bone)"),
    ("Nitrofurantoin", "Access", 14000.0, 5.0, "PO 100mg BD x 5d (uncomplicated UTI)"),
    ("Trimethoprim-Sulfamethoxazole (TMP-SMX)", "Access", 12000.0, 5.0, "PO 960mg BD x 5d"),
    ("Chloramphenicol", "Access", 22000.0, 7.0, "PO/IV (restricted legacy STG use)"),
    ("Spectinomycin", "Access", 35000.0, 1.0, "IM 2g stat (gonococcal alternative)"),
    # --- WATCH (Tanzania STG / NEMLIT) ---
    ("Ceftriaxone", "Watch", 32000.0, 7.0, "IV 1-2g OD/BD x 7d (MSD/BoT ref)"),
    ("Cefotaxime", "Watch", 42000.0, 7.0, "IV 1-2g TDS x 7d"),
    ("Ceftazidime", "Watch", 95000.0, 7.0, "IV 1-2g TDS x 7d (Pseudomonas)"),
    ("Cefixime", "Watch", 28000.0, 5.0, "PO 400mg OD/BD x 5d (enteric/STI)"),
    ("Cefpodoxime", "Watch", 34000.0, 5.0, "PO 200mg BD x 5d"),
    ("Cefuroxime", "Watch", 48000.0, 7.0, "PO/IV 500mg-1.5g BD/TDS x 7d"),
    ("Ciprofloxacin", "Watch", 18000.0, 7.0, "PO/IV 500mg-400mg BD x 7d"),
    ("Levofloxacin", "Watch", 44000.0, 7.0, "PO/IV 500-750mg OD x 7d"),
    ("Moxifloxacin", "Watch", 58000.0, 7.0, "PO/IV 400mg OD x 7d"),
    ("Ofloxacin", "Watch", 22000.0, 7.0, "PO 400mg BD x 7d"),
    ("Norfloxacin", "Watch", 16000.0, 5.0, "PO 400mg BD x 5d (UTI)"),
    ("Nalidixic acid", "Watch", 15000.0, 5.0, "PO (legacy enteric reference)"),
    ("Azithromycin", "Watch", 24000.0, 5.0, "PO 500mg OD x 3-5d"),
    ("Erythromycin", "Watch", 19000.0, 7.0, "PO 500mg QDS x 7d"),
    ("Clarithromycin", "Watch", 38000.0, 7.0, "PO 500mg BD x 7d"),
    ("Vancomycin", "Watch", 320000.0, 10.0, "IV 1g BD x 10d (MRSA)"),
    ("Teicoplanin", "Watch", 340000.0, 10.0, "IV 400mg OD x 10d (MRSA alternative)"),
    ("Piperacillin-Tazobactam", "Watch", 290000.0, 7.0, "IV 4.5g TDS x 7d (nosocomial)"),
    ("Ertapenem", "Watch", 390000.0, 7.0, "IV 1g OD x 7d (ESBL outpatient/ward)"),
    ("Rifampicin", "Watch", 25000.0, 14.0, "PO 600mg OD (prosthetic/TB combo)"),
    # --- RESERVE (Tanzania STG / NEMLIT Tertiary Level) ---
    ("Meropenem", "Reserve", 480000.0, 10.0, "IV 1g TDS x 10d (Reserve)"),
    ("Imipenem-Cilastatin", "Reserve", 460000.0, 10.0, "IV 500mg QDS x 10d (Reserve)"),
    ("Colistin (Colistimethate)", "Reserve", 620000.0, 10.0, "IV MDR Gram-negative (Reserve)"),
    ("Polymyxin B", "Reserve", 590000.0, 10.0, "IV MDR Gram-negative (Reserve)"),
    ("Linezolid", "Reserve", 540000.0, 10.0, "PO/IV 600mg BD x 10d (Reserve)"),
    ("Tigecycline", "Reserve", 680000.0, 10.0, "IV MDR salvage (Reserve)"),
    ("Fosfomycin (IV)", "Reserve", 510000.0, 7.0, "IV MDR Gram-negative (Reserve)"),
    ("Ceftazidime-Avibactam", "Reserve", 750000.0, 10.0, "IV CRE / KPC-OXA48 salvage (Reserve)"),
    ("Ceftolozane-Tazobactam", "Reserve", 720000.0, 10.0, "IV MDR Pseudomonas salvage (Reserve)"),
    ("Daptomycin", "Reserve", 640000.0, 10.0, "IV VRE / MRSA bacteremia (Reserve)"),
    ("Aztreonam", "Reserve", 430000.0, 7.0, "IV MBL / beta-lactam allergy (Reserve)"),
]

TZ_PATHOGEN_CATALOG = [
    "Escherichia coli",
    "Klebsiella pneumoniae",
    "Staphylococcus aureus",
    "Streptococcus pneumoniae",
    "Acinetobacter baumannii",
    "Pseudomonas aeruginosa",
    "Salmonella enterica (Non-typhoidal)",
    "Salmonella Typhi",
    "Shigella spp.",
    "Neisseria gonorrhoeae",
    "Enterococcus faecalis",
    "Enterococcus faecium",
    "Enterobacter cloacae",
    "Proteus mirabilis",
    "Citrobacter freundii",
    "Serratia marcescens",
    "Morganella morganii",
    "Haemophilus influenzae",
    "Neisseria meningitidis",
    "Vibrio cholerae",
    "Campylobacter jejuni",
    "Mycobacterium tuberculosis",
    "Candida albicans",
    "Candida auris",
]

SEED_SIR = []
for idx, (fname, reg, tier, pop, herd, susc, res, cs, cr, acc, is_rural, st_val) in enumerate(SEED_FACS):
    tier_shift = 12 if tier == "National" else (6 if tier == "Zonal" else 0)
    r_mod = (idx % 7) * 3 + tier_shift
    SEED_SIR.extend([
        (fname, "Escherichia coli", "Amoxicillin-Clavulanate", "Access", 135 - r_mod, 15, 90 + r_mod, 45000.0, 7.0, "Human", "Approved"),
        (fname, "Escherichia coli", "Ceftriaxone", "Watch", 125 - r_mod, 16, 119 + r_mod, 32000.0, 7.0, "Human", "Approved"),
        (fname, "Klebsiella pneumoniae", "Ceftriaxone", "Watch", 108 - r_mod, 14, 138 + r_mod, 32000.0, 8.0, "Human", "Approved"),
        (fname, "Klebsiella pneumoniae", "Gentamicin", "Access", 118 - r_mod, 12, 90 + r_mod, 16000.0, 6.0, "Human", "Approved"),
        (fname, "Staphylococcus aureus", "Cloxacillin", "Access", 160 - r_mod, 10, 70 + r_mod, 20000.0, 7.0, "Human", "Approved"),
        (fname, "Escherichia coli (Poultry/Livestock)", "Oxytetracycline", "Access", 68 - (idx % 5) * 2, 18, 134 + (idx % 5) * 2, 14000.0, 5.0, "Animal", "Approved"),
        (fname, "Escherichia coli (Hospital Effluent)", "Ceftriaxone", "Watch", 56 - (idx % 5) * 2, 14, 90 + (idx % 5) * 2, 32000.0, 7.0, "Environment", "Approved"),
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
def normalize_facility_name(raw_fac: str, fallback_fac: str, all_facs: list[str]) -> str:
    txt = str(raw_fac or "").strip()
    if not txt or txt.lower() in {"nan", "none", "null"}:
        return fallback_fac
    low = txt.lower()
    for f in all_facs:
        if low == f.lower() or f"({low})" in f.lower() or low in f.lower():
            return f
    return fallback_fac

def init_db(db_path: str):
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS facs(name TEXT PRIMARY KEY, reg TEXT, tier TEXT, pop REAL, herd REAL, susc REAL, res REAL, cs REAL, cr REAL, acc REAL, is_rural INTEGER DEFAULT 1, status TEXT DEFAULT 'Draft')")
    cur.execute("CREATE TABLE IF NOT EXISTS sir_data(id INTEGER PRIMARY KEY AUTOINCREMENT, fac TEXT, bug TEXT, drug TEXT, aware TEXT, s_cnt REAL, i_cnt REAL, r_cnt REAL, cost_tzs REAL, los_days REAL, sector TEXT, status TEXT DEFAULT 'Draft')")
    cur.execute("CREATE TABLE IF NOT EXISTS sir_data(id INTEGER PRIMARY KEY AUTOINCREMENT, fac TEXT, bug TEXT, drug TEXT, aware TEXT, s_cnt REAL, i_cnt REAL, r_cnt REAL, cost_tzs REAL, los_days REAL, sector TEXT, status TEXT DEFAULT 'Draft')")
    existing_cols = {r[1] for r in cur.execute("PRAGMA table_info(sir_data)").fetchall()}
    for col_name, col_def in [
        ("aware", "TEXT DEFAULT 'Access'"),
        ("s_cnt", "REAL DEFAULT 0"),
        ("i_cnt", "REAL DEFAULT 0"),
        ("r_cnt", "REAL DEFAULT 0"),
        ("cost_tzs", "REAL DEFAULT 0"),
        ("los_days", "REAL DEFAULT 7.0"),
        ("sector", "TEXT DEFAULT 'Human'"),
        ("status", "TEXT DEFAULT 'Draft'"),
    ]:
        if col_name not in existing_cols:
            cur.execute(f"ALTER TABLE sir_data ADD COLUMN {col_name} {col_def}")

    cur.execute("CREATE TABLE IF NOT EXISTS drug_costs(drug TEXT PRIMARY KEY, aware TEXT, course_cost_tzs REAL, duration_days REAL, source_note TEXT, updated_at TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS ministry_config(key TEXT PRIMARY KEY, val_text TEXT, updated_at TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS donor_config(id INTEGER PRIMARY KEY AUTOINCREMENT, donor_name TEXT, commitment_tzs REAL, focus_area TEXT, active INTEGER DEFAULT 1, updated_at TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS params_registry(key TEXT PRIMARY KEY, value REAL, dist TEXT, p1 REAL, p2 REAL, citation TEXT, updated_at TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS audit_log(id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, user TEXT, action TEXT, details TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS auth_users(username TEXT PRIMARY KEY, hash TEXT NOT NULL, name TEXT NOT NULL, org TEXT NOT NULL, role TEXT NOT NULL, fac TEXT NOT NULL, updated_at TEXT NOT NULL)")
    cur.execute("CREATE TABLE IF NOT EXISTS abc_costing(id INTEGER PRIMARY KEY AUTOINCREMENT, category TEXT, guideline_ref TEXT, resource_item TEXT, annual_units REAL, unit_cost_tzs REAL, budget_holder TEXT, target_module TEXT, updated_at TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS annex2_readiness(fac TEXT, indicator_id TEXT, domain TEXT, indicator_text TEXT, status TEXT, updated_at TEXT, PRIMARY KEY(fac, indicator_id))")

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if cur.execute("SELECT COUNT(*) FROM facs").fetchone()[0] == 0:
        cur.executemany("INSERT OR IGNORE INTO facs VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", SEED_FACS)
    seeded = {r[0] for r in cur.execute("SELECT DISTINCT fac FROM sir_data").fetchall()}
    missing = [r for r in SEED_SIR if r[0] not in seeded]
    if missing:
        cur.executemany("INSERT INTO sir_data(fac,bug,drug,aware,s_cnt,i_cnt,r_cnt,cost_tzs,los_days,sector,status) VALUES(?,?,?,?,?,?,?,?,?,?,?)", missing)
    cur.executemany("INSERT OR IGNORE INTO drug_costs VALUES(?,?,?,?,?,?)", [(d, a, c, dy, s, ts_now) for d, a, c, dy, s in TZ_ANTIBIOTIC_CATALOG])

    if cur.execute("SELECT COUNT(*) FROM ministry_config").fetchone()[0] == 0:
        cur.executemany("INSERT OR IGNORE INTO ministry_config(key,val_text,updated_at) VALUES(?,?,?)", [
            ("nap_amr_envelope_tzs", str(DEFAULT_NAP_AMR_ENVELOPE_TZS), now),
            ("fx_tzs_per_usd", str(DEFAULT_PARAMS_CFG["meta"]["default_fx_tzs_per_usd"]), now),
            ("moh_share_pct", "45", now),
            ("nhif_share_pct", "20", now),
            ("mlf_moa_nemc_share_pct", "20", now),
            ("oop_share_pct", "15", now),
            ("policy_note", "Tanzania NAP-AMR & 2020 AMS Guidelines One Health cross-ministerial priority budget.", now),
        ])
    if cur.execute("SELECT COUNT(*) FROM params_registry").fetchone()[0] == 0:
        cur.executemany("INSERT OR IGNORE INTO params_registry VALUES(?,?,?,?,?,?,?)", [
            (k, float(m["value"]), m["dist"], float(m["p1"]), float(m["p2"]), m["citation"], now)
            for k, m in DEFAULT_PARAMS_CFG["model_params"].items()
        ])
    if cur.execute("SELECT COUNT(*) FROM auth_users").fetchone()[0] == 0:
        seed_starter_auth_users(cur, overwrite=False)
    if cur.execute("SELECT COUNT(*) FROM abc_costing").fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO abc_costing(category,guideline_ref,resource_item,annual_units,unit_cost_tzs,budget_holder,target_module,updated_at) VALUES(?,?,?,?,?,?,?,?)",
            [(cat, ref, item, u, uc, bh, tm, now) for cat, ref, item, u, uc, bh, tm in DEFAULT_ABC_ITEMS],
        )
    if cur.execute("SELECT COUNT(*) FROM annex2_readiness").fetchone()[0] == 0:
        for fac_row in SEED_FACS:
            fname = fac_row[0]
            default_st = "Implemented" if fac_row[11] == "Approved" else "Partial"
            for ind_id, dom, txt in ANNEX_II_INDICATORS:
                st_val = default_st if ind_id in {"1", "4", "5", "10", "14a", "15", "22"} else "Planned"
                cur.execute(
                    "INSERT OR IGNORE INTO annex2_readiness(fac,indicator_id,domain,indicator_text,status,updated_at) VALUES(?,?,?,?,?,?)",
                    (fname, ind_id, dom, txt, st_val, now),
                )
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
    abc_ver = cur.execute("SELECT COALESCE(MAX(updated_at), ''), COALESCE(SUM(annual_units * unit_cost_tzs), 0) FROM abc_costing").fetchone()
    a2_ver = cur.execute("SELECT COALESCE(MAX(updated_at), ''), COUNT(*) FROM annex2_readiness WHERE status='Implemented'").fetchone()
    conn.close()
    return f"{p_ver}|{s_ver}|{d_ver}|{m_ver}|{don_ver}|{abc_ver}|{a2_ver}"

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
def compute_amr_decision_tree(sir_df: pd.DataFrame, drug_costs_df: pd.DataFrame, p_cfg: dict, fx: float, uplift: float, ast_cov: float, conc_boost: float, stockout_prob: float = 0.15, compliance_mult: float = 0.85, persp: str = "Societal (One Health)", care_setting: str = "Inpatient (IPD)"):
    fx = max(1.0, float(fx))
    is_opd = (care_setting == "Outpatient (OPD) & ADDO")
    is_combined = (care_setting == "Combined IPD + OPD")

    # OPD relies more on syndromic STGs/rapid tests than full inpatient blood cultures
    ast_scale = 0.35 if is_opd else (0.55 if is_combined else 1.0)
    effective_ast_cov = float(np.clip(ast_cov * ast_scale * (1.0 - stockout_prob), 0.03, 0.98))

    has_live_sir = not sir_df.empty
    if not has_live_sir:
        p_s, p_i, p_r = 0.40, 0.15, 0.45
        tot_s = tot_i = tot_r = 0.0
        avg_drug_tzs = (22000.0 if is_opd else 65000.0) * uplift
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
        if is_opd:
            avg_drug_tzs *= 0.45
        elif is_combined:
            avg_drug_tzs *= 0.65
        tot_isolates = int(tot_s + tot_i + tot_r)
        aware_grp = df.assign(n=weights).groupby("aware")["n"].sum()
        tot_a = max(1.0, float(aware_grp.sum()))
        aware_shares = {k: round(float(aware_grp.get(k, 0.0)) / tot_a * 100.0, 1) for k in ["Access", "Watch", "Reserve"]}

    p_concordant_r = float(np.clip(0.32 + 0.45 * effective_ast_cov + conc_boost * 0.5, 0.25, 0.92))
    p_discordant_r = 1.0 - p_concordant_r
    p_escalate_reserve = float(np.clip(p_r * (0.45 + 0.35 * effective_ast_cov), 0.05, 0.85))

    cfr_mult = 0.08 if is_opd else (0.28 if is_combined else 1.0)
    cfr_base = float(p_cfg["cfr_base"]["value"]) * cfr_mult
    cfr_i_pen = float(p_cfg["cfr_intermediate_add"]["value"]) * cfr_mult
    cfr_r_pen = float(p_cfg["cfr_inapp_add"]["value"]) * cfr_mult

    cfr_s = max(0.001, cfr_base * 0.65)
    cfr_i = min(0.95, cfr_base + cfr_i_pen * (1.0 - 0.5 * effective_ast_cov))
    cfr_r_conc = min(0.95, cfr_base + cfr_r_pen * 0.45)
    cfr_r_disc = min(0.95, cfr_base + cfr_r_pen * 1.15)
    cfr_r = p_concordant_r * cfr_r_conc + p_discordant_r * cfr_r_disc

    addo_fail_prob = float(np.clip((0.90 if is_opd else 0.75) * (1.15 - compliance_mult), 0.05, 0.80))
    addo_oop_usd = ((float(p_cfg["addo_oop_fail_tzs"]["value"]) * uplift) / fx) * addo_fail_prob if persp == "Societal (One Health)" else 0.0

    ast_fee_usd = (18000.0 * uplift) / fx * effective_ast_cov
    opd_visit_usd = (15000.0 * uplift) / fx if (is_opd or is_combined) else 0.0
    hosp_esc_usd = (140.0 * uplift) if is_opd else (260.0 * uplift)

    if is_opd:
        cost_s_usd = avg_drug_tzs / fx + opd_visit_usd + ast_fee_usd + addo_oop_usd * 0.40
        cost_i_usd = (avg_drug_tzs * 1.45) / fx + opd_visit_usd * 1.5 + ast_fee_usd + addo_oop_usd * 0.80
        cost_r_conc_usd = (avg_drug_tzs * 2.1) / fx + opd_visit_usd * 2.0 + ast_fee_usd + addo_oop_usd
        cost_r_disc_usd = (avg_drug_tzs * 3.0) / fx + opd_visit_usd * 2.5 + hosp_esc_usd * 0.12 + addo_oop_usd * 1.6
    else:
        cost_s_usd = avg_drug_tzs / fx + ast_fee_usd + addo_oop_usd * 0.25
        cost_i_usd = (avg_drug_tzs * 1.75) / fx + ast_fee_usd + addo_oop_usd * 0.65
        cost_r_conc_usd = (avg_drug_tzs * 3.1) / fx + ast_fee_usd + (85.0 * uplift) + addo_oop_usd
        cost_r_disc_usd = (avg_drug_tzs * 4.4) / fx + hosp_esc_usd + addo_oop_usd * 1.5

    cost_r = p_concordant_r * cost_r_conc_usd + p_discordant_r * cost_r_disc_usd
    expected_cfr = p_s * cfr_s + p_i * cfr_i + p_r * cfr_r
    expected_cost_usd = p_s * cost_s_usd + p_i * cost_i_usd + p_r * cost_r

    if is_opd:
        # 12% of discordant OPD resistant failures require inpatient admission (~6.5 days)
        expected_los = p_r * p_discordant_r * 0.12 * 6.5
    elif is_combined:
        ipd_los = p_s * 5.2 + p_i * 7.8 + p_r * (p_concordant_r * 10.5 + p_discordant_r * 15.8)
        opd_los = p_r * p_discordant_r * 0.12 * 6.5
        expected_los = 0.22 * ipd_los + 0.78 * opd_los
    else:
        expected_los = p_s * 5.2 + p_i * 7.8 + p_r * (p_concordant_r * 10.5 + p_discordant_r * 15.8)

    return {
        "has_live_sir": has_live_sir,
        "total_isolates": tot_isolates,
        "tot_s": int(tot_s), "tot_i": int(tot_i), "tot_r": int(tot_r),
        "p_s": p_s, "p_i": p_i, "p_r": p_r,
        "ast_cov": effective_ast_cov,
        "raw_ast_cov": ast_cov,
        "stockout_prob": stockout_prob,
        "addo_oop_usd": addo_oop_usd,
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


def rank_drug_burdens(sir_df: pd.DataFrame, drug_costs_df: pd.DataFrame, p_cfg: dict, fx: float, uplift: float, ast_cov: float, conc_boost: float, stockout_prob: float, compliance_mult: float, persp: str, pop: float, curr: str) -> pd.DataFrame:
    if sir_df.empty:
        return pd.DataFrame()
    tot_scope_isolates = max(1.0, float((sir_df["s_cnt"] + sir_df["i_cnt"] + sir_df["r_cnt"]).sum()))
    rows = []
    for (drug_name, bug_name, aware_grp), grp in sir_df.groupby(["drug", "bug", "aware"]):
        sub_dt = compute_amr_decision_tree(grp, drug_costs_df, p_cfg, fx, uplift, ast_cov, conc_boost, stockout_prob, compliance_mult, persp)
        share_of_cases = sub_dt["total_isolates"] / tot_scope_isolates
        excess_per_r_usd = max(0.0, sub_dt["cost_r_usd"] - sub_dt["cost_s_usd"])
        est_annual_r_cases = pop * 0.30 * share_of_cases * sub_dt["p_r"]
        annual_burden_usd = est_annual_r_cases * excess_per_r_usd
        rows.append({
            "Antimicrobial": drug_name,
            "Pathogen": bug_name,
            "AWaRe": aware_grp,
            "Tested_N": sub_dt["total_isolates"],
            "Resistance_%": round(sub_dt["p_r"] * 100.0, 1),
            "Excess_Cost_Per_R_Case": format_compact_money(excess_per_r_usd, fx, curr),
            "Est_Annual_R_Cases": round(est_annual_r_cases, 1),
            "Annual_Burden_USD": annual_burden_usd,
            "Annual_Excess_Burden": format_compact_money(annual_burden_usd, fx, curr),
            "10Yr_Gross_Burden": format_compact_money(annual_burden_usd * 10.0, fx, curr),
        })
    return pd.DataFrame(rows).sort_values("Annual_Burden_USD", ascending=False).reset_index(drop=True)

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

def simulate_markov(pop, herd, ps, pr, mis, mir, rr, cp, ca, sr, fc, capex_share, persp, met, wtp_usd, dr, ir, uplift, p_cfg, rural_share=0.65, env_coupling=0.12, compliance_mult=1.0, dt_cfr_sq=None):
    in_sq = float(p_cfg["inapp_sq"]["value"])
    cfr0 = dt_cfr_sq if dt_cfr_sq is not None else float(p_cfg["cfr_base"]["value"]) + float(p_cfg["cfr_inapp_add"]["value"]) * in_sq
    eff_rr = 1.0 - (1.0 - rr) * compliance_mult
    cfr1 = max(float(p_cfg["cfr_base"]["value"]) * 0.75, cfr0 * (0.62 + 0.38 * eff_rr))
    spill_factor = max(0.50, 1.0 - sr * compliance_mult * (0.10 + env_coupling))
    pr_i = min(0.95, pr * eff_rr * spill_factor)

    prog_real = (pop * cp + herd * ca + fc) * uplift
    capex_real = fc * capex_share * uplift
    opex_real = prog_real - capex_real
    prod_real = float(p_cfg["prod_loss_usd"]["value"]) * uplift if persp == "Societal (One Health)" else 0.0
    live_real = float(p_cfg["livestock_val_usd"]["value"]) * sr * compliance_mult * uplift if persp == "Societal (One Health)" else 0.0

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
        dalys += da
        qalys += qg
        cd += nu_real * df
        cu_real += nu_real
        cu_nom += nu_real * inf_f
        gross_nom += prog_real * inf_f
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

def compute_stedi_strides(base_out: dict, dt: dict, acc_g: float, sr: float, env_coupling: float, wtp_usd: float) -> pd.DataFrame:
    health_val_usd = max(0.0, float(base_out["eff"]) * wtp_usd)
    spectrum_usd = health_val_usd * (0.18 + 0.008 * acc_g)
    transmission_usd = health_val_usd * (0.28 + 0.35 * sr * (0.5 + env_coupling))
    enablement_usd = health_val_usd * (0.22 + 0.12 * dt["ast_cov"])
    diversity_usd = health_val_usd * (0.14 + 0.005 * acc_g)
    insurance_usd = health_val_usd * (0.18 + 0.10 * dt["p_r"])
    return pd.DataFrame([
        {"STEDI / STRIDES Element": "Spectrum Value", "Mechanism in TZ Guideline": "De-escalation from Watch/Reserve (Ceftriaxone/Meropenem) to Access antibiotics (Sec. 4.3 & 4.6)", "Attributed_Value_USD": round(spectrum_usd, 1)},
        {"STEDI / STRIDES Element": "Transmission Value", "Mechanism in TZ Guideline": "Halting resistant spread across ICU/surgical wards, farms, ADDOs & water effluents (Sec. 4.2 & IPC)", "Attributed_Value_USD": round(transmission_usd, 1)},
        {"STEDI / STRIDES Element": "Enablement Value", "Mechanism in TZ Guideline": "Keeping surgery, neonatal care & oncology safe via effective prophylaxis & AST guidance (Sec. 4.5–4.6)", "Attributed_Value_USD": round(enablement_usd, 1)},
        {"STEDI / STRIDES Element": "Diversity Value", "Mechanism in TZ Guideline": "Preserving formulary heterogeneity via local hospital antibiograms & STG/NEMLIT adherence (Annex II #28)", "Attributed_Value_USD": round(diversity_usd, 1)},
        {"STEDI / STRIDES Element": "Insurance (Option) Value", "Mechanism in TZ Guideline": "Protecting last-resort Reserve antimicrobials against MDR outbreaks (Annex I Reserve Group)", "Attributed_Value_USD": round(insurance_usd, 1)},
    ])

def compute_mcda_cba(base_out: dict, sr: float, acc_g: float, ast_cov: float, rural_share: float, wtp_usd: float) -> pd.DataFrame:
    criteria = (
        ("Human Health Gain (DALYs/QALYs)", 0.35, min(100.0, max(10.0, base_out["eff"] / 15.0))),
        ("Budget Affordability & Net Savings", 0.25, float(np.clip(65.0 - (base_out["cd"] / 25000.0), 15.0, 98.0))),
        ("Livestock Productivity & Food Trade", 0.15, float(np.clip(30.0 + sr * 90.0, 20.0, 98.0))),
        ("Environmental & Water Protection", 0.15, float(np.clip(25.0 + sr * 85.0 + ast_cov * 15.0, 20.0, 98.0))),
        ("Rural & Regional Health Equity", 0.10, float(np.clip(40.0 + rural_share * 45.0 + acc_g * 0.6, 25.0, 98.0))),
    )
    rows = []
    for name, w, score in criteria:
        rows.append({
            "MCC Decision Criterion": name,
            "Weight_%": round(w * 100, 1),
            "Package_Score_0_100": round(score, 1),
            "Weighted_Points": round(w * score, 2),
        })
    return pd.DataFrame(rows)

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

def compute_tornado(pop, herd, ps, pr, mis, mir, rr, cp, ca, sr, fc, cap_s, persp, met, wtp_usd, dr, ir, uplift, p_cfg, rural_share, env_coupling, compliance_mult, dt_cfr, base_nmb, fx, curr) -> pd.DataFrame:
    mult = fx if curr == "TZS" else 1.0
    drivers = (
        ("Resistance Prevalence (p_r ±20%)", "pr", 0.80, 1.20),
        ("Package Effectiveness (1 - RR ±20%)", "eff_rr", 0.80, 1.20),
        ("Resistant Episode Cost (±20%)", "mir", 0.80, 1.20),
        ("Farmer & ADDO Compliance (±20%)", "comp", 0.80, 1.20),
        ("One Health Livestock/Trade Value (±20%)", "live", 0.80, 1.20),
        ("Env. Effluent Coupling (±25%)", "env", 0.75, 1.25),
        ("Discount Rate (1.5% vs 6.0%)", "dr", 0.015, 0.060),
    )
    rows = []
    for label, key, lo_v, hi_v in drivers:
        vals = []
        for v in (lo_v, hi_v):
            p_tmp = json.loads(json.dumps(p_cfg))
            pr_t, mir_t, rr_t, comp_t, env_t, dr_t = pr, mir, rr, compliance_mult, env_coupling, dr
            if key == "pr":
                pr_t = float(np.clip(pr * v, 0.01, 0.50))
            elif key == "eff_rr":
                rr_t = float(np.clip(1.0 - (1.0 - rr) * v, 0.20, 1.0))
            elif key == "mir":
                mir_t = mir * v
            elif key == "comp":
                comp_t = float(np.clip(compliance_mult * v, 0.30, 1.30))
            elif key == "live":
                p_tmp["livestock_val_usd"]["value"] = float(p_cfg["livestock_val_usd"]["value"]) * v
            elif key == "env":
                env_t = float(np.clip(env_coupling * v, 0.0, 0.50))
            elif key == "dr":
                dr_t = v
            res = simulate_markov(pop, herd, ps, pr_t, mis, mir_t, rr_t, cp, ca, sr, fc, cap_s, persp, met, wtp_usd, dr_t, ir, uplift, p_tmp, rural_share, env_t, comp_t, dt_cfr)
            vals.append(res["nmb"] * mult)
        low_d = vals[0] - base_nmb * mult
        high_d = vals[1] - base_nmb * mult
        rows.append({
            "Parameter": label,
            "Low_Input_Delta": round(min(low_d, high_d), 0),
            "High_Input_Delta": round(max(low_d, high_d), 0),
            "Total_Swing": abs(high_d - low_d),
        })
    return pd.DataFrame(rows).sort_values("Total_Swing", ascending=False).reset_index(drop=True)
@st.cache_data(show_spinner=False)
def cached_frontier_and_psa(
    fp: str,
    pop: float,
    herd: float,
    ps: float,
    pr: float,
    mis: float,
    mir: float,
    fac_count: int,
    persp: str,
    met: str,
    wtp_usd: float,
    dr: float,
    ir: float,
    uplift: float,
    rural_share: float,
    env_coupling: float,
    compliance_mult: float,
    n_psa: int,
    p_cfg_json: str,
    dt_cfr: float,
):
    p_cfg = json.loads(p_cfg_json)
    pkg_names = list(PKGS.keys())
    frontier_rows = []
    for k in pkg_names:
        rv, cpv, cav, srv, fcv, _, caps_v, _, _, _, _ = PKGS[k]
        out = simulate_markov(
            pop, herd, ps, pr, mis, mir, rv, cpv, cav, srv, fcv * fac_count,
            caps_v, persp, met, wtp_usd, dr, ir, uplift, p_cfg,
            rural_share, env_coupling, compliance_mult, dt_cfr,
        )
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
            rv, cpv, cav, srv, fcv, _, caps_v, _, _, _, _ = PKGS[k]
            rr_s = 1.0 if rv == 1.0 else float(np.clip(rv * np.exp(rng.normal(0, 0.12)), 0.25, 0.98))
            out = simulate_markov(
                pop, herd, ps, pr_s, mis, mir_s, rr_s, cpv, cav, srv, fcv * fac_count,
                caps_v, persp, met, wtp_usd, dr, ir, uplift, p_tmp,
                rural_share, env_coupling, compliance_mult, dt_cfr,
            )
            eff_matrix[d, j] = out["eff"]
            cost_matrix[d, j] = out["cd"]
    return fdf, eff_matrix, cost_matrix

init_db(DB_PATH)
cfg = load_params(DB_PATH)
p_cfg = cfg["model_params"]
users, auth_source = get_users()

if "usr" not in st.session_state:
    st.markdown(
        f'<div class="hero-glass"><div class="hero-eyebrow">🇹🇿 NAP-AMR & 2020 AMS Guidelines Decision Intelligence</div>'
        f'<h1>Tanzania National AMR HTA & One Health</h1><p class="hero-meta">{DATA_VINTAGE_NOTE}</p></div>',
        unsafe_allow_html=True,
    )
    with st.expander("Starter Accounts (Salted PBKDF2-HMAC — Rotate in Tab 5)"):
        st.dataframe(
            pd.DataFrame(
                [(u, pw, org, role, fac) for u, pw, _, org, role, fac in STARTER_ACCOUNTS],
                columns=["Username", "Starter Password", "Organization", "Role", "Scope"],
            ),
            use_container_width=True,
        )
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
    f'<div class="hero-glass"><div class="hero-eyebrow">🇹🇿 Live One Health & AMR HTA Workbench (TZ 2020 AMS Policy Aligned)</div>'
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
abc_df = pd.read_sql_query("SELECT * FROM abc_costing ORDER BY id", conn)
annex2_df = pd.read_sql_query("SELECT * FROM annex2_readiness ORDER BY fac, indicator_id", conn)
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
pkg = c2.selectbox("2. Policy Package (TZ AMS Guideline Pillars)", pkg_opts, index=min(4, len(pkg_opts) - 1), key="top_pkg")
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

oh1, oh2, oh3, oh4 = st.columns(4, vertical_alignment="bottom")
sector_filter = oh1.selectbox("4. One Health Sector Filter", ["All Sectors", "Human", "Animal/One Health", "Environment/Water"], key="top_sector")
stockout_prob = oh2.slider("AST Reagent Stock-Out Risk (%)", 0, 60, 15, help="Sec. 4.5: Reagent shortages limit the 32 AST labs", key="top_stockout") / 100.0
compliance_mult = oh3.slider("Farmer Withdrawal & ADDO Compliance (%)", 40, 120, 85, help="Ch. 2 & Sec. 4.2: Regulatory enforcement across ADDOs & farms", key="top_compliance") / 100.0
env_coupling = oh4.slider("Env. Effluent/Water Coupling (%)", 0, 40, 15, help="Sec. 4.2: Hospital/farm/abattoir wastewater spillover", key="top_env") / 100.0
df_col1, df_col2, df_col3 = st.columns(3, vertical_alignment="bottom")
catalog_drugs = [item[0] for item in TZ_ANTIBIOTIC_CATALOG]
avail_bugs = ["All Pathogens"] + sorted(set(TZ_PATHOGEN_CATALOG) | set(sir_df["bug"].dropna().unique()))
avail_drugs = ["All Antimicrobials"] + sorted(set(catalog_drugs) | set(sir_df["drug"].dropna().unique()))
bug_filter = df_col1.selectbox("5. Pathogen Filter (Single-Bug Burden)", avail_bugs, key="top_bug")
drug_filter = df_col2.selectbox("6. Single Antimicrobial Filter (Drug-Specific Burden)", avail_drugs, key="top_drug")

care_setting = df_col3.selectbox("7. Care Setting (IPD vs. OPD/ADDO)", ["Inpatient (IPD)", "Outpatient (OPD) & ADDO", "Combined IPD + OPD"], key="top_care_setting")

st.markdown('</div>', unsafe_allow_html=True)

scoped_f = facs_df if scope == "ALL FACILITIES" else facs_df[facs_df["name"] == scope]
sub_f = scoped_f if include_drafts else scoped_f[scoped_f["status"] == "Approved"]
if sub_f.empty:
    sub_f = scoped_f

scoped_sir_unfiltered_drug = sir_df if scope == "ALL FACILITIES" else sir_df[sir_df["fac"] == scope]
if sector_filter != "All Sectors" and "sector" in scoped_sir_unfiltered_drug.columns:
    scoped_sir_unfiltered_drug = scoped_sir_unfiltered_drug[scoped_sir_unfiltered_drug["sector"] == sector_filter]
if not include_drafts:
    scoped_sir_unfiltered_drug = scoped_sir_unfiltered_drug[scoped_sir_unfiltered_drug["status"] == "Approved"]

scoped_sir = scoped_sir_unfiltered_drug.copy()
if bug_filter != "All Pathogens" and "bug" in scoped_sir.columns:
    scoped_sir = scoped_sir[scoped_sir["bug"] == bug_filter]
if drug_filter != "All Antimicrobials" and "drug" in scoped_sir.columns:
    scoped_sir = scoped_sir[scoped_sir["drug"] == drug_filter]
sub_sir = scoped_sir

if sub_sir.empty and scope != "ALL FACILITIES":
    st.warning(f"**{scope}** currently has no matching lab S/I/R rows for the selected filter. Showing national reference rates for Markov continuity—paste rows for this facility in **Tab 4** to unlock its own lab profile.")

rr, cp, ca, sr, fc, acc_g, cap_s, ast_cov, conc_boost, pillar_ref, target_module = PKGS[pkg]
st.info(f"**Active Guideline Alignment:** `{target_module}` — **{pillar_ref}**")

dt = compute_amr_decision_tree(sub_sir, drug_costs_df, p_cfg, fx, uplift, ast_cov, conc_boost, stockout_prob, compliance_mult, persp, care_setting)

base_ipd_pop = float(sub_f["pop"].sum()) if not sub_f.empty else 18000.0
if care_setting == "Outpatient (OPD) & ADDO":
    pop = base_ipd_pop * 4.5
    cp_eff = cp * 0.22
elif care_setting == "Combined IPD + OPD":
    pop = base_ipd_pop * 5.5
    cp_eff = cp * 0.35
else:
    pop = base_ipd_pop
    cp_eff = cp
herd = float(sub_f["herd"].sum()) if not sub_f.empty else 6000.0
rural_share = float(sub_f["is_rural"].mean()) if not sub_f.empty else 0.65
ps = float(np.clip(dt["p_s"] * 0.30, 0.01, 0.6))
pr = float(np.clip((dt["p_r"] + 0.5 * dt["p_i"]) * 0.30, 0.01, 0.5))
mis = dt["cost_s_usd"]
mir = dt.get("cost_r_usd", dt["cost_r"])
fac_count = max(1, len(sub_f))


drug_rank_df = rank_drug_burdens(
    scoped_sir_unfiltered_drug, drug_costs_df, p_cfg, fx, uplift,
    ast_cov, conc_boost, stockout_prob, compliance_mult, persp, pop, curr,
)

base = simulate_markov(
    pop, herd, ps, pr, mis, mir, rr, cp, ca, sr, fc * fac_count, cap_s,
    persp, met, wtp_usd, dr, ir, uplift, p_cfg,
    rural_share, env_coupling, compliance_mult, dt["expected_cfr"],
)
base_tr_df = pd.DataFrame(base["tr"])
stedi_df = compute_stedi_strides(base, dt, acc_g, sr, env_coupling, wtp_usd)
mcda_df = compute_mcda_cba(base, sr, acc_g, dt["ast_cov"], rural_share, wtp_usd)

fp = db_fingerprint(DB_PATH)
fdf, eff_matrix, cost_matrix = cached_frontier_and_psa(
    fp, pop, herd, ps, pr, mis, mir, fac_count, persp, met, wtp_usd,
    dr, ir, uplift, rural_share, env_coupling, compliance_mult, n_psa,
    json.dumps(p_cfg, sort_keys=True), dt["expected_cfr"],
)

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
    f'<div class="aware-pill pill-access"><span class="pill-label">Access (Target ≥60%)</span><span class="pill-val">{sh["Access"]:.1f}%</span></div>'
    f'<div class="aware-pill pill-watch"><span class="pill-label">Watch</span><span class="pill-val">{sh["Watch"]:.1f}%</span></div>'
    f'<div class="aware-pill pill-reserve"><span class="pill-label">Reserve</span><span class="pill-val">{sh["Reserve"]:.1f}%</span></div>'
    f'<div class="aware-pill"><span class="pill-label">Effective AST Coverage</span><span class="pill-val">{dt["ast_cov"]*100:.0f}%</span></div>'
    f'<div class="aware-pill"><span class="pill-label">Avg Hospital Stay</span><span class="pill-val">{dt["expected_los"]:.1f} days</span></div>'
    f'</div>',
    unsafe_allow_html=True,
)

if drug_filter != "All Antimicrobials" or bug_filter != "All Pathogens":
    excess_cost_per_r_usd = max(0.0, dt["cost_r_usd"] - dt["cost_s_usd"])
    annual_r_cases = pop * pr
    annual_excess_burden_usd = annual_r_cases * excess_cost_per_r_usd
    st.warning(
        f"**🎯 Targeted Single-Drug / Pathogen Burden ({scope} · {bug_filter} · {drug_filter}):** "
        f"Resistance Rate = **{dt['p_r']*100:.1f}%** ({dt['tot_r']:,}/{dt['total_isolates']:,} isolates) | "
        f"ADDO Failed-OTC OOP Add-On = **{format_compact_money(dt['addo_oop_usd'], fx, curr)}/case** | "
        f"Excess Cost per Resistant Case = **{format_compact_money(excess_cost_per_r_usd, fx, curr)}** | "
        f"Est. Annual Facility Excess Cost = **{format_compact_money(annual_excess_burden_usd, fx, curr)}/yr** "
        f"(10-Yr Gross Burden: **{format_compact_money(annual_excess_burden_usd * 10, fx, curr)}**)."
    )

scoped_a2 = annex2_df if scope == "ALL FACILITIES" else annex2_df[annex2_df["fac"] == scope]
a2_impl_pct = float((scoped_a2["status"] == "Implemented").mean() * 100.0) if not scoped_a2.empty else 0.0

abc_df["Annual_Total_TZS"] = abc_df["annual_units"] * abc_df["unit_cost_tzs"]
abc_total_tzs = float(abc_df["Annual_Total_TZS"].sum())

tab0, tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "0. Facility Tree & Plain Brief",
    "1. Frontier, PSA, STEDI & Tornado",
    "2. Budget Impact & 13-Sheet Export",
    "3. CHEERS 2022 & Policy Standards",
    "4. Facility S/I/R & Drug Costs",
    "5. Ministry, Donors & Auth",
    "6. One Health Protocol, ABC & Annex II",
    "7. MCC Policy Brief Generator",
])

fiscal_pct = (base["gross10_nom"] * fx) / max(1.0, nap_env_tzs) * 100.0
if pd.isna(base["icer"]):
    verdict_short = "Review inputs"
    suggestion_text = "Confirm that lab S/I/R counts and facility populations are entered before approving funding."
elif base["icer"] <= wtp_usd and prob_ce >= 60:
    verdict_short = "Strong value for money"
    suggestion_text = (
        f"Recommended for phased roll-out in **{scope}** under `{target_module}`, pairing hospital "
        f"MTC enforcement with ring-fenced MSD lab reagents and cross-ministerial co-financing."
    )
else:
    verdict_short = "Needs targeted/phased roll-out"
    suggestion_text = (
        f"Pilot **{pkg}** in **{scope}**'s highest-resistance ICU/surgical wards and high-density poultry clusters first, "
        f"while tightening ADDO prescription enforcement and reagent supply chains."
    )

summary_rows = [
    {"Dimension": "Scope & Active Filter", "Finding": f"{scope} | {sector_filter} | {bug_filter} | {drug_filter}"},
    {"Dimension": "Policy Package & Module", "Finding": f"{pkg} ({persp}) — {target_module}"},
    {"Dimension": "AMR Breakdown", "Finding": f"{dt['total_isolates']:,} isolates — S {dt['p_s']*100:.1f}% ({dt['tot_s']:,}), I {dt['p_i']*100:.1f}% ({dt['tot_i']:,}), R {dt['p_r']*100:.1f}% ({dt['tot_r']:,})"},
    {"Dimension": "Acute Tree & ADDO OOP", "Finding": f"Expected death rate {dt['expected_cfr']*100:.1f}% -> Markov {base['cfr1']:.1f}%; Effective AST {dt['ast_cov']*100:.0f}%; ADDO OOP {format_compact_money(dt['addo_oop_usd'], fx, curr)}/case; Stay {dt['expected_los']:.1f} days"},
    {"Dimension": "10-Yr CUA & PSA", "Finding": f"ΔC {kpi_dc_exact}; {met} {base['eff']:,.1f}; ICER {kpi_icer_exact}; PSA CE% {prob_ce:.1f}% ({verdict_short})"},
    {"Dimension": "STEDI / STRIDES & MCDA", "Finding": f"Total STEDI Value {format_compact_money(stedi_df['Attributed_Value_USD'].sum(), fx, curr)} | MCDA Score {mcda_df['Weighted_Points'].sum():.1f}/100"},
    {"Dimension": "Annex II Readiness & ABC Cost", "Finding": f"Annex II Core Elements Implemented: {a2_impl_pct:.1f}% | Annual ABC Unit Cost: TZS {abc_total_tzs:,.0f}"},
    {"Dimension": "NAP-AMR Fiscal Space", "Finding": f"10-Yr Nominal BIA is {fiscal_pct:.1f}% of TZS {nap_env_tzs/1e9:.2f}B reference envelope"},
]

with tab0:
    st.subheader(f"AMR Clinical Decision Tree — {scope} ({sector_filter} · {drug_filter})")
    dot_src = f"""
    digraph AMRTree {{
        rankdir=LR;
        nodesep=0.35;
        ranksep=0.65;
        node [shape=box, style="rounded,filled", fontname="Sans", fontsize=9.5, penwidth=1.2];

        ROOT [label="Suspected Infection\\n{scope}\\nn = {dt['total_isolates']:,}", fillcolor="#0F6E5C", fontcolor="#FFFFFF", color="#094237"];
        AST_Y [label="Effective Lab AST\\n{dt['ast_cov']*100:.0f}% (Stock-out {stockout_prob*100:.0f}%)", fillcolor="#E6F4F0", color="#0F6E5C"];
        AST_N [label="Empirical / Stock-Out\\n{(1-dt['ast_cov'])*100:.0f}%", fillcolor="#F1F5F9", color="#64748B"];

        S [label="Susceptible (S)\\n{dt['p_s']*100:.1f}% ({dt['tot_s']:,})", fillcolor="#DCFCE7", color="#16A34A"];
        I [label="Intermediate (I)\\n{dt['p_i']*100:.1f}% ({dt['tot_i']:,})", fillcolor="#FEF3C7", color="#D97706"];
        R [label="Resistant (R)\\n{dt['p_r']*100:.1f}% ({dt['tot_r']:,})", fillcolor="#FEE2E2", color="#DC2626"];

        RC [label="Concordant Therapy\\n{dt['p_concordant_r']*100:.0f}%", fillcolor="#FEF9C3", color="#CA8A04"];
        RD [label="Discordant / Delayed\\n{dt['p_discordant_r']*100:.0f}%", fillcolor="#FECACA", color="#B91C1C"];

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
        st.caption(f"Antibiotic Mix (WHO AWaRe) — {scope}")
        aware_chart_df = pd.DataFrame({
            "Group": ["Access", "Watch", "Reserve"],
            "Share_%": [sh["Access"], sh["Watch"], sh["Reserve"]],
        }).set_index("Group")
        st.bar_chart(aware_chart_df)

    if not drug_rank_df.empty:
        st.subheader(f"Top Cost-Driver Resistant Antibiotics Ranked — {scope}")
        st.dataframe(
            drug_rank_df[["Antimicrobial", "Pathogen", "AWaRe", "Tested_N", "Resistance_%", "Excess_Cost_Per_R_Case", "Est_Annual_R_Cases", "Annual_Excess_Burden", "10Yr_Gross_Burden"]],
            use_container_width=True,
        )

    st.subheader(f"Executive Summary of HTA Findings — {scope}")
    st.table(pd.DataFrame(summary_rows))

    st.markdown(
        f'<div class="lay-card"><h4>What These Numbers Mean (Plain Language)</h4><ul>'
        f'<li><strong>Resistance picture:</strong> Out of <strong>{dt["total_isolates"]:,}</strong> tested infections in <strong>{scope}</strong>, '
        f'<strong>{dt["p_r"]*100:.1f}%</strong> did not respond normally to standard antibiotics, <strong>{dt["p_i"]*100:.1f}%</strong> were borderline (intermediate), '
        f'and <strong>{dt["p_s"]*100:.1f}%</strong> were easily treatable.</li>'
        f'<li><strong>Patient & One Health impact:</strong> Accounting for a <strong>{stockout_prob*100:.0f}%</strong> lab reagent stock-out risk, '
        f'<strong>{format_compact_money(dt["addo_oop_usd"], fx, curr)}</strong> average ADDO failed-treatment out-of-pocket repeat cost, and '
        f'<strong>{compliance_mult*100:.0f}%</strong> farm/ADDO regulatory compliance, <strong>{pkg}</strong> reduces expected acute death risk from '
        f'<strong>{dt["expected_cfr"]*100:.1f}%</strong> toward <strong>{base["cfr1"]:.1f}%</strong> over 10 years.</li>'
        f'<li><strong>Money vs. health gain:</strong> Over 10 years, the extra net cost is <strong>{kpi_dc_exact}</strong> for <strong>{base["eff"]:,.1f}</strong> {met}. '
        f'In <strong>{prob_ce:.1f}%</strong> of simulated runs, this package gives better value than doing nothing.</li>'
        f'</ul></div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<div class="rec-card"><strong>💡 Suggestion for the MCC & Decision Maker ({verdict_short}):</strong> {suggestion_text}</div>',
        unsafe_allow_html=True,
    )
with tab1:
    st.subheader(f"Cost-Effectiveness Frontier & PSA — {scope}")
    st.scatter_chart(fdf, x="Effect", y="Inc_Cost_USD", color="Status")
    st.table(fdf)

    st.subheader("STEDI & STRIDES Broader AMR Value Attribution (Stewardship & Diagnostics)")
    stedi_display = stedi_df.copy()
    stedi_display["Attributed_Value_Display"] = stedi_display["Attributed_Value_USD"].apply(lambda x: format_compact_money(x, fx, curr))
    st.dataframe(stedi_display[["STEDI / STRIDES Element", "Mechanism in TZ Guideline", "Attributed_Value_Display"]], use_container_width=True)

    st.subheader(f"Cross-Sectoral MCC Multi-Criteria Decision Analysis (MCDA) — Total Score: {mcda_df['Weighted_Points'].sum():.1f} / 100")
    st.dataframe(mcda_df, use_container_width=True)

    st.subheader("Cost-Effectiveness Acceptability Frontier (CEAF)")
    ceaf_rows = []
    for w in (0, 101, 250, 500, 800, 1319, 1362, 2000):
        nmb_w = eff_matrix * w - cost_matrix
        best_idx = nmb_w.argmax(axis=1)
        probs = {k: round(float((best_idx == j).mean() * 100), 1) for j, k in enumerate(pkg_names)}
        opt_idx = int(nmb_w.mean(axis=0).argmax())
        ceaf_rows.append({"WTP_USD": w, "CEAF_Optimal_Pkg": pkg_names[opt_idx], "CEAF_Prob_%": probs[pkg_names[opt_idx]], f"{pkg}_Prob_%": probs[pkg]})
    st.table(pd.DataFrame(ceaf_rows))

    st.subheader(f"One-Way Deterministic Sensitivity Analysis (Tornado — Net Monetary Benefit Swing in {curr})")
    tornado_df = compute_tornado(
        pop, herd, ps, pr, mis, mir, rr, cp, ca, sr, fc * fac_count, cap_s,
        persp, met, wtp_usd, dr, ir, uplift, p_cfg, rural_share,
        env_coupling, compliance_mult, dt["expected_cfr"], base["nmb"], fx, curr,
    )
    st.bar_chart(tornado_df.set_index("Parameter")[["Low_Input_Delta", "High_Input_Delta"]], horizontal=True)
    st.dataframe(tornado_df[["Parameter", "Low_Input_Delta", "High_Input_Delta"]], use_container_width=True)

with tab2:
    st.subheader(f"10-Year Budget Trajectory & Cross-Ministerial One Health Payer Split — {scope}")
    st.bar_chart(base_tr_df.set_index("Year")[["Net_BIA_Nom_USD", "CapEx_Real_USD", "OpEx_Real_USD"]])
    moh_pct = float(min_map.get("moh_share_pct", 45))
    nhif_pct = float(min_map.get("nhif_share_pct", 20))
    onehealth_min_pct = float(min_map.get("mlf_moa_nemc_share_pct", 20))
    oop_pct = max(0.0, 100.0 - moh_pct - nhif_pct - onehealth_min_pct)

    active_donors = donor_df[donor_df["active"] == 1] if not donor_df.empty else pd.DataFrame()
    donor_total_tzs = float(active_donors["commitment_tzs"].sum()) if not active_donors.empty else 0.0
    gross_nom_tzs = base["gross10_nom"] * fx
    net_domestic_tzs = max(0.0, gross_nom_tzs - donor_total_tzs)

    payer_df = pd.DataFrame([
        {"Funding Source / Line Ministry": "Donor Co-Financing (CDC / WHO / FAO / Global Fund)", "Share_%": "Off-budget", "Amount_TZS": f"TZS {donor_total_tzs:,.0f}"},
        {"Funding Source / Line Ministry": "MoH & PO-RALG (Hospitals, NHLQATC, MSD Reagents)", "Share_%": f"{moh_pct:.0f}%", "Amount_TZS": f"TZS {net_domestic_tzs * moh_pct / 100:,.0f}"},
        {"Funding Source / Line Ministry": "NHIF (Reimbursement & Hospital Insurance Pool)", "Share_%": f"{nhif_pct:.0f}%", "Amount_TZS": f"TZS {net_domestic_tzs * nhif_pct / 100:,.0f}"},
        {"Funding Source / Line Ministry": "MLF, MoA & NEMC (Vet Feed, CVL/TVLA, Effluents)", "Share_%": f"{onehealth_min_pct:.0f}%", "Amount_TZS": f"TZS {net_domestic_tzs * onehealth_min_pct / 100:,.0f}"},
        {"Funding Source / Line Ministry": "Private Sector / ADDOs / Out-of-Pocket", "Share_%": f"{oop_pct:.0f}%", "Amount_TZS": f"TZS {net_domestic_tzs * oop_pct / 100:,.0f}"},
    ])
    st.table(payer_df)

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        pd.DataFrame(summary_rows).to_excel(w, sheet_name="1_Executive_Summary", index=False)
        if not drug_rank_df.empty:
            drug_rank_df.to_excel(w, sheet_name="2_Drug_Burden_Ranking", index=False)
        RESEARCH_PROTOCOL_MATRIX.to_excel(w, sheet_name="3_OneHealth_Protocol", index=False)
        abc_df.to_excel(w, sheet_name="4_ABC_Costing_Template", index=False)
        scoped_a2.to_excel(w, sheet_name="5_AnnexII_Readiness", index=False)
        scoped_f.to_excel(w, sheet_name="6_Facilities", index=False)
        sub_sir.to_excel(w, sheet_name="7_Facility_SIR_Data", index=False)
        drug_costs_df.to_excel(w, sheet_name="8_Drug_Costs", index=False)
        fdf.to_excel(w, sheet_name="9_Frontier_ICER", index=False)
        stedi_df.to_excel(w, sheet_name="10_STEDI_STRIDES_Value", index=False)
        mcda_df.to_excel(w, sheet_name="11_MCC_MCDA_Score", index=False)
        tornado_df.to_excel(w, sheet_name="12_Tornado_Sensitivity", index=False)
        base_tr_df.to_excel(w, sheet_name="13_Trajectory_BIA", index=False)
        payer_df.to_excel(w, sheet_name="14_CrossMinistry_BIA", index=False)
    st.download_button("📥 Export Complete 14-Sheet One Health HTA Dossier (.xlsx)", buf.getvalue(), "Tanzania_OneHealth_AMR_HTA_Dossier.xlsx", key="dl_xlsx_btn")
CHEERS_2022_TABLE = pd.DataFrame([
    {"Item": "1–2. Title & Abstract", "Status": "Compliant", "Notes": "Tanzania AMR HTA: Realistic AST/AMR Decision Tree + 10-yr Markov + One Health + STEDI/STRIDES"},
    {"Item": "5. Perspective", "Status": "Compliant", "Notes": "Societal (One Health: Human, Animal, Agriculture, Environment) & Healthcare Payer"},
    {"Item": "13. Discounting & Inflation", "Status": "Compliant", "Notes": "3% real discounting; separate nominal BIA uplift"},
    {"Item": "15. Model Structure", "Status": "Compliant", "Notes": "Diagnostic AST (with reagent stock-out risk) -> S/I/R -> Concordant/Discordant Therapy -> CFR -> Markov"},
    {"Item": "16. Analytics & Uncertainty", "Status": "Compliant", "Notes": "Cached PSA, CEAC, CEAF, Frontier, STEDI/STRIDES Value Attribution, Cross-Sectoral MCDA, Tornado"},
    {"Item": "24. Governance & Conflicts", "Status": "Compliant", "Notes": "Salted pbkdf2_hmac auth, live DB fingerprint, Annex II 28-indicator readiness tracker, audit_log"},
])

with tab3:
    st.subheader("CHEERS 2022 & Tanzania 2020 AMS Policy Guideline Compliance")
    st.dataframe(CHEERS_2022_TABLE, use_container_width=True)
    st.dataframe(GUIDANCE_STANDARDS, use_container_width=True)

with tab4:
    st.subheader("1. Paste Facility / One Health Lab Data (Human, Animal/One Health, Environment/Water)")
    raw_sir = st.text_area(
        "Paste CSV or Tab-separated rows: Facility, Pathogen, Drug, AWaRe, S_cnt, I_cnt, R_cnt, Cost_TZS, LOS_days, Sector(optional)",
        placeholder="Dodoma Regional Referral Hospital, Klebsiella pneumoniae, Ceftriaxone, Watch, 50, 15, 85, 32000, 7.0, Human",
        key="tab4_raw_sir",
    )
    if st.button("Save Pasted S/I/R Data (Live Update)", key="tab4_save_sir"):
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
                    sec_v = parts[7] if len(parts) > 7 and parts[7] else "Human"
                else:
                    if len(parts) < 7:
                        st.error(f"Skipped aggregate row: {ln}")
                        continue
                    s_c, i_c, r_c = float(parts[4]), float(parts[5]), float(parts[6])
                    cost_v = float(parts[7]) if len(parts) > 7 and parts[7] else 35000.0
                    los_v = float(parts[8]) if len(parts) > 8 and parts[8] else 7.0
                    sec_v = parts[9] if len(parts) > 9 and parts[9] else "Human"
                c.execute(
                    "INSERT INTO sir_data(fac,bug,drug,aware,s_cnt,i_cnt,r_cnt,cost_tzs,los_days,sector,status) VALUES(?,?,?,?,?,?,?,?,?,?,'Approved')",
                    (parts[0], parts[1], parts[2], parts[3], s_c, i_c, r_c, cost_v, los_v, sec_v),
                )
                added += 1
            except ValueError:
                st.error(f"Invalid number in row: {ln}")
        c.commit()
        c.close()
        if added:
            log_audit(usr["u"], "PASTE_SIR_DATA", f"Added {added} live S/I/R rows")
            st.success(f"Added {added} rows — AMR Tree & Markov updated live!")
with tab4:
    st.subheader("0. Bulk Upload Lab Register (CSV or Excel .xlsx)")
    st.caption("Upload a file with columns: `fac, bug, drug, aware, s_cnt, i_cnt, r_cnt` (optional: `cost_tzs, los_days, sector`). Also supports patient-level rows where `s_cnt` is `S`, `I`, or `R`.")
    tpl_df = pd.DataFrame([
        {"fac": "Mbeya Zonal Referral Hospital (MZRH)", "bug": "Escherichia coli", "drug": "Ceftriaxone", "aware": "Watch", "s_cnt": 120, "i_cnt": 35, "r_cnt": 295, "cost_tzs": 32000, "los_days": 7.0, "sector": "Human"}
    ])
    st.download_button("📥 Download Sample Lab Upload Template (.csv)", tpl_df.to_csv(index=False).encode("utf-8"), "TZ_AMR_Lab_Upload_Template.csv", mime="text/csv", key="tab4_dl_tpl")

    up_file = st.file_uploader("Upload Hospital Lab Register (.csv or .xlsx)", type=["csv", "xlsx"], key="tab4_uploader")
    if up_file is not None and st.button("Import Uploaded Lab File (Live Update)", type="primary", key="tab4_import_btn"):
        try:
            up_df = pd.read_csv(up_file) if up_file.name.lower().endswith(".csv") else pd.read_excel(up_file)
            up_df.columns = [str(c).strip().lower() for c in up_df.columns]
            req_cols = {"fac", "bug", "drug", "aware", "s_cnt"}
            if not req_cols.issubset(set(up_df.columns)):
                st.error(f"Missing required columns. Your file must include: {', '.join(sorted(req_cols))}")
            else:
                c = get_conn(DB_PATH)
                added = 0
                for _, row in up_df.iterrows():
                    if pd.isna(row.get("fac")) or pd.isna(row.get("drug")):
                        continue
                    tok = str(row["s_cnt"]).strip().lower()
                    if tok in {"s", "susceptible", "i", "intermediate", "r", "resistant"}:
                        s_c = 1.0 if tok in {"s", "susceptible"} else 0.0
                        i_c = 1.0 if tok in {"i", "intermediate"} else 0.0
                        r_c = 1.0 if tok in {"r", "resistant"} else 0.0
                    else:
                        s_c = float(row.get("s_cnt", 0) or 0)
                        i_c = float(row.get("i_cnt", 0) or 0)
                        r_c = float(row.get("r_cnt", 0) or 0)
                    cost_v = float(row["cost_tzs"]) if "cost_tzs" in up_df.columns and pd.notna(row.get("cost_tzs")) else 35000.0
                    los_v = float(row["los_days"]) if "los_days" in up_df.columns and pd.notna(row.get("los_days")) else 7.0
                    sec_v = str(row["sector"]).strip() if "sector" in up_df.columns and pd.notna(row.get("sector")) else "Human"
                    c.execute(
                                                "INSERT INTO sir_data(fac,bug,drug,aware,s_cnt,i_cnt,r_cnt,cost_tzs,los_days,sector,status) VALUES(?,?,?,?,?,?,?,?,?,?,'Approved')",
                        (str(row["fac"]).strip(), str(row["bug"]).strip(), str(row["drug"]).strip(), str(row["aware"]).strip(), s_c, i_c, r_c, cost_v, los_v, sec_v),
                    )
                    added += 1
                c.commit()
                c.close()
                if added:
                    log_audit(usr["u"], "UPLOAD_SIR_FILE", f"Imported {added} rows from {up_file.name}")
                    st.success(f"Imported {added} rows from {up_file.name} — Dashboard updated live!")
                    st.rerun()
        except Exception as exc:
            st.error(f"Could not read file: {exc}")

    rc1, rc2 = st.columns(2, vertical_alignment="bottom")
    if rc1.button(f"🗑️ Clear Lab Rows for {scope}", key="tab4_clear_scope"):

        c = get_conn(DB_PATH)
        if scope == "ALL FACILITIES":
            c.execute("DELETE FROM sir_data")
        else:
            c.execute("DELETE FROM sir_data WHERE fac=?", (scope,))
        c.commit()
        c.close()
        log_audit(usr["u"], "CLEAR_SIR_DATA", f"Cleared lab S/I/R rows for {scope}")
        st.warning(f"Cleared lab S/I/R rows for {scope}.")
        st.rerun()

    if rc2.button("🔄 Restore Starter Lab S/I/R Dataset", key="tab4_restore_seed"):
        c = get_conn(DB_PATH)
        c.execute("DELETE FROM sir_data")
        c.executemany(
            "INSERT INTO sir_data(fac,bug,drug,aware,s_cnt,i_cnt,r_cnt,cost_tzs,los_days,sector,status) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            SEED_SIR,
        )
        c.commit()
        c.close()
        log_audit(usr["u"], "RESTORE_SEED_SIR", "Restored starter lab S/I/R rows")
        st.success("Starter S/I/R dataset restored!")
        st.rerun()

with tab5:

    st.subheader("1. Cross-Ministerial & Treasury Data (MoH, NHIF, MLF, MoA, NEMC)")
    m1, m2, m3, m4, m5, m6 = st.columns(6, vertical_alignment="bottom")
    new_env = m1.number_input("NAP-AMR Envelope (TZS)", value=nap_env_tzs, step=1_000_000_000.0, key="tab5_nap_env")
    new_fx = m2.number_input("BoT FX (TZS/USD)", value=saved_fx, step=10.0, key="tab5_bot_fx")
    new_moh = m3.number_input("MoH/PO-RALG (%)", 0, 100, int(float(min_map.get("moh_share_pct", 45))), key="tab5_moh_pct")
    new_nhif = m4.number_input("NHIF Share (%)", 0, 100, int(float(min_map.get("nhif_share_pct", 20))), key="tab5_nhif_pct")
    new_oh = m5.number_input("MLF/MoA/NEMC (%)", 0, 100, int(float(min_map.get("mlf_moa_nemc_share_pct", 20))), key="tab5_oh_pct")
    new_note = m6.text_input("Policy Note", value=min_map.get("policy_note", ""), key="tab5_policy_note")
    if st.button("Save Ministry Data", key="tab5_save_ministry"):
        c = get_conn(DB_PATH)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for k, v in [
            ("nap_amr_envelope_tzs", str(new_env)),
            ("fx_tzs_per_usd", str(new_fx)),
            ("moh_share_pct", str(new_moh)),
            ("nhif_share_pct", str(new_nhif)),
            ("mlf_moa_nemc_share_pct", str(new_oh)),
            ("policy_note", new_note),
        ]:
            c.execute("INSERT OR REPLACE INTO ministry_config(key,val_text,updated_at) VALUES(?,?,?)", (k, v, now))
        c.commit()
        c.close()
        st.session_state["top_bot_fx"] = float(new_fx)
        log_audit(usr["u"], "UPDATE_MINISTRY_DATA", f"Envelope={new_env:,.0f} TZS, FX={new_fx}, MoH={new_moh}%, NHIF={new_nhif}%, OneHealth={new_oh}%")
        st.success("Cross-ministerial budget shares saved live!")
        st.rerun()

    st.subheader("2. Optional Donor Data (CDC / WHO / FAO / Global Fund)")
    use_donor = st.checkbox("Add or manage Donor Co-Financing", value=not donor_df.empty, key="tab5_use_donor")
    if use_donor:
        d1, d2, d3 = st.columns(3, vertical_alignment="bottom")
        d_name = d1.text_input("Donor / Partner Name", placeholder="CDC / FAO Tanzania", key="tab5_donor_name")
        d_amt = d2.number_input("Commitment (TZS)", value=0.0, step=100_000_000.0, key="tab5_donor_amt")
        d_focus = d3.text_input("Focus Area", placeholder="32 AST Labs / One Health Surveillance", key="tab5_donor_focus")
        if st.button("Add Donor Commitment", key="tab5_add_donor") and d_name.strip():
            c = get_conn(DB_PATH)
            c.execute(
                "INSERT INTO donor_config(donor_name,commitment_tzs,focus_area,active,updated_at) VALUES(?,?,?,1,?)",
                (d_name.strip(), float(d_amt), d_focus.strip(), datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            )
            c.commit()
            c.close()
            log_audit(usr["u"], "ADD_DONOR", f"{d_name}: {d_amt:,.0f} TZS")
            st.rerun()
        if not donor_df.empty:
            st.dataframe(donor_df, use_container_width=True)
            if st.button("Clear All Donor Entries", key="tab5_clear_donors"):
                c = get_conn(DB_PATH)
                c.execute("DELETE FROM donor_config")
                c.commit()
                c.close()
                st.rerun()

    st.subheader("3. Password Management & Audit Snapshot")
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
        if b_col2.button("Re-Seed Starter Accounts", key="tab5_reseed_btn"):
            c = get_conn(DB_PATH)
            seed_starter_auth_users(c.cursor(), overwrite=True)
            c.commit()
            c.close()
            log_audit(usr["u"], "RESEED_AUTH_USERS", "Re-seeded starter accounts with fresh salted hashes")
            st.success("Starter accounts re-seeded.")
            st.rerun()

    if os.path.exists(DB_PATH):
        with open(DB_PATH, "rb") as dbf:
            st.download_button("🗄️ Download Live SQLite Snapshot (.db)", dbf.read(), "tanzania_35_hospitals_v2_snapshot.db", key="dl_db_btn")
    st.dataframe(audit_df, use_container_width=True)

with tab6:
    st.subheader("1. Master One Health HTA & Research Protocol Matrix (Modules A, B & C)")
    st.caption("Aligned with Tanzania Policy Guidelines for Implementing Antimicrobial Stewardship (June 2020)")
    st.dataframe(RESEARCH_PROTOCOL_MATRIX, use_container_width=True)

    st.subheader("2. Activity-Based Costing (ABC) Template — Live Facility & Sector Editor")
    st.caption(f"Current Annual ABC Bottom-Up Total: **TZS {abc_total_tzs:,.0f}** ({format_compact_money(abc_total_tzs / max(1.0, fx), fx, curr)})")
    edited_abc = st.data_editor(
        abc_df[["category", "guideline_ref", "resource_item", "annual_units", "unit_cost_tzs", "budget_holder", "target_module"]],
        num_rows="dynamic",
        use_container_width=True,
        key="tab6_abc_editor",
    )
    if st.button("Save Activity-Based Costing (ABC) Table", type="primary", key="tab6_save_abc"):
        c = get_conn(DB_PATH)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        c.execute("DELETE FROM abc_costing")
        for r in edited_abc.itertuples(index=False):
            if str(r.category).strip():
                c.execute(
                    "INSERT INTO abc_costing(category,guideline_ref,resource_item,annual_units,unit_cost_tzs,budget_holder,target_module,updated_at) VALUES(?,?,?,?,?,?,?,?)",
                    (str(r.category), str(r.guideline_ref), str(r.resource_item), float(r.annual_units), float(r.unit_cost_tzs), str(r.budget_holder), str(r.target_module), now),
                )
        c.commit()
        c.close()
        log_audit(usr["u"], "UPDATE_ABC_COSTING", "Updated One Health Activity-Based Costing table")
        st.success("ABC Costing saved — reflected in Excel Dossier & Policy Brief!")
        st.rerun()

    st.subheader("3. Annex II: Health Facility Core Elements for AMS (28-Indicator Readiness Tracker)")
    a2_fac = facs_df["name"].iloc[0] if scope == "ALL FACILITIES" else scope
    if scope == "ALL FACILITIES":
        a2_fac = st.selectbox("Select Facility to Edit Annex II Readiness", facs_df["name"].tolist(), key="tab6_a2_fac")
    fac_a2_view = annex2_df[annex2_df["fac"] == a2_fac].copy()
    impl_cnt = int((fac_a2_view["status"] == "Implemented").sum())
    st.progress(impl_cnt / max(1, len(fac_a2_view)), text=f"{a2_fac}: {impl_cnt}/{len(fac_a2_view)} Core Indicators Implemented ({impl_cnt/max(1,len(fac_a2_view))*100:.0f}%)")
    edited_a2 = st.data_editor(
        fac_a2_view[["indicator_id", "domain", "indicator_text", "status"]],
        column_config={
            "status": st.column_config.SelectboxColumn("Implementation Status", options=["Implemented", "Partial", "Planned"], required=True)
        },
        disabled=["indicator_id", "domain", "indicator_text"],
        use_container_width=True,
        key=f"tab6_a2_editor_{a2_fac}",
    )
        
    if st.button("Save Annex II Readiness Status", key="tab6_save_a2"):
        c = get_conn(DB_PATH)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for r in edited_a2.itertuples(index=False):
            c.execute(
                "UPDATE annex2_readiness SET status=?, updated_at=? WHERE fac=? AND indicator_id=?",
                (str(r.status), now, a2_fac, str(r.indicator_id)),
            )
        c.commit()
        c.close()
        log_audit(usr["u"], "UPDATE_ANNEX2", f"Updated Annex II readiness for {a2_fac}")
        st.success(f"Annex II Core Elements updated for {a2_fac}!")
        st.rerun()

with tab7:
    st.subheader("Automated Policy Brief for the National AMR Multi-Sectoral Coordinating Committee (MCC)")
    brief_md = f"""# POLICY BRIEF: Maximizing the Economic Return of Tanzania’s Antimicrobial Stewardship (AMS) Guidelines Through a One Health HTA Approach

**Prepared for:** National AMR Multi-Sectoral Coordinating Committee (MCC), MoH, PO-RALG, MLF, MoA, PMO-One Health, and NEMC  
**Scope Evaluated:** `{scope}` | **Sector Focus:** `{sector_filter}` | **Pathogen / Drug:** `{bug_filter}` / `{drug_filter}` | **Date:** {datetime.now().strftime("%Y-%m-%d")}  
**Selected Intervention Package:** **{pkg}** (`{target_module}`)  
**Guideline Reference:** *{pillar_ref}*

---

### 1. The Policy & Economic Problem
* **Baseline AMR Burden in Scope:** Across **{dt['total_isolates']:,}** tested isolates in **{scope}**, **{dt['p_r']*100:.1f}%** ({dt['tot_r']:,}) are Resistant (R), **{dt['p_i']*100:.1f}%** ({dt['tot_i']:,}) are Intermediate (I), and **{dt['p_s']*100:.1f}%** ({dt['tot_s']:,}) are Susceptible (S).
* **System Bottlenecks (2020 AMS Situational Analysis):** High empirical broad-spectrum prescribing, AST reagent stock-out risk (**{stockout_prob*100:.0f}%** modeled), non-prescription retail dispensing at ADDOs (adding **{format_compact_money(dt['addo_oop_usd'], fx, curr)}/case** in failed OTC repeat-visit OOP costs), and poultry farmer self-treatment (up to 90%) amplify cross-sectoral resistance transmission.
* **Facility Readiness:** Current Annex II Core Element implementation across `{scope}` stands at **{a2_impl_pct:.1f}%**.

### 2. One Health HTA & Cost-Effectiveness Findings (10-Year Horizon)
* **Clinical & Survival Impact:** Implementing **{pkg}** reduces acute case-fatality risk from **{dt['expected_cfr']*100:.1f}%** toward **{base['cfr1']:.1f}%**, averting an estimated **{base['av']:,.0f}** deaths and generating **{base['eff']:,.1f} {met}**.
* **Incremental Cost-Effectiveness (CUA & PSA):**
  * **10-Year Discounted (3%) Incremental Cost (Δ C):** **{kpi_dc_exact}**
  * **Incremental Cost-Effectiveness Ratio (ICER):** **{kpi_icer_exact}** per {met[:-8] if met.endswith('Averted') else 'QALY'}
  * **Probability Cost-Effective at WTP (\${wtp_usd:,.0f}/unit):** **{prob_ce:.1f}%** — **Verdict: {verdict_short}**
* **Broader STEDI / STRIDES & MCDA Value:**
  * **Total Attributed STEDI/STRIDES Value:** **{format_compact_money(stedi_df['Attributed_Value_USD'].sum(), fx, curr)}** (capturing *Transmission*, *Enablement*, *Spectrum*, *Diversity*, and *Insurance* externalities).
  * **Cross-Sectoral MCC MCDA Score:** **{mcda_df['Weighted_Points'].sum():.1f} / 100**.

### 3. Budget Impact & Cross-Ministerial Financing Split
* **10-Year Nominal Gross Budget Impact:** **{format_compact_money(base['gross10_nom'], fx, curr)}** (**{fiscal_pct:.1f}%** of the TZS {nap_env_tzs/1e9:.2f}B NAP-AMR reference envelope).
* **Annual Bottom-Up Activity-Based Costing (ABC) Benchmark:** **TZS {abc_total_tzs:,.0f}** per facility/cluster unit.
* **Recommended Multi-Payer Allocation (Net of TZS {donor_total_tzs:,.0f} Donor Co-Financing):**
  * **MoH & PO-RALG ({moh_pct:.0f}%):** TZS {net_domestic_tzs * moh_pct / 100:,.0f} (Hospital MTCs, NHLQATC, MSD reagent ring-fencing)
  * **NHIF ({nhif_pct:.0f}%):** TZS {net_domestic_tzs * nhif_pct / 100:,.0f} (Reimbursement for AST-guided therapy & surgical prophylaxis compliance)
  * **MLF, MoA & NEMC ({onehealth_min_pct:.0f}%):** TZS {net_domestic_tzs * onehealth_min_pct / 100:,.0f} (Feed growth-promoter ban enforcement, CVL/TVLA surveillance, effluent control)
  * **Private Sector / ADDOs / OOP ({oop_pct:.0f}%):** TZS {net_domestic_tzs * oop_pct / 100:,.0f}

### 4. Actionable Recommendations for Line Ministries
1. **MoH & PO-RALG (Module A — Hospital AMS):** Mandate dedicated AMS budget lines in hospital plans (Annex II Core Indicator 3), enforcing 48–72 hour antimicrobial time-outs, IV-to-oral switch, and WHO AWaRe Watch/Reserve pre-authorization.
2. **MSD, TMDA & TPRI (Module B — Diagnostics & Supply Chain):** Ring-fence revolving funds for culture/AST reagents across the 32 national/zonal/referral laboratories and operationalize the national AMU tracking database (Section 4.4).
3. **MLF, MoA & NEMC (Module C — Livestock Feed & Environment):** Enforce prohibitions on antimicrobials as growth promoters in animal feeds (Section 4.2), issue veterinary Standard Treatment Guidelines, and enforce farm withdrawal periods and hospital/abattoir effluent standards.
"""
    st.markdown('<div class="brief-box">', unsafe_allow_html=True)
    st.markdown(brief_md)
    st.markdown('</div>', unsafe_allow_html=True)

    b_dl1, b_dl2 = st.columns(2)
    b_dl1.download_button(
        "📄 Download MCC Policy Brief (.md)",
        brief_md.encode("utf-8"),
        f"MCC_OneHealth_AMR_Policy_Brief_{scope.replace(' ', '_')}.md",
        mime="text/markdown",
        key="dl_brief_md",
    )
    html_brief = (
        "<html><head><meta charset='utf-8'><title>MCC Policy Brief</title>"
        "<style>body{font-family:Arial,sans-serif;max-width:900px;margin:30px auto;line-height:1.55;color:#0f2421;}"
        "h1,h3{color:#093d33;}</style></head><body><pre style='white-space:pre-wrap;font-family:inherit;'>"
        + brief_md
        + "</pre></body></html>"
    )
    b_dl2.download_button(
        "🌐 Download Printable Policy Brief (.html)",
        html_brief.encode("utf-8"),
        f"MCC_OneHealth_AMR_Policy_Brief_{scope.replace(' ', '_')}.html",
        mime="text/html",
        key="dl_brief_html",
    )
