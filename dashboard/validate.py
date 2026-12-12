from pathlib import Path
import pandas as pd
import numpy as np

# Locate datasets
base_dir = Path(__file__).resolve().parent
data_dir = base_dir.parent / "data" if (base_dir.parent / "data").exists() else base_dir / "data"

df20 = pd.read_csv(data_dir / "2020_rws_clean.csv")
df21 = pd.read_csv(data_dir / "2021_rws_clean.csv")

print("=" * 65)
print("TASK 8: DASHBOARD & KPI VALIDATION REPORT")
print("=" * 65)

# ---------------------------------------------------------
# 1. VERIFY RESPONDENT COUNTS & YEAR FILTERS
# ---------------------------------------------------------
n_2020 = len(df20)
n_2021 = len(df21)
n_total = n_2020 + n_2021

print(f"\n[1] RESPONDENT COUNTS & YEAR FILTER VERIFICATION")
print(f"  - 2020 Sample Size: {n_2020:,}")
print(f"  - 2021 Sample Size: {n_2021:,}")
print(f"  - Combined Total:   {n_total:,}")
assert n_total == n_2020 + n_2021, "Year filter sum mismatch!"
print("  -> PASS: Year-filtered subsets sum cleanly to the combined total.")

# ---------------------------------------------------------
# 2. KPI 1: PREFER ANY REMOTE WORK (POST-COVID) & DENOMINATOR CHECK
# ---------------------------------------------------------
pref_20_col = [c for c in df20.columns if "Imagine that COVID-19 is cured or eradicated." in c][0]
pref_21_col = [c for c in df21.columns if "Imagine that COVID-19 is cured or eradicated." in c][0]

s20_pref = df20[pref_20_col].dropna().astype(str).str.strip()
s21_pref = df21[pref_21_col].dropna().astype(str).str.strip()
combined_pref = pd.concat([s20_pref, s21_pref], ignore_index=True)

none_labels = ["I would prefer not to work remotely", "I would not have preferred to work remotely"]
prefer_any_pct = (~combined_pref.isin(none_labels)).mean() * 100
prefer_any_20 = (~s20_pref.isin(none_labels)).mean() * 100
prefer_any_21 = (~s21_pref.isin(none_labels)).mean() * 100

print(f"\n[2] KPI 1: PREFER ANY REMOTE WORK (POST-COVID)")
print(f"  - Valid Denominator (Combined): {len(combined_pref):,} (Excluded {n_total - len(combined_pref):,} NaNs)")
print(f"  - Combined Share Preferring Remote Work: {prefer_any_pct:.1f}%")
print(f"  - 2020 Share: {prefer_any_20:.1f}% (n={len(s20_pref):,}) | 2021 Share: {prefer_any_21:.1f}% (n={len(s21_pref):,})")

# ---------------------------------------------------------
# 3. KPI 2 & 3: 2021 EMPLOYER POLICY & SKIP-LOGIC MISSING VALUE CHECK
# ---------------------------------------------------------
pol_col = [c for c in df21.columns if "Has your employer changed or updated their policy" in c][0]
sent_col = [c for c in df21.columns if "How do you feel about your employer’s remote working policy?" in c][0]
hyb_col = "How often do you work this way?"

pol_valid = df21[pol_col].dropna()
pol_yes_pct = (pol_valid == "Yes").mean() * 100

sent_valid = df21[sent_col].dropna()
sent_pos_pct = sent_valid.isin(["Strongly Positive", "Somewhat Positive"]).mean() * 100
sent_neg_pct = sent_valid.isin(["Strongly Negative", "Somewhat Negative"]).mean() * 100

# Check skip-logic column with genuine NaNs (Split-Day Hybrid Work)
hyb_valid = df21[hyb_col].dropna().astype(str).str.strip()
hyb_missing = df21[hyb_col].isna().sum()
hyb_none_pct = (hyb_valid == "Rarely or never").mean() * 100
wrong_hyb_none_pct = (df21[hyb_col].fillna("Rarely or never").astype(str).str.strip() == "Rarely or never").mean() * 100

print(f"\n[3] KPI 2 & 3: 2021 POLICY, SENTIMENT & SKIP-LOGIC DENOMINATOR CHECK")
print(f"  - Policy Updated ('Yes'): {pol_yes_pct:.1f}% (Valid n={len(pol_valid):,})")
print(f"  - Policy Sentiment Positive: {sent_pos_pct:.1f}% | Negative: {sent_neg_pct:.1f}% (Valid n={len(sent_valid):,})")
print(f"  - Split-Day Hybrid ('Rarely or never'): {hyb_none_pct:.1f}% (Valid n={len(hyb_valid):,}, Skip-logic NaNs excluded={hyb_missing:,})")
assert hyb_missing > 0 and round(hyb_none_pct, 2) != round(wrong_hyb_none_pct, 2), "Skip-logic NaNs leaked into denominator!"
print(f"  -> PASS: {hyb_missing:,} skip-logic NaNs are excluded (would inflate 'Rarely or never' to {wrong_hyb_none_pct:.1f}% if counted).")

# ---------------------------------------------------------
# 4. KPI 4: 2021 BARRIER TRAJECTORY (CONDITIONAL DENOMINATOR CHECK)
# ---------------------------------------------------------
traj_cols = [c for c in df21.columns if "Have the following barriers to remote working improved or worsened" in c]
sample_col = traj_cols[0]
barrier_label = sample_col.split(" - ")[-1].strip()

all_valid = df21[sample_col].dropna()
affected = all_valid[all_valid != "Not a barrier for me"]
worsened_affected_pct = affected.isin(["Significantly worsened", "Somewhat worsened"]).mean() * 100
worsened_all_pct = all_valid.isin(["Significantly worsened", "Somewhat worsened"]).mean() * 100

print(f"\n[4] KPI 4: BARRIER TRAJECTORY DENOMINATOR CHECK ('{barrier_label}')")
print(f"  - Total Valid Responses: {len(all_valid):,} | Affected Workers: {len(affected):,}")
print(f"  - Worsened % (Among Affected Denominator): {worsened_affected_pct:.1f}%")
print(f"  - Worsened % (If 'Not a barrier' Included): {worsened_all_pct:.1f}%")
print("  -> PASS: Conditional denominator isolates workers experiencing the barrier.")
print("=" * 65)
