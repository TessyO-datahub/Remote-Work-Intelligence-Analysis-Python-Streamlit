from pathlib import Path
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

st.set_page_config(
    page_title="Remote Work Intelligence Dashboard",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------------------------------------------------
# 1. DATA LOADING & PREPARATION (CACHED)
# ---------------------------------------------------------
@st.cache_data
def load_and_prep_data():
    data_dir = Path(__file__).resolve().parent.parent / "data"
    path_2020 = data_dir / "2020_rws_clean.csv" if (data_dir / "2020_rws_clean.csv").exists() else Path("2020_rws_clean.csv")
    path_2021 = data_dir / "2021_rws_clean.csv" if (data_dir / "2021_rws_clean.csv").exists() else Path("2021_rws_clean.csv")

    df20 = pd.read_csv(path_2020)
    df21 = pd.read_csv(path_2021)

    def clean_common(df, year):
        out = pd.DataFrame()
        out["Response_ID"] = df["Response ID"]
        # Store Survey_Year as string so Plotly renders clustered bars instead of continuous color scales
        out["Survey_Year"] = str(year)
        out["Gender"] = df["Gender"].fillna("Unknown")
        out["Industry"] = df["Industry"].str.replace(" Services", "", regex=False).fillna("Unknown")
        out["Organisation_Size"] = df["Organisation_Size"].fillna("Unknown")
        out["Metro_Regional"] = df["Metro_Regional"].fillna("Unknown")
        out["Occupation_Group"] = df["Occupation_Group"].fillna("Unknown")

        # Comparable Post-COVID Preference Question
        pref_col = [c for c in df.columns if "Imagine that COVID-19 is cured or eradicated." in c][0]
        out["Preferred_Post_COVID"] = df[pref_col].astype(str).str.strip().replace("nan", np.nan)

        # Comparable Self-Reported Productivity Question
        prod_col = [c for c in df.columns if "Roughly how productive are you, each hour, when you work remotely?" in c][0]
        out["Self_Reported_Productivity"] = df[prod_col].astype(str).str.strip().replace("nan", np.nan)

        # Comparable Remote Work Participation: "last 3 months" (2020) vs "last quarter of 2020" (2021)
                # Comparable Remote Work Participation: "last 3 months" (2020) vs "last quarter" (2021)
        if year == 2020:
            part_col = [c for c in df.columns if "spend remote working in the last 3 months?" in c][0]
        else:
            q_cols = [c for c in df.columns if "last quarter" in c.lower() and "remote" in c.lower()]
            if not q_cols:
                q_cols = [c for c in df.columns if "spent working remotely" in c.lower()]
            part_col = q_cols[0]
        out["Reported_Remote_Time"] = df[part_col].astype(str).str.strip().replace("nan", np.nan)

        return out

    common_20 = clean_common(df20, 2020)
    common_21 = clean_common(df21, 2021)
    df_combined = pd.concat([common_20, common_21], ignore_index=True)

    # Standardize percentage labels for consistent categorical ordering
    pct_map = {
        "I would prefer not to work remotely": "0%",
        "I would not have preferred to work remotely": "0%",
        "Rarely or never": "0% / Rarely",
        "Less than 10% of my time": "<10%",
        "10": "10%", "20": "20%", "30": "30%", "40": "40%",
        "50": "50%",
        "50 - I spent about half of my time remote working": "50%",
        "50% - I spent about half of my time remote working": "50%",
        "50% - About half of my time": "50%",
        "60": "60%", "70": "70%", "80": "80%", "90": "90%",
        "100": "100%",
        "100% - I spent all of my time remote working": "100%",
        "100% - All of my time": "100%",
    }
    for col in ["Preferred_Post_COVID", "Reported_Remote_Time"]:
        df_combined[col] = df_combined[col].replace(pct_map)

    # Merge the slightly different 2020 vs 2021 wording for -50% productivity and shorten labels
    prod_map = {
        "I'm 50% less productive when working remotely (or less)": "-50% or less",
        "I'm 50% less productive when working remotely (or worse)": "-50% or less",
        "I'm 40% less productive when working remotely": "-40% less",
        "I'm 30% less productive when working remotely": "-30% less",
        "I'm 20% less productive when working remotely": "-20% less",
        "I'm 10% less productive when working remotely": "-10% less",
        "My productivity is about same when I work remotely": "About the same (0%)",
        "I'm 10% more productive when working remotely": "+10% more",
        "I'm 20% more productive when working remotely": "+20% more",
        "I'm 30% more productive when working remotely": "+30% more",
        "I'm 40% more productive when working remotely": "+40% more",
        "I'm 50% more productive when working remotely (or more)": "+50% or more",
    }
    df_combined["Self_Reported_Productivity"] = (
        df_combined["Self_Reported_Productivity"]
        .str.replace("’", "'", regex=False)
        .replace(prod_map)
    )

    return df20, df21, df_combined

df2020, df2021, df_all = load_and_prep_data()

# ---------------------------------------------------------
# 2. SIDEBAR NAVIGATION & GLOBAL FILTERS
# ---------------------------------------------------------
st.sidebar.title("Navigation")
page = st.sidebar.radio(
    "Select Dashboard Page:",
    [
        "1. Remote Work Overview",
        "2. Remote Work Preferences",
        "3. Productivity & Experience",
        "4. Remote Work Barriers",
        "5. Employer Policies & Hybrid Work"
    ]
)

st.sidebar.markdown("---")
st.sidebar.header("Global Filters")

selected_years = st.sidebar.multiselect(
    "Survey Year",
    options=["2020", "2021"],
    default=["2020", "2021"]
)

selected_metro = st.sidebar.multiselect(
    "Location (Metro / Regional)",
    options=sorted(df_all["Metro_Regional"].unique()),
    default=sorted(df_all["Metro_Regional"].unique())
)

selected_org = st.sidebar.multiselect(
    "Organisation Size",
    options=sorted(df_all["Organisation_Size"].unique()),
    default=sorted(df_all["Organisation_Size"].unique())
)

selected_occ = st.sidebar.multiselect(
    "Occupation Group",
    options=sorted(df_all["Occupation_Group"].unique()),
    default=sorted(df_all["Occupation_Group"].unique())
)

# Helper to filter any dataframe consistently
def apply_filters(df, include_year=True):
    mask = (
        df["Metro_Regional"].fillna("Unknown").isin(selected_metro) &
        df["Organisation_Size"].fillna("Unknown").isin(selected_org) &
        df["Occupation_Group"].fillna("Unknown").isin(selected_occ)
    )
    if include_year and "Survey_Year" in df.columns:
        mask = mask & df["Survey_Year"].isin(selected_years)
    return df[mask]

filtered_all = apply_filters(df_all, include_year=True)
f20 = apply_filters(df2020, include_year=False) if "2020" in selected_years else df2020.iloc[0:0]
f21 = apply_filters(df2021, include_year=False) if "2021" in selected_years else df2021.iloc[0:0]

# Shared ordering & colors
part_order = ["0% / Rarely", "<10%", "10%", "20%", "30%", "40%", "50%", "60%", "70%", "80%", "90%", "100%"]
pref_order = ["0%", "<10%", "10%", "20%", "30%", "40%", "50%", "60%", "70%", "80%", "90%", "100%"]
year_colors = {"2020": "#7FB3D5", "2021": "#1B4F72"}

# ---------------------------------------------------------
# HEADER & METHODOLOGICAL NOTE
# ---------------------------------------------------------
st.title("Remote Work Intelligence Dashboard (2020–2021)")
st.caption(
    "Note: The 2020 and 2021 datasets represent separate cross-sectional survey samples rather than a matched panel study. "
    "Percentages exclude missing/non-applicable responses from the denominator."
)

if filtered_all.empty:
    st.warning("No records match your current filter selection. Please adjust the sidebar filters.")
    st.stop()

# ---------------------------------------------------------
# PAGE 1: REMOTE WORK OVERVIEW
# ---------------------------------------------------------
if page == "1. Remote Work Overview":
    st.header("1. Remote Work Overview")

    col1, col2, col3, col4 = st.columns(4)
    total_resp = len(filtered_all)
    resp_2020 = len(filtered_all[filtered_all["Survey_Year"] == "2020"])
    resp_2021 = len(filtered_all[filtered_all["Survey_Year"] == "2021"])

    valid_pref = filtered_all["Preferred_Post_COVID"].dropna()
    prefer_any_remote = (valid_pref != "0%").mean() * 100 if len(valid_pref) > 0 else 0

    col1.metric("Total Survey Respondents", f"{total_resp:,}")
    col2.metric("2020 Respondents", f"{resp_2020:,}")
    col3.metric("2021 Respondents", f"{resp_2021:,}")
    col4.metric("Prefer Any Remote Work", f"{prefer_any_remote:.1f}%")

    st.markdown("---")
    c1, c2 = st.columns(2)

    with c1:
        st.subheader("Reported Remote-Working Participation")
        part_df = (
            filtered_all.dropna(subset=["Reported_Remote_Time"])
            .groupby(["Survey_Year", "Reported_Remote_Time"])
            .size().reset_index(name="Count")
        )
        part_df["Percentage"] = part_df.groupby("Survey_Year")["Count"].transform(lambda x: x / x.sum() * 100)
        fig_part = px.bar(
            part_df, x="Reported_Remote_Time", y="Percentage", color="Survey_Year",
            barmode="group", text_auto=".1f", color_discrete_map=year_colors,
            category_orders={"Reported_Remote_Time": part_order, "Survey_Year": ["2020", "2021"]},
            labels={"Reported_Remote_Time": "Reported Remote Time", "Percentage": "% of Valid Respondents", "Survey_Year": "Year"}
        )
        fig_part.update_xaxes(type="category")
        fig_part.update_traces(textposition="outside")
        st.plotly_chart(fig_part, use_container_width=True)
        st.caption("Reference periods: 'Last 3 months' in 2020 vs. 'Last quarter of 2020' in 2021.")

    with c2:
        st.subheader("Preferred Future Remote Work (Post-COVID)")
        pref_df = (
            filtered_all.dropna(subset=["Preferred_Post_COVID"])
            .groupby(["Survey_Year", "Preferred_Post_COVID"])
            .size().reset_index(name="Count")
        )
        pref_df["Percentage"] = pref_df.groupby("Survey_Year")["Count"].transform(lambda x: x / x.sum() * 100)
        fig_pref = px.bar(
            pref_df, x="Preferred_Post_COVID", y="Percentage", color="Survey_Year",
            barmode="group", text_auto=".1f", color_discrete_map=year_colors,
            category_orders={"Preferred_Post_COVID": pref_order, "Survey_Year": ["2020", "2021"]},
            labels={"Preferred_Post_COVID": "Preferred Remote Time", "Percentage": "% of Valid Respondents", "Survey_Year": "Year"}
        )
        fig_pref.update_xaxes(type="category")
        fig_pref.update_traces(textposition="outside")
        st.plotly_chart(fig_pref, use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        st.subheader("Distribution by Occupation Group")
        occ_df = filtered_all["Occupation_Group"].value_counts().reset_index()
        occ_df.columns = ["Occupation_Group", "Count"]
        fig_occ = px.bar(
            occ_df, x="Count", y="Occupation_Group",
            orientation="h", text_auto=True, color_discrete_sequence=["#1B4F72"]
        )
        fig_occ.update_layout(
            yaxis={"categoryorder": "total ascending"},
            xaxis={"range": [0, occ_df["Count"].max() * 1.15]}
        )
        fig_occ.update_traces(textposition="outside", cliponaxis=False)
        st.plotly_chart(fig_occ, use_container_width=True)

    with c4:
        st.subheader("Top 10 Industries Represented")
        ind_df = filtered_all["Industry"].value_counts().head(10).reset_index()
        ind_df.columns = ["Industry", "Count"]
        fig_ind = px.bar(
            ind_df, x="Count", y="Industry",
            orientation="h", text_auto=True, color_discrete_sequence=["#2E86C1"]
        )
        fig_ind.update_layout(
            yaxis={"categoryorder": "total ascending"},
            xaxis={"range": [0, ind_df["Count"].max() * 1.15]}
        )
        fig_ind.update_traces(textposition="outside", cliponaxis=False)
        st.plotly_chart(fig_ind, use_container_width=True)


# ---------------------------------------------------------
# PAGE 2: REMOTE WORK PREFERENCES
# ---------------------------------------------------------
elif page == "2. Remote Work Preferences":
    st.header("2. Remote Work Preferences")

    st.subheader("Reported vs. Preferred Remote-Working Time Across Survey Years")
    c1, c2 = st.columns(2)

    with c1:
        rep_df = (
            filtered_all.dropna(subset=["Reported_Remote_Time"])
            .groupby(["Survey_Year", "Reported_Remote_Time"])
            .size().reset_index(name="Count")
        )
        rep_df["Percentage"] = rep_df.groupby("Survey_Year")["Count"].transform(lambda x: x / x.sum() * 100)
        fig_rep = px.bar(
            rep_df, x="Reported_Remote_Time", y="Percentage", color="Survey_Year",
            barmode="group", text_auto=".1f", title="Reported Remote Time (Actual)",
            color_discrete_map=year_colors,
            category_orders={"Reported_Remote_Time": part_order, "Survey_Year": ["2020", "2021"]},
            labels={"Reported_Remote_Time": "Reported Remote Time", "Percentage": "% of Valid Respondents", "Survey_Year": "Year"}
        )
        fig_rep.update_xaxes(type="category")
        st.plotly_chart(fig_rep, use_container_width=True)

    with c2:
        pref_yr = (
            filtered_all.dropna(subset=["Preferred_Post_COVID"])
            .groupby(["Survey_Year", "Preferred_Post_COVID"])
            .size().reset_index(name="Count")
        )
        pref_yr["Percentage"] = pref_yr.groupby("Survey_Year")["Count"].transform(lambda x: x / x.sum() * 100)
        fig_pref_yr = px.bar(
            pref_yr, x="Preferred_Post_COVID", y="Percentage", color="Survey_Year",
            barmode="group", text_auto=".1f", title="Preferred Remote Time (Post-COVID)",
            color_discrete_map=year_colors,
            category_orders={"Preferred_Post_COVID": pref_order, "Survey_Year": ["2020", "2021"]},
            labels={"Preferred_Post_COVID": "Preferred Remote Time", "Percentage": "% of Valid Respondents", "Survey_Year": "Year"}
        )
        fig_pref_yr.update_xaxes(type="category")
        st.plotly_chart(fig_pref_yr, use_container_width=True)

    st.markdown("---")
    tier_map = {
        "0%": "0% (None)",
        "<10%": "1–20% (Minimal)", "10%": "1–20% (Minimal)", "20%": "1–20% (Minimal)",
        "30%": "30–40% (1–2 Days/Wk)", "40%": "30–40% (1–2 Days/Wk)",
        "50%": "50–60% (Half-Time)", "60%": "50–60% (Half-Time)",
        "70%": "70–100% (Mostly/Fully)", "80%": "70–100% (Mostly/Fully)",
        "90%": "70–100% (Mostly/Fully)", "100%": "70–100% (Mostly/Fully)",
    }
    tier_order = ["0% (None)", "1–20% (Minimal)", "30–40% (1–2 Days/Wk)", "50–60% (Half-Time)", "70–100% (Mostly/Fully)"]
    tier_colors = {
        "0% (None)": "#D5D8DC", "1–20% (Minimal)": "#AED6F1",
        "30–40% (1–2 Days/Wk)": "#5DADE2", "50–60% (Half-Time)": "#2E86C1",
        "70–100% (Mostly/Fully)": "#1B4F72",
    }

    df_p2 = filtered_all.dropna(subset=["Preferred_Post_COVID"]).copy()
    df_p2["Preference_Tier"] = df_p2["Preferred_Post_COVID"].replace(tier_map)

    c3, c4 = st.columns(2)
    with c3:
        st.subheader("Preferences by Metro / Regional Classification")
        geo_pref = df_p2.groupby(["Metro_Regional", "Preference_Tier"]).size().reset_index(name="Count")
        geo_pref["Percentage"] = geo_pref.groupby("Metro_Regional")["Count"].transform(lambda x: x / x.sum() * 100)
        fig_geo = px.bar(
            geo_pref, x="Metro_Regional", y="Percentage", color="Preference_Tier",
            barmode="stack", text_auto=".1f",
            category_orders={"Preference_Tier": tier_order}, color_discrete_map=tier_colors,
            labels={"Metro_Regional": "Location", "Preference_Tier": "Preferred Remote Share"}
        )
        st.plotly_chart(fig_geo, use_container_width=True)

    with c4:
        st.subheader("Preferences by Organisation Size")
        org_order = ["Self-employed/Sole Operator", "Between 1 and 4", "Between 5 and 19", "Between 20 and 199", "More than 200"]
        org_pref = df_p2.groupby(["Organisation_Size", "Preference_Tier"]).size().reset_index(name="Count")
        org_pref["Percentage"] = org_pref.groupby("Organisation_Size")["Count"].transform(lambda x: x / x.sum() * 100)
        fig_org = px.bar(
            org_pref, x="Organisation_Size", y="Percentage", color="Preference_Tier",
            barmode="stack", text_auto=".1f",
            category_orders={"Organisation_Size": org_order, "Preference_Tier": tier_order},
            color_discrete_map=tier_colors,
            labels={"Organisation_Size": "Organisation Size", "Preference_Tier": "Preferred Remote Share"}
        )
        st.plotly_chart(fig_org, use_container_width=True)

    st.subheader("Post-COVID Remote Work Preferences by Industry")
    ind_pref = df_p2.groupby(["Industry", "Preference_Tier"]).size().reset_index(name="Count")
    ind_pref["Percentage"] = ind_pref.groupby("Industry")["Count"].transform(lambda x: x / x.sum() * 100)
    top_ind_order = (
        ind_pref[ind_pref["Preference_Tier"] == "70–100% (Mostly/Fully)"]
        .sort_values("Percentage", ascending=True)["Industry"].tolist()
    )
    fig_ind_pref = px.bar(
        ind_pref, y="Industry", x="Percentage", color="Preference_Tier",
        orientation="h", barmode="stack", height=600,
        category_orders={"Industry": top_ind_order, "Preference_Tier": tier_order},
        color_discrete_map=tier_colors,
        labels={"Preference_Tier": "Preferred Remote Share"}
    )
    st.plotly_chart(fig_ind_pref, use_container_width=True)

# ---------------------------------------------------------
# PAGE 3: PRODUCTIVITY & EMPLOYEE EXPERIENCE
# ---------------------------------------------------------
elif page == "3. Productivity & Experience":
    st.header("3. Productivity and Employee Experience")
    st.info("Note: Productivity and workplace experience indicators reflect self-reported perceptions.")

    prod_order = [
        "-50% or less", "-40% less", "-30% less", "-20% less", "-10% less",
        "About the same (0%)",
        "+10% more", "+20% more", "+30% more", "+40% more", "+50% or more"
    ]
    st.subheader("Self-Reported Hourly Productivity (Remote vs. Workplace)")
    prod_df = (
        filtered_all.dropna(subset=["Self_Reported_Productivity"])
        .groupby(["Survey_Year", "Self_Reported_Productivity"])
        .size().reset_index(name="Count")
    )
    prod_df["Percentage"] = prod_df.groupby("Survey_Year")["Count"].transform(lambda x: x / x.sum() * 100)
    
    fig_prod = px.bar(
        prod_df, y="Self_Reported_Productivity", x="Percentage", color="Survey_Year",
        orientation="h", barmode="group", text_auto=".1f", height=520,
        color_discrete_map=year_colors,
        category_orders={"Self_Reported_Productivity": prod_order, "Survey_Year": ["2020", "2021"]},
        labels={"Self_Reported_Productivity": "Self-Reported Productivity", "Percentage": "% of Valid Respondents", "Survey_Year": "Year"}
    )
    fig_prod.update_layout(xaxis={"range": [0, prod_df["Percentage"].max() * 1.15]})
    fig_prod.update_traces(textposition="outside", cliponaxis=False)
    st.plotly_chart(fig_prod, use_container_width=True)

    if not f21.empty:
        st.markdown("---")
        likert_order = ["Strongly disagree", "Somewhat disagree", "Neither agree nor disagree", "Somewhat agree", "Strongly agree"]
        likert_colors = {
            "Strongly disagree": "#E67E22", "Somewhat disagree": "#F5B041",
            "Neither agree nor disagree": "#D5D8DC",
            "Somewhat agree": "#5DADE2", "Strongly agree": "#1B4F72"
        }

        def plot_experience_statements(df_src, keyword_list, title_text):
            matched_cols = [
                c for c in df_src.columns
                if any(k.lower() in c.lower() for k in keyword_list)
                and df_src[c].dropna().isin(likert_order).mean() > 0.5
            ]
            if not matched_cols:
                st.caption(f"No matching Likert items found for {title_text}.")
                return

            rows = []
            for col in matched_cols[:6]:
                raw_label = col.split(" - ")[-1].strip()
                # Wrap labels longer than 42 characters onto two lines for clean left margins
                if len(raw_label) > 42:
                    mid = raw_label.rfind(" ", 0, 42)
                    label = raw_label[:mid] + "<br>" + raw_label[mid+1:] if mid != -1 else raw_label
                else:
                    label = raw_label

                vc = df_src[col].dropna()
                vc = vc[vc.isin(likert_order)].value_counts(normalize=True).mul(100)
                for resp, pct in vc.items():
                    rows.append({"Statement": label, "Response": resp, "Percentage": pct})

            exp_df = pd.DataFrame(rows)
            fig = px.bar(
                exp_df, y="Statement", x="Percentage", color="Response",
                orientation="h", barmode="stack", text_auto=".0f",
                category_orders={"Response": likert_order}, color_discrete_map=likert_colors,
                height=max(320, len(matched_cols[:6]) * 75),
                labels={"Percentage": "% of Valid Respondents", "Statement": ""}
            )
            # Place legend horizontally above the plot so bars span full width
            fig.update_layout(
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title=""),
                xaxis=dict(range=[0, 100]),
                margin=dict(l=10, r=10, t=50, b=30)
            )
            fig.update_traces(insidetextanchor="middle")
            st.plotly_chart(fig, use_container_width=True)

        st.subheader("Organizational Support & Satisfaction (2021)")
        plot_experience_statements(
            f21,
            ["support", "encourag", "well-being", "wellbeing", "satisfied", "feel better on days when i work", "equipment", "manage employees"],
            "Organizational Support & Satisfaction"
        )

        st.subheader("Collaboration & Connection Perceptions (2021)")
        plot_experience_statements(
            f21,
            ["collaborat", "team", "communicat", "colleague", "connect", "isolat"],
            "Collaboration & Connection Perceptions"
        )


        st.markdown("---")
        st.subheader("Work-Life Balance & Daily Time Allocation (2021: Workplace vs. Remote Day)")
        office_cols = {
            "Preparing/Commuting": [c for c in f21.columns if "attend your employer's workplace" in c and "Preparing for work and commuting" in c][0],
            "Working": [c for c in f21.columns if "attend your employer's workplace" in c and "- Working" in c][0],
            "Caring/Domestic": [c for c in f21.columns if "attend your employer's workplace" in c and "Caring and domestic" in c][0],
            "Personal/Family": [c for c in f21.columns if "attend your employer's workplace" in c and "Personal and family" in c][0],
            "Sleep": [c for c in f21.columns if "attend your employer's workplace" in c and "- Sleep" in c][0],
        }
        remote_cols = {
            "Preparing/Commuting": [c for c in f21.columns if "when you work remotely" in c and "Preparing for work and commuting" in c][0],
            "Working": [c for c in f21.columns if "when you work remotely" in c and "- Working" in c][0],
            "Caring/Domestic": [c for c in f21.columns if "when you work remotely" in c and "Caring and domestic" in c][0],
            "Personal/Family": [c for c in f21.columns if "when you work remotely" in c and "Personal and family" in c][0],
            "Sleep": [c for c in f21.columns if "when you work remotely" in c and "- Sleep" in c][0],
        }
        time_rows = []
        for activity in office_cols:
            time_rows.append({"Day Type": "Workplace Day", "Activity": activity, "Avg Hours": f21[office_cols[activity]].mean()})
            time_rows.append({"Day Type": "Remote Day", "Activity": activity, "Avg Hours": f21[remote_cols[activity]].mean()})
        fig_time = px.bar(
            pd.DataFrame(time_rows), x="Activity", y="Avg Hours", color="Day Type",
            barmode="group", text_auto=".2f",
            color_discrete_map={"Workplace Day": "#7FB3D5", "Remote Day": "#1B4F72"}
        )
        fig_time.update_traces(textposition="outside")
        st.plotly_chart(fig_time, use_container_width=True)

# ---------------------------------------------------------
# PAGE 4: REMOTE WORK BARRIERS
# ---------------------------------------------------------

elif page == "4. Remote Work Barriers":
    st.header("4. Remote Work Barriers")
    st.caption(
        "Methodology Note: 2020 measured Best-Worst Scaling (most and least significant barriers), whereas 2021 "
        "measured 6-month improvement or deterioration among respondents affected by each barrier."
    )

    if not f20.empty:
    
        import plotly.graph_objects as go

        bws_cols = [c for c in f20.columns if "barrier to doing your work remotely" in c.lower()]
        most_sig_cols = [c for c in bws_cols if "most" in c.split(" - ")[-1].lower() or c.lower().endswith("most significant barrier to doing your work remotely")]
        least_sig_cols = [c for c in bws_cols if "least" in c.split(" - ")[-1].lower() or c.lower().endswith("least significant barrier to doing your work remotely")]

        if not most_sig_cols or not least_sig_cols:
            most_sig_cols = [c for c in bws_cols if "most" in c.lower() and "least" not in c.lower().split("most")[-1]]
            least_sig_cols = [c for c in bws_cols if "least" in c.lower() and "most" not in c.lower().split("least")[-1]]

        most_s = f20[most_sig_cols].melt(value_name="Barrier")["Barrier"].dropna().value_counts()
        least_s = f20[least_sig_cols].melt(value_name="Barrier")["Barrier"].dropna().value_counts()

        bws_df = pd.DataFrame({
            "Most Significant": most_s,
            "Least Significant": least_s
        }).fillna(0).reset_index().rename(columns={"index": "Barrier"})

        bws_df["Net Score"] = bws_df["Most Significant"] - bws_df["Least Significant"]
        bws_df = bws_df.sort_values("Net Score", ascending=True)

        st.subheader("2020: Remote Work Barriers — Most vs. Least Significant & Net Score")
        st.caption(
            "Sorted by Net Best-Worst Score (Most − Least). Highly polarized barriers like 'Lack of motivation' "
            "receive high counts in both categories, resulting in a slightly negative net consensus score."
        )

        fig_bws = go.Figure()

        fig_bws.add_trace(go.Bar(
            y=bws_df["Barrier"],
            x=bws_df["Most Significant"],
            name="Most Significant",
            orientation="h",
            marker_color="#1B4F72",
            text=bws_df["Most Significant"].astype(int),
            textposition="outside",
            cliponaxis=False
        ))

        fig_bws.add_trace(go.Bar(
            y=bws_df["Barrier"],
            x=bws_df["Least Significant"],
            name="Least Significant",
            orientation="h",
            marker_color="#7FB3D5",
            text=bws_df["Least Significant"].astype(int),
            textposition="outside",
            cliponaxis=False
        ))

        fig_bws.add_trace(go.Scatter(
            y=bws_df["Barrier"],
            x=bws_df["Net Score"],
            name="Net Score (Most − Least)",
            mode="markers+text",
            marker=dict(color="#E74C3C", size=11, symbol="diamond", line=dict(width=1, color="white")),
            text=[f"{val:+d}" for val in bws_df["Net Score"].astype(int)],
            textposition="middle left",
            textfont=dict(color="#F32112", size=11)
        ))

        min_x = min(0, bws_df["Net Score"].min() * 1.25)
        max_x = max(bws_df["Most Significant"].max(), bws_df["Least Significant"].max()) * 1.15

        fig_bws.update_layout(
            barmode="group",
            height=680,
            xaxis=dict(title="Selections / Net Score", range=[min_x, max_x], zeroline=True, zerolinewidth=1.5, zerolinecolor="#7F8C8D"),
            yaxis=dict(title=""),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
            margin=dict(l=10, r=20, t=50, b=30)
        )

        st.plotly_chart(fig_bws, use_container_width=True)

        st.markdown("---")
        st.subheader("Barrier Comparisons by Respondent Characteristics (2020 Top Barriers)")
        demo_col = st.selectbox(
            "Compare Top Barriers By:",
            ["Metro_Regional", "Organisation_Size", "Gender", "Occupation_Group"]
        )
        melted_demo = f20[[demo_col] + most_sig_cols].melt(id_vars=[demo_col], value_name="Barrier").dropna(subset=["Barrier"])
        demo_counts = melted_demo.groupby([demo_col, "Barrier"]).size().reset_index(name="Count")
        demo_counts["Share (%)"] = demo_counts.groupby(demo_col)["Count"].transform(lambda x: x / x.sum() * 100)
        top_6_barriers = bws_df.sort_values("Net Score", ascending=False).head(6)["Barrier"].tolist()
       
        demo_counts = demo_counts[demo_counts["Barrier"].isin(top_6_barriers)]

        fig_demo = px.bar(
            demo_counts, y="Barrier", x="Share (%)", color=demo_col,
            barmode="group", orientation="h", text_auto=".1f", height=480
        )
        fig_demo.update_traces(textposition="outside")
        st.plotly_chart(fig_demo, use_container_width=True)

    if not f21.empty:
        st.markdown("---")
        st.subheader("2021: Barrier Improvement or Deterioration Over Past 6 Months")
        traj_cols = [c for c in f21.columns if "Have the following barriers to remote working improved or worsened" in c]
        traj_records = []
        for col in traj_cols:
            barrier_name = col.split(" - ")[-1].strip()
            valid_vals = f21[col].dropna()
            affected = valid_vals[valid_vals != "Not a barrier for me"]
            if len(affected) > 0:
                improved = affected.isin(["Significantly improved", "Somewhat improved"]).mean() * 100
                worsened = affected.isin(["Significantly worsened", "Somewhat worsened"]).mean() * 100
                traj_records.append({"Barrier": barrier_name, "Improved": improved, "Worsened": worsened})

        traj_df = pd.DataFrame(traj_records).sort_values("Worsened", ascending=True)
        fig_b21 = px.bar(
            traj_df, y="Barrier", x=["Improved", "Worsened"],
            barmode="group", orientation="h", text_auto=".1f", height=580,
            color_discrete_map={"Improved": "#2E86C1", "Worsened": "#E74C3C"},
            labels={"value": "% of Affected Respondents", "variable": "6-Month Trajectory"}
        )
        fig_b21.update_traces(textposition="outside")
        st.plotly_chart(fig_b21, use_container_width=True)

# ---------------------------------------------------------
# PAGE 5: EMPLOYER POLICIES & HYBRID WORK (2021)
# ---------------------------------------------------------
elif page == "5. Employer Policies & Hybrid Work":
    st.header("5. Employer Policies and Hybrid Work (2021 Survey)")
    st.caption(
        "Note: Policy questions reflect the 2021 survey sample. Split-day hybrid frequency applies specifically to "
        "respondents who reported splitting single workdays between remote and workplace locations."
    )

    if f21.empty:
        st.warning("Please include '2021' in the Survey Year filter to view 2021 policy and hybrid work metrics.")
        st.stop()

    policy_change_col = [c for c in f21.columns if "Has your employer changed or updated their policy" in c][0]
    mandate_col = [c for c in f21.columns if "policy that workers must be at the employer’s workplace" in c][0]
    sentiment_col = [c for c in f21.columns if "How do you feel about your employer’s remote working policy?" in c][0]
    hybrid_freq_col = "How often do you work this way?"
    hybrid_pref_col = "How often would you like to work this way?"

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Employer Updated Remote Policy Since COVID-19?")
        pc_df = f21[policy_change_col].dropna().value_counts(normalize=True).mul(100).reset_index()
        pc_df.columns = ["Response", "Percentage"]
        fig_pc = px.pie(
            pc_df, names="Response", values="Percentage", hole=0.4,
            color="Response", color_discrete_map={"Yes": "#1B4F72", "No": "#AED6F1"}
        )
        st.plotly_chart(fig_pc, use_container_width=True)

    with c2:
        st.subheader("Employee Sentiment Toward Employer Policy")
        sent_order = [
            "Strongly Positive", "Somewhat Positive",
            "Neither positive nor negative",
            "Somewhat Negative", "Strongly Negative"
        ]
        sent_colors = {
            "Strongly Positive": "#1B4F72", "Somewhat Positive": "#5DADE2",
            "Neither positive nor negative": "#D5D8DC",
            "Somewhat Negative": "#F5B041", "Strongly Negative": "#E67E22"
        }
        sent_df = f21[sentiment_col].dropna().value_counts(normalize=True).mul(100).reset_index()
        sent_df.columns = ["Sentiment", "Percentage"]
        fig_sent = px.bar(
            sent_df, x="Sentiment", y="Percentage", text_auto=".1f",
            color="Sentiment", color_discrete_map=sent_colors,
            category_orders={"Sentiment": sent_order}
        )
        fig_sent.update_layout(showlegend=False)
        fig_sent.update_traces(textposition="outside")
        st.plotly_chart(fig_sent, use_container_width=True)

    st.markdown("---")
    st.subheader("Required Workplace Attendance Mandates (2021)")
    mand_df = f21[mandate_col].dropna().value_counts(normalize=True).mul(100).reset_index()
    mand_df.columns = ["Mandate Policy", "Percentage"]
    fig_mand = px.bar(
        mand_df, y="Mandate Policy", x="Percentage",
        orientation="h", text_auto=".1f", height=320,
        color_discrete_sequence=["#2E86C1"],
        labels={"Percentage": "% of Valid Respondents"}
    )
    fig_mand.update_layout(yaxis={"categoryorder": "total ascending"})
    fig_mand.update_traces(textposition="outside")
    st.plotly_chart(fig_mand, use_container_width=True)

    st.markdown("---")
    st.subheader("Split-Day Hybrid Work: Actual vs. Preferred Frequency (2021)")
    hyb_map = {
        "Rarely or never": "0% / Rarely",
        "I would prefer not to work this way": "0% / Rarely",
        "Less than 10% of my time": "<10%",
        "10": "10%", "20": "20%", "30": "30%", "40": "40%",
        "50": "50%",
        "50% - About half of my time": "50%",
        "50% - I spent about half of my time remote working": "50%",
        "60": "60%", "70": "70%", "80": "80%", "90": "90%",
        "100": "100%",
        "100% - All of my time": "100%",
        "100% - I spent all of my time remote working": "100%",
    }
    hyb_order = ["0% / Rarely", "<10%", "10%", "20%", "30%", "40%", "50%", "60%", "70%", "80%", "90%", "100%"]

    act_clean = f21[hybrid_freq_col].dropna().astype(str).str.strip().replace(hyb_map)
    act_h = act_clean.value_counts(normalize=True).mul(100).reset_index()
    act_h.columns = ["Frequency", "Percentage"]
    act_h["Type"] = "Actual Frequency"

    pref_clean = f21[hybrid_pref_col].dropna().astype(str).str.strip().replace(hyb_map)
    pref_h = pref_clean.value_counts(normalize=True).mul(100).reset_index()
    pref_h.columns = ["Frequency", "Percentage"]
    pref_h["Type"] = "Preferred Frequency"

    hyb_df = pd.concat([act_h, pref_h], ignore_index=True)
    fig_hyb = px.bar(
        hyb_df, x="Frequency", y="Percentage", color="Type",
        barmode="group", text_auto=".1f",
        color_discrete_map={"Actual Frequency": "#1B4F72", "Preferred Frequency": "#7FB3D5"},
        category_orders={"Frequency": hyb_order, "Type": ["Actual Frequency", "Preferred Frequency"]},
        labels={"Frequency": "Share of Workdays Split", "Percentage": "% of Valid Respondents"}
    )
    fig_hyb.update_xaxes(type="category")
    fig_hyb.update_traces(textposition="outside")
    st.plotly_chart(fig_hyb, use_container_width=True)
