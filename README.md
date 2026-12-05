# Remote Work Intelligence Analysis (2020–2021)

An end-to-end data cleaning, exploratory analysis, and interactive Streamlit dashboard project examining remote work adoption, post-COVID employee preferences, self-reported productivity, barriers, and employer hybrid policies across the 2020 and 2021 Remote Work Surveys (`n = 3,019` combined responses).

---

## Project Structure

```text
remote_work_intelligence_analysis/
├── data/
│   ├── 2020_rws_clean.csv          # Cleaned 2020 Remote Work Survey dataset (n = 1,507)
│   └── 2021_rws_clean.csv          # Cleaned 2021 Remote Work Survey dataset (n = 1,512)
├── dashboard/
│   ├── app.py                      # Multi-page interactive Streamlit dashboard
│   └── validate.py                 # Independent KPI & denominator verification script
├── notebooks/                      # Data cleaning & exploratory analysis notebooks
├── requirements.txt                # Python dependencies
└── README.md                       # Project documentation & validation summary
```

---

## Dashboard Overview

The Streamlit application (`dashboard/app.py`) organizes findings across **five interactive pages** with global sidebar filters for **Survey Year**, **Location (Metro / Regional)**, **Organisation Size**, and **Occupation Group**:

1. **Remote Work Overview:** Top-line respondent KPIs, remote-working participation distributions, post-COVID remote work preferences, and occupation/industry breakdowns.
2. **Remote Work Preferences:** Side-by-side comparison of actual reported remote time vs. preferred post-COVID remote time across survey years, Metro vs. Regional locations, organisation sizes, and industries.
3. **Productivity & Employee Experience:** Self-reported hourly productivity distributions (2020 vs. 2021), organizational support and satisfaction indicators, collaboration perceptions, and daily time allocation comparing workplace days against remote days.
4. **Remote Work Barriers:** 2020 Best-Worst Scaling rankings (most vs. least significant barriers), demographic barrier comparisons, and 2021 6-month improvement vs. deterioration trajectories among affected workers.
5. **Employer Policies & Hybrid Work (2021):** Post-COVID policy updates, employee policy sentiment, required workplace attendance mandates, and actual vs. preferred split-day hybrid work frequency.

---

## Setup & Installation

### 1. Clone the Repository
```bash
git clone https://github.com<your-username>/remote_work_intelligence_analysis.git
cd remote_work_intelligence_analysis
```

### 2. Create a Virtual Environment & Install Dependencies
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
pip freeze > requirements.txt
```

### 3. Run the Streamlit Dashboard
```bash
streamlit run dashboard/app.py
```

### 4. Run the Validation Script
```bash
python dashboard/validate.py
```

---

## Key Analytical Findings

* **Sustained Demand for Remote Work:** Across both survey waves, **93.1%** of valid respondents (`93.5%` in 2020; `92.7%` in 2021) prefer to work remotely at least part of the time after COVID-19.
* **Self-Reported Productivity & Time Savings:** The majority of respondents report equal or higher hourly productivity when working remotely, while 2021 time-use logs highlight substantial reductions in daily commuting/preparation time on remote days.
* **Social Isolation & Collaboration Remain Key Friction Points:** In both 2020 Best-Worst rankings and 2021 6-month trajectories, *feeling left out/isolated* and *difficulty collaborating remotely* rank among the most persistent barriers.
* **Positive Reception to Updated Employer Policies:** In 2021, **72.9%** of respondents reported that their employer had updated its remote work policy, and **69.5%** expressed positive sentiment toward their employer's policy (`10.8%` negative).

---

## Dashboard Validation & Methodology (Task 8)

Independent verification (`dashboard/validate.py`) confirmed that all dashboard KPIs, filter subsets, and percentage denominators match the cleaned datasets:

1. **Sample Counts & Year Filters:** 2020 (`n = 1,507`) and 2021 (`n = 1,512`) subsets sum cleanly to `3,019` combined respondents.
2. **Post-COVID Remote Work Preference:** Excluding `136` missing responses in 2020 (`n = 2,883` valid respondents), `93.1%` of respondents (`93.5%` in 2020; `92.7%` in 2021) prefer working remotely at least part of the time.
3. **Employer Policy & Sentiment (2021):** `72.9%` (`n = 1,512`) reported updated employer policies, and `69.5%` reported positive sentiment (`10.8%` negative).
4. **Skip-Logic & Conditional Denominators:**
   * Split-day hybrid frequency excludes `591` skip-logic `NaN` records (`n = 921` valid), avoiding an artificial `39.1%` inflation in non-participation.
   * 2021 barrier trajectories exclude `"Not a barrier for me"` so percentages reflect affected workers (e.g., `12.4%` worsened among `1,108` affected workers for caring responsibilities vs. `9.1%` unconditioned).
5. **Cross-Year Wording & Reference Period Caveats:**
   * The 2020 and 2021 surveys represent independent cross-sectional samples rather than a matched longitudinal panel.
   * Participation reference periods differ: *"in the last 3 months"* (2020) vs. *"in the last quarter of 2020"* (2021).
   * Barrier modules changed from Best-Worst Scaling (2020) to 6-month improvement/deterioration ratings (2021), and extreme productivity wording shifted slightly from *"or less"* (2020) to *"or worse"* (2021).

### Author
Tessy Odiley | AnalystLab Africa
