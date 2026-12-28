import io
import re
import html
import pandas as pd
import numpy as np
import streamlit as st

from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.ensemble import RandomForestRegressor, ExtraTreesRegressor
from sklearn.ensemble import GradientBoostingRegressor, HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error

st.set_page_config(page_title="NTPC SAP Notifications Analysis", page_icon="📊", layout="wide")
st.title("🏭 NTPC SAP Notifications Analysis")
st.caption("Upload SAP notification extracts from one or more plants for comparative reliability analysis.")

PATTERNS = {
    "Gland Leak": r"gland|galand|GLD",
    "Vibration": r"vibration|vib",
    "Bearing/Coupling": r"sound|bearing|brng|thrust",
    "NRV Passing": r"nrv",
    "Valve Issues": r"valve|vlv|v/v|bfv",
    "Oil Leakage": r"oil",
    "Reverse/Decoupled": r"reverse|decouple",
    "Pipe Leakage": r"pipe|line|hdr|header",
    "Overloading/Tripping": r"overload|OL|O/L|current|curren",
    "Pump Pressure": r"pr low|develop|pressure|devlp",
    "Choking": r"choke",
    "Jamming": r"jam",
}

REQUIRED_COLUMNS = ["Notif.date", "equipment", "Description", "Functional Loc."]

def defect_summary(df):
    result = [
        {
            "Defect Category": name,
            "Count": int(df["Description"].str.contains(pattern, case=False, na=False, regex=True).sum())
        }
        for name, pattern in PATTERNS.items()
    ]
    return pd.DataFrame(result).sort_values("Count", ascending=False).reset_index(drop=True)

def yearly_category_data(df, pattern):
    temp = df[df["Description"].str.contains(pattern, case=False, na=False, regex=True)].copy()
    years = sorted(df["Notif.date"].dropna().dt.year.unique())
    return (
        temp.groupby(temp["Notif.date"].dt.year).size()
        .reindex(years, fill_value=0).rename("Count").reset_index()
        .rename(columns={"Notif.date": "Year"})
    )

def style_table(table):
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#404040")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F2F2")]),
    ]))

def pdf_report(plant_df, plant, forecasts=None):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=landscape(A4),
        rightMargin=25, leftMargin=25, topMargin=25, bottomMargin=25
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleStyle", parent=styles["Title"], alignment=TA_CENTER, fontSize=20, spaceAfter=15)
    heading_style = ParagraphStyle("HeadingStyle", parent=styles["Heading2"], fontSize=14, spaceBefore=10, spaceAfter=8)
    normal_style = ParagraphStyle("NormalStyle", parent=styles["BodyText"], fontSize=9, leading=13)
    safe_plant = html.escape(str(plant))
    elements = [
        Paragraph("NTPC SAP Notifications Analysis Report", title_style),
        Paragraph(f"<b>Selected Plant:</b> {safe_plant}", styles["Heading2"]),
        Paragraph(f"<b>Report Generated:</b> {pd.Timestamp.now().strftime('%d-%m-%Y %H:%M')}", normal_style),
        Spacer(1, 15),
    ]

    total_notifications = len(plant_df)
    total_equipment = plant_df["equipment"].nunique()
    valid_dates = plant_df["Notif.date"].dropna()
    first_date = valid_dates.min() if not valid_dates.empty else None
    last_date = valid_dates.max() if not valid_dates.empty else None
    years = sorted(valid_dates.dt.year.unique())

    elements.append(Paragraph("1. Selected Plant Summary", heading_style))
    summary = [
        ["Parameter", "Value"],
        ["Plant", safe_plant],
        ["Total Notifications", total_notifications],
        ["Total Equipment", total_equipment],
        ["Years Covered", len(years)],
        ["First Notification", first_date.strftime("%d-%m-%Y") if first_date is not None else "N/A"],
        ["Last Notification", last_date.strftime("%d-%m-%Y") if last_date is not None else "N/A"],
    ]
    table = Table(summary, colWidths=[220, 220])
    style_table(table)
    elements.extend([table, Spacer(1, 15)])

    elements.append(Paragraph("2. Defect Category Summary", heading_style))
    detail = defect_summary(plant_df)
    detail["Percentage"] = np.where(total_notifications > 0, (detail["Count"] / total_notifications * 100).round(2), 0)
    defect_table = [["Defect Category", "Count", "Percentage (%)"]] + detail[["Defect Category", "Count", "Percentage"]].values.tolist()
    table = Table(defect_table, repeatRows=1)
    style_table(table)
    elements.extend([table, PageBreak()])

    elements.append(Paragraph("3. Year-wise Trend of All Defect Categories", heading_style))
    yearly_rows = [["Defect Category"] + [str(y) for y in years]]
    for category, pattern in PATTERNS.items():
        temp = plant_df[plant_df["Description"].str.contains(pattern, case=False, na=False, regex=True)]
        yearly_rows.append([category] + [int((temp["Notif.date"].dt.year == year).sum()) for year in years])
    table = Table(yearly_rows, repeatRows=1)
    style_table(table)
    elements.extend([table, PageBreak()])

    elements.append(Paragraph("4. Detailed Category-wise Yearly Analysis", heading_style))
    for category, pattern in PATTERNS.items():
        temp = plant_df[plant_df["Description"].str.contains(pattern, case=False, na=False, regex=True)]
        elements.append(Paragraph(f"<b>{html.escape(category)}</b> - Total Notifications: {len(temp)}", normal_style))
        if years:
            trend = yearly_category_data(plant_df, pattern)
            trend_table = [["Year", "Notifications"]] + trend.values.tolist()
            table = Table(trend_table, colWidths=[100, 120], repeatRows=1)
            style_table(table)
            elements.extend([table, Spacer(1, 10)])
        else:
            elements.append(Paragraph("No valid notification dates available.", normal_style))
        elements.append(Spacer(1, 6))

    elements.extend([PageBreak(), Paragraph("5. Equipment-wise Notification Analysis", heading_style)])
    eq = plant_df["equipment"].value_counts().rename_axis("Equipment").reset_index(name="Count")
    eq["Interval (weeks)"] = np.where(eq["Count"] > 0, (520 / eq["Count"]).round().astype(int), 0)
    eq = eq.head(20)
    equipment_table = [["Equipment", "Count", "Interval (weeks)"]] + eq.values.tolist()
    table = Table(equipment_table, repeatRows=1)
    style_table(table)
    elements.append(table)

    if forecasts:
        elements.extend([Spacer(1, 15), Paragraph("6. Equipment Defect Forecast", heading_style)])
        forecast_df = pd.DataFrame(forecasts)
        forecast_table = [forecast_df.columns.tolist()] + forecast_df.astype(str).values.tolist()
        table = Table(forecast_table, repeatRows=1)
        style_table(table)
        elements.append(table)

    elements.extend([PageBreak(), Paragraph("7. Management-Level Detailed Analysis", heading_style)])
    highest = detail.iloc[0] if not detail.empty else None
    nonzero = detail[detail["Count"] > 0].sort_values("Count")
    lowest = nonzero.iloc[0] if not nonzero.empty else None
    top_equipment = eq.iloc[0] if not eq.empty else None

    if highest is not None:
        elements.append(Paragraph(
            f"<b>Highest Defect Category:</b> {html.escape(str(highest['Defect Category']))} "
            f"with {int(highest['Count'])} notifications, representing {highest['Percentage']:.2f}% "
            "of total plant notifications.", normal_style
        ))
        elements.append(Spacer(1, 8))
    if lowest is not None:
        elements.append(Paragraph(
            f"<b>Lowest Occurring Defect Category:</b> {html.escape(str(lowest['Defect Category']))} "
            f"with {int(lowest['Count'])} notifications.", normal_style
        ))
        elements.append(Spacer(1, 8))
    if top_equipment is not None:
        elements.append(Paragraph(
            f"<b>Highest Notification Equipment:</b> {html.escape(str(top_equipment['Equipment']))} "
            f"with {int(top_equipment['Count'])} notifications.", normal_style
        ))
        elements.append(Spacer(1, 8))

    elements.append(Paragraph(
        "<b>Reliability Recommendation:</b> High-frequency defect categories should be prioritised "
        "for RCA, condition monitoring, preventive maintenance optimisation and spare planning. "
        "Repeated notifications should be evaluated for permanent corrective action instead of "
        "repetitive breakdown maintenance.", normal_style
    ))
    doc.build(elements)
    buffer.seek(0)
    return buffer.getvalue()

def load_file(uploaded, plant):
    uploaded.seek(0)
    if uploaded.name.lower().endswith(".xlsx"):
        df = pd.read_excel(uploaded, engine="openpyxl")
    else:
        uploaded.seek(0)
        df = pd.read_csv(uploaded)
    df["Plant"] = plant
    return df

uploaded_files = st.file_uploader(
    "Upload Excel/CSV files from different plants",
    type=["xlsx", "csv"],
    accept_multiple_files=True,
    key="sap_multi_plant_upload"
)

if not uploaded_files:
    st.info("Upload one or more plant-wise SAP notification extracts to begin.")
    st.markdown("""
    **Required columns in every file**
    - `Notif.date`
    - `equipment`
    - `Description`
    - `Functional Loc.`

    Assign a plant name to each uploaded file after upload.
    """)
    st.stop()

st.subheader("🏭 Assign Plant Names")
plant_names = {}
for i, uploaded in enumerate(uploaded_files):
    col1, col2 = st.columns([2, 1])
    with col1:
        st.write(f"📄 {uploaded.name}")
    with col2:
        plant_names[uploaded.name] = st.text_input(
            "Plant name", key=f"sap_plant_{i}", placeholder="e.g. Korba"
        ).strip()

if any(not plant_names[f.name] for f in uploaded_files):
    st.warning("Enter a plant name for every uploaded file to continue.")
    st.stop()

frames, errors = [], []
for uploaded in uploaded_files:
    try:
        frames.append(load_file(uploaded, plant_names[uploaded.name]))
    except Exception as exc:
        errors.append(f"{uploaded.name}: {exc}")

for error in errors:
    st.error(error)

if not frames:
    st.stop()

data = pd.concat(frames, ignore_index=True)
missing = [col for col in REQUIRED_COLUMNS if col not in data.columns]
if missing:
    st.error(f"Missing required columns: {missing}")
    st.stop()

# Parse common SAP date formats robustly (e.g. YYYYMMDD, DD.MM.YYYY, Excel dates).
raw_dates = data["Notif.date"]
numeric_dates = pd.to_datetime(raw_dates.astype(str), format="%Y%m%d", errors="coerce")
general_dates = pd.to_datetime(raw_dates, errors="coerce", dayfirst=True)
data["Notif.date"] = numeric_dates.fillna(general_dates)

for col in ["equipment", "Description", "Functional Loc."]:
    data[col] = data[col].fillna("").astype(str)

st.success(f"{len(data):,} notifications loaded from {data['Plant'].nunique()} plants.")

# Overall dashboard
st.header("📊 Overall Dashboard")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Notifications", f"{len(data):,}")
c2.metric("Plants", f"{data['Plant'].nunique():,}")
c3.metric("Equipment", f"{data['equipment'].nunique():,}")
c4.metric("Years", f"{data['Notif.date'].dt.year.nunique():,}")

plant_summary = data.groupby("Plant").size().rename("Notifications").reset_index().sort_values("Notifications", ascending=False)
st.subheader("🏭 Plant-wise Notifications")
st.dataframe(plant_summary, use_container_width=True, hide_index=True)
st.bar_chart(plant_summary.set_index("Plant"))

dashboard = []
for plant in sorted(data["Plant"].unique()):
    plant_data = data[data["Plant"] == plant]
    row = {"Plant": plant, "Total": len(plant_data)}
    row.update({
        name: int(plant_data["Description"].str.contains(pattern, case=False, na=False, regex=True).sum())
        for name, pattern in PATTERNS.items()
    })
    dashboard.append(row)
dashboard_df = pd.DataFrame(dashboard)

st.subheader("🔧 Plant-wise Defect Dashboard")
st.dataframe(dashboard_df, use_container_width=True, hide_index=True)

overall = defect_summary(data)
st.subheader("📈 Overall Defect Distribution")
st.dataframe(overall, use_container_width=True, hide_index=True)
st.bar_chart(overall.set_index("Defect Category"))

# Detailed plant analysis
st.header("🔍 Detailed Plant Analysis")
plant_options = ["-- Select Plant --"] + sorted(data["Plant"].unique().tolist())
selected_plant = st.selectbox("Select Plant for Detailed Analysis", plant_options)

if selected_plant == "-- Select Plant --":
    st.info("Select a plant to view its detailed analysis and PDF report.")
    st.stop()

plant_df = data[data["Plant"] == selected_plant].copy()
st.success(f"Detailed analysis displayed for: {selected_plant}")

c1, c2, c3, c4 = st.columns(4)
valid_plant_dates = plant_df["Notif.date"].dropna()
c1.metric("Notifications", f"{len(plant_df):,}")
c2.metric("Equipment", f"{plant_df['equipment'].nunique():,}")
c3.metric("First Notification", valid_plant_dates.min().strftime("%d-%m-%Y") if not valid_plant_dates.empty else "N/A")
c4.metric("Last Notification", valid_plant_dates.max().strftime("%d-%m-%Y") if not valid_plant_dates.empty else "N/A")

st.subheader(f"📊 Defect Category Analysis – {selected_plant}")
detail = defect_summary(plant_df)
detail["Percentage"] = np.where(len(plant_df) > 0, (detail["Count"] / len(plant_df) * 100).round(2), 0)
st.dataframe(detail, use_container_width=True, hide_index=True)
st.bar_chart(detail.set_index("Defect Category")["Count"])

st.subheader(f"📅 Year-wise Defect Trends – {selected_plant}")
years = sorted(valid_plant_dates.dt.year.unique())
yearly_rows = [["Defect Category"] + [str(y) for y in years]]
for category, pattern in PATTERNS.items():
    temp = plant_df[plant_df["Description"].str.contains(pattern, case=False, na=False, regex=True)]
    yearly_rows.append([category] + [int((temp["Notif.date"].dt.year == year).sum()) for year in years])
yearly_all = pd.DataFrame(yearly_rows[1:], columns=yearly_rows[0])
st.dataframe(yearly_all, use_container_width=True, hide_index=True)

st.subheader(f"📈 Detailed Category-wise Yearly Trends – {selected_plant}")
for category, pattern in PATTERNS.items():
    temp = plant_df[plant_df["Description"].str.contains(pattern, case=False, na=False, regex=True)]
    yearly = temp.groupby(temp["Notif.date"].dt.year).size().reindex(years, fill_value=0)
    st.markdown(f"**{category}** — Total: {len(temp):,} notifications")
    if len(years):
        st.bar_chart(yearly.rename("Notifications"))
    else:
        st.info("No valid year-wise data available.")

st.subheader(f"⚙️ Equipment-wise Notifications – {selected_plant}")
eq = plant_df["equipment"].value_counts().rename_axis("Equipment").reset_index(name="Count")
eq["Interval (weeks)"] = np.where(eq["Count"] > 0, (520 / eq["Count"]).round().astype(int), 0)
st.dataframe(eq.head(20), use_container_width=True, hide_index=True)

ef make_features(series):
    x = pd.DataFrame(index=series.index)
    for lag in (1, 2, 3):
        x[f"lag{lag}"] = series.shift(lag)
    x["avg3"] = series.shift(1).rolling(3).mean()
    x["month_sin"] = np.sin(2 * np.pi * series.index.month / 12)
    x["month_cos"] = np.cos(2 * np.pi * series.index.month / 12)
    x["trend"] = np.arange(len(series))
    return x


def forecast_equipment(plant_df, equipment):
    dates = plant_df.loc[
        plant_df["equipment"] == equipment, "Notif.date"
    ].dropna().sort_values()

    if len(dates) < 12:
        return [], None

    monthly = pd.Series(
        1, index=pd.DatetimeIndex(dates)
    ).resample("MS").sum().asfreq("MS", fill_value=0)

    X = make_features(monthly)
    valid = X.notna().all(axis=1)
    X, y = X.loc[valid], monthly.loc[valid]

    if len(X) < 8:
        return [], None

    split = int(len(X) * 0.80)
    if split < 4 or len(X) - split < 2:
        return [], None

    X_train, X_test = X.iloc[:split], X.iloc[split:]
    y_train, y_test = y.iloc[:split], y.iloc[split:]

    models = {
        "Linear Regression": LinearRegression(),
        "Ridge Regression": Ridge(alpha=1),
        "Random Forest": RandomForestRegressor(
            n_estimators=100, max_depth=5, random_state=42
        ),
        "Extra Trees": ExtraTreesRegressor(
            n_estimators=100, max_depth=5, random_state=42
        ),
        "Gradient Boosting": GradientBoostingRegressor(
            n_estimators=100, max_depth=2, random_state=42
        ),
        "Hist Gradient Boosting": HistGradientBoostingRegressor(
            max_iter=100, max_leaf_nodes=10, random_state=42
        )
    }

    results = []

    for name, model in models.items():
        model.fit(X_train, y_train)
        pred = np.maximum(model.predict(X_test), 0)

        mae = mean_absolute_error(y_test, pred)
        rmse = np.sqrt(mean_squared_error(y_test, pred))
        smape = np.mean(
            200 * np.abs(y_test.to_numpy() - pred) /
            (np.abs(y_test.to_numpy()) + np.abs(pred) + 1e-8)
        )

        results.append({
            "Equipment": equipment,
            "Model": name,
            "MAE": round(mae, 2),
            "RMSE": round(rmse, 2),
            "sMAPE (%)": round(smape, 2),
            "Accuracy (%)": round(max(0, 100 - smape / 2), 2)
        })

    best = min(results, key=lambda r: r["MAE"])
    best_model = models[best["Model"]]
    best_model.fit(X, y)

    next_month = monthly.index[-1] + pd.offsets.MonthBegin(1)

    future = pd.DataFrame([{
        "lag1": monthly.iloc[-1],
        "lag2": monthly.iloc[-2],
        "lag3": monthly.iloc[-3],
        "avg3": monthly.iloc[-3:].mean(),
        "month_sin": np.sin(2 * np.pi * next_month.month / 12),
        "month_cos": np.cos(2 * np.pi * next_month.month / 12),
        "trend": len(monthly)
    }])

    predicted = max(0, float(best_model.predict(future)[0]))

    forecast = {
        "Equipment": equipment,
        "Best Model": best["Model"],
        "Forecast Accuracy (%)": best["Accuracy (%)"],
        "Next Month Defects": round(predicted, 1)
    }

    return results, forecast


st.subheader(f"🔮 Multi-Model Equipment Defect Forecast – {selected_plant}")
selected_eq = st.multiselect(
    "Select equipment for defect forecasting", eq["Equipment"].tolist(),
    key=f"sap_eq_forecast_{selected_plant}"
)

model_results, forecasts = [], []
for equipment in selected_eq:
    results, forecast = forecast_equipment(plant_df, equipment)
    if results:
        model_results.extend(results)
        forecasts.append(forecast)
    else:
        st.warning(f"{equipment}: Insufficient historical data for model training/testing.")

if model_results:
    performance = pd.DataFrame(model_results).sort_values(["Equipment", "MAE"])
    st.subheader("📊 Model-wise Forecast Performance (Chronological 80:20 Split)")
    st.dataframe(performance, use_container_width=True, hide_index=True)

    st.subheader("🏆 Best Model – Equipment-wise Forecast")
    st.dataframe(pd.DataFrame(forecasts), use_container_width=True, hide_index=True)
    st.caption(
        "Accuracy score = 100 − (sMAPE / 2). MAE and RMSE are error measures; lower is better. "
        "Test evaluation is one-step-ahead using actual preceding months. Forecast is the next "
        "calendar month's notification count, not a confirmed physical failure prediction."
    )
elif selected_eq:
    st.info("Insufficient data to generate forecasts.")

# ------------------------- PDF REPORT -------------------------

st.subheader(f"📄 Download Detailed {selected_plant} Report")
st.write(f"The PDF contains detailed analysis for **{selected_plant}** only.")
pdf_bytes = pdf_report(plant_df, selected_plant, forecasts, model_results)
safe_filename = re.sub(r"[^A-Za-z0-9_-]+", "_", str(selected_plant)).strip("_") or "Plant"
st.download_button(
    "⬇️ Download Plant PDF Report", data=pdf_bytes,
    file_name=f"{safe_filename}_SAP_Notification_Report.pdf",
    mime="application/pdf", type="primary"
)

