tab_date, tab_equipment, tab_location, tab_description = st.tabs(
    ["📅 Date", "⚙️ Equipment", "📍 Functional Location", "📝 Description"]
)

with tab_date:
    observation_date = st.date_input(
        "Observation date", value=date.today(), key=f"obs_date_{reset_id}"
    )
with tab_equipment:
    observation_equipment = st.text_input(
        "Equipment number / tag",
        placeholder="Enter equipment number or tag",
        key=f"obs_equipment_{reset_id}",
    )
with tab_location:
    observation_location = st.text_input(
        "Functional location",
        placeholder="Enter functional location",
        key=f"obs_location_{reset_id}",
    )
with tab_description:
    observation_description = st.text_area(
        "Site observation / description",
        placeholder="Enter the site observation details",
        height=150,
        key=f"obs_description_{reset_id}",
    )

if st.button("➕ Add observation to Master Data", type="primary", use_container_width=True):
    if not observation_equipment.strip():
        st.error("Please enter the equipment number / tag.")
    elif not observation_location.strip():
        st.error("Please enter the functional location.")
    elif not observation_description.strip():
        st.error("Please enter the observation description.")
    else:
        new_observation = pd.DataFrame([{
            "Notif.date": observation_date,
            "Description": observation_description.strip(),
            "Functional Loc.": observation_location.strip(),
            "equipment": observation_equipment.strip(),
        }])
        added = append_to_master(new_observation)
        if added:
            st.success("Site observation added to the master register.")
        else:
            st.info("This observation already exists in the master register.")
        st.session_state.observation_form_reset += 1
        st.rerun()


# 3. Master notification register and Excel download.
st.markdown("---")
st.header("3. Master Notifications Data")
master_df = clean_master_frame(st.session_state.master_data)
st.session_state.master_data = master_df

m1, m2 = st.columns(2)
m1.metric("Total records in master register", f"{len(master_df):,}")
m2.metric("Unique equipment", f"{master_df['equipment'].replace('', pd.NA).nunique():,}")

if master_df.empty:
    st.info("No records have been fetched yet. Select uploaded notifications or add a site observation.")
else:
    st.dataframe(master_df, use_container_width=True, hide_index=True)
    st.download_button(
        "📥 Download Master_Notifications_Data.xlsx",
        data=make_excel_download(master_df),
        file_name=MASTER_FILE_NAME,
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary",
        use_container_width=True,
    )

st.caption(
    "Streamlit Cloud session storage is temporary. Download the master workbook after updates. "
    "To continue in a later session, upload the previously downloaded master workbook using "
    "the optional loader at the top of this page."
)
