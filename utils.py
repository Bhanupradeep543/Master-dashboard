import pandas as pd
import streamlit as st

def read_uploaded_file(uploaded_file):
    """Read one Excel or CSV upload and return a DataFrame."""
    if uploaded_file is None:
        return None
    uploaded_file.seek(0)
    name = uploaded_file.name.lower()
    if name.endswith(".xlsx") or name.endswith(".xls"):
        return pd.read_excel(uploaded_file)
    if name.endswith(".csv"):
        try:
            uploaded_file.seek(0)
            return pd.read_csv(uploaded_file)
        except UnicodeDecodeError:
            uploaded_file.seek(0)
            return pd.read_csv(uploaded_file, encoding="latin-1")
    raise ValueError("Unsupported file type. Please upload XLSX, XLS or CSV.")

def find_column(columns, candidates):
    """Return the first column whose normalised name matches a candidate."""
    lookup = {str(c).strip().lower(): c for c in columns}
    for candidate in candidates:
        if candidate.lower() in lookup:
            return lookup[candidate.lower()]
    for c in columns:
        cl = str(c).strip().lower()
        if any(candidate.lower() in cl for candidate in candidates):
            return c
    return None

def generic_excel_dashboard(
    title,
    upload_label,
    key,
    date_candidates,
    status_candidates,
    category_candidates,
    owner_candidates,
    id_candidates,
    description_candidates,
    amount_candidates=None,
):
    st.title(title)
    st.caption("Upload the latest Excel/CSV extract. This page is independent of the other dashboard modules.")
    uploaded = st.file_uploader(upload_label, type=["xlsx", "xls", "csv"], key=key)

    if uploaded is None:
        st.info("Upload the relevant Excel or CSV file to load this dashboard.")
        st.markdown("""
        **Recommended practice**
        - Keep one header row in the Excel sheet.
        - Avoid merged cells in the data range.
        - Use consistent date formats.
        - Keep one record per notification, observation, PR or PO item.
        """)
        return

    try:
        df = read_uploaded_file(uploaded)
    except Exception as exc:
        st.error(f"Unable to read the uploaded file: {exc}")
        return

    if df is None or df.empty:
        st.warning("The uploaded file contains no data.")
        return

    df.columns = [str(c).strip() for c in df.columns]
    df = df.dropna(how="all").copy()

    st.success(f"Loaded {len(df):,} records and {len(df.columns):,} columns from {uploaded.name}.")
    with st.expander("Detected Excel columns", expanded=False):
        st.write(list(df.columns))

    date_col = find_column(df.columns, date_candidates)
    status_col = find_column(df.columns, status_candidates)
    category_col = find_column(df.columns, category_candidates)
    owner_col = find_column(df.columns, owner_candidates)
    id_col = find_column(df.columns, id_candidates)
    desc_col = find_column(df.columns, description_candidates)
    amount_col = find_column(df.columns, amount_candidates or [])

    if date_col:
        df[date_col] = pd.to_datetime(df[date_col], errors="coerce", dayfirst=True)

    st.subheader("Dashboard summary")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total records", f"{len(df):,}")
    k2.metric("Unique categories", f"{df[category_col].nunique():,}" if category_col else "Not detected")
    k3.metric("Unique owners / agencies", f"{df[owner_col].nunique():,}" if owner_col else "Not detected")
    k4.metric("Unique references", f"{df[id_col].nunique():,}" if id_col else "Not detected")

    if status_col:
        status_values = df[status_col].fillna("Blank").astype(str).str.strip()
        status_summary = status_values.value_counts().rename_axis("Status").reset_index(name="Records")
        st.subheader(f"Status distribution – {status_col}")
        st.dataframe(status_summary, use_container_width=True, hide_index=True)
        st.bar_chart(status_summary.set_index("Status"))

    if date_col and df[date_col].notna().any():
        dated = df.dropna(subset=[date_col]).copy()
        dated["_Month"] = dated[date_col].dt.to_period("M").astype(str)
        trend = dated.groupby("_Month").size().rename("Records")
        st.subheader(f"Monthly trend – {date_col}")
        st.line_chart(trend)

    if category_col:
        st.subheader(f"Category-wise summary – {category_col}")
        category_summary = (
            df[category_col].fillna("Blank").astype(str)
            .value_counts().rename_axis("Category").reset_index(name="Records")
        )
        st.dataframe(category_summary, use_container_width=True, hide_index=True)
        st.bar_chart(category_summary.set_index("Category"))

    if owner_col:
        st.subheader(f"Agency / owner-wise summary – {owner_col}")
        owner_summary = (
            df[owner_col].fillna("Blank").astype(str)
            .value_counts().head(20).rename_axis("Agency / Owner").reset_index(name="Records")
        )
        st.dataframe(owner_summary, use_container_width=True, hide_index=True)

    if amount_col:
        numeric_amount = pd.to_numeric(
            df[amount_col].astype(str).str.replace(",", "", regex=False).str.replace("₹", "", regex=False),
            errors="coerce"
        )
        st.metric(f"Total {amount_col}", f"{numeric_amount.sum():,.2f}" if numeric_amount.notna().any() else "Not numeric")

    st.markdown("---")
    st.subheader("Filter and review records")
    filtered = df.copy()
    f1, f2 = st.columns(2)

    with f1:
        if status_col:
            status_options = sorted(filtered[status_col].dropna().astype(str).unique().tolist())
            chosen_status = st.multiselect("Filter by status", status_options, key=f"{key}_status")
            if chosen_status:
                filtered = filtered[filtered[status_col].astype(str).isin(chosen_status)]

        if category_col:
            category_options = sorted(filtered[category_col].dropna().astype(str).unique().tolist())
            chosen_category = st.multiselect("Filter by category / type", category_options, key=f"{key}_category")
            if chosen_category:
                filtered = filtered[filtered[category_col].astype(str).isin(chosen_category)]

    with f2:
        if owner_col:
            owner_options = sorted(filtered[owner_col].dropna().astype(str).unique().tolist())
            chosen_owner = st.multiselect("Filter by agency / owner", owner_options, key=f"{key}_owner")
            if chosen_owner:
                filtered = filtered[filtered[owner_col].astype(str).isin(chosen_owner)]

        if date_col and filtered[date_col].notna().any():
            valid_dates = filtered[date_col].dropna()
            min_date = valid_dates.min().date()
            max_date = valid_dates.max().date()
            date_range = st.date_input(
                "Date range",
                value=(min_date, max_date),
                min_value=min_date,
                max_value=max_date,
                key=f"{key}_dates"
            )
            if isinstance(date_range, tuple) and len(date_range) == 2:
                start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1]) + pd.Timedelta(days=1) - pd.Timedelta(microseconds=1)
                filtered = filtered[filtered[date_col].between(start, end) | filtered[date_col].isna()]

    if desc_col:
        search = st.text_input("Search in description", key=f"{key}_search")
        if search.strip():
            filtered = filtered[
                filtered[desc_col].astype(str).str.contains(search.strip(), case=False, na=False)
            ]

    st.metric("Records after filters", f"{len(filtered):,}")
    st.dataframe(filtered, use_container_width=True, hide_index=True)

    csv_data = filtered.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        "⬇️ Download filtered records (CSV)",
        data=csv_data,
        file_name=f"{key}_filtered_data.csv",
        mime="text/csv",
        key=f"{key}_download"
    )

    st.caption("Column detection is automatic where possible. If a KPI is marked 'Not detected', check the uploaded Excel header names and adjust the candidate lists in this page's code.")
