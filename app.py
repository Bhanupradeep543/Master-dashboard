import streamlit as st

st.set_page_config(
    page_title="NTPC Korba Dashboard",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("🏭 NTPC KORBA")
st.subheader("Maintenance, Procurement & Reliability Dashboard")

st.markdown("---")

st.info("Select any module below to access its dashboard.")

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("### 📋 Notifications & Site Observations")
    st.write(
        "Track notifications, site observations, "
        "responsible agencies, pending actions and closure."
    )
    st.page_link(
        "pages/1_Notifications_Site_Observations.py",
        label="Open Notifications Dashboard",
        icon="📋",
        use_container_width=True
    )

with col2:
    st.markdown("### 📦 Material Procurement")
    st.write(
        "Monitor PR, PO, material delivery, "
        "pending procurement and vendor status."
    )
    st.page_link(
        "pages/2_Material_Procurement_Status.py",
        label="Open Procurement Dashboard",
        icon="📦",
        use_container_width=True
    )

with col3:
    st.markdown("### 📊 SAP Notification Analysis")
    st.write(
        "Analyse plant-wise defects, equipment failures, "
        "yearly trends and estimated next defects."
    )
    st.page_link(
        "pages/3_SAP_Notifications_Analysis.py",
        label="Open SAP Analysis Dashboard",
        icon="📊",
        use_container_width=True
    )

st.markdown("---")

st.subheader("How to use")

st.markdown("""
1. Select one of the three dashboards above.
2. Upload the respective Excel or CSV file.
3. Review KPIs, trends and filtered records.
4. Download reports whenever required.

**Data refresh:** Upload a new Excel file whenever you want to refresh the dashboard.
""")

st.markdown("---")
st.caption("NTPC Korba | Maintenance & Reliability Dashboard")
