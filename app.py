import streamlit as st

st.set_page_config(
    page_title="NTPC Korba Dashboard",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("🏭 NTPC KORBA")
st.subheader("Maintenance planning & Reliability Dashboard")

st.markdown("---")

st.info("Select any module below to access its dashboard.")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown("### 📋 Notifications & Site Observations")
    st.write( "Track notifications, site observations, ")
    st.page_link(
        "pages/1_Notifications_Site_Observations.py",
        label="click here",
        use_container_width=True
    )

with col2:
    st.markdown("### 📦 Maintenance record")
    st.write(
        "Monitor equipment, "
        "maintain the data and improve further."
    )
    st.page_link(
        "pages/2_maintenance_Status.py",
        label="click here",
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
        label="click here",
        use_container_width=True
    )
with col4:
    st.markdown("### 📊 SAP Notification Analysis")
    st.write(
        "Analyse vibrations, "
        "yearly trends and estimated next defects."
    )
    st.page_link(
        "pages/vibrations_forecast.py",
        label="click here",
        use_container_width=True
    )

st.markdown("---")

