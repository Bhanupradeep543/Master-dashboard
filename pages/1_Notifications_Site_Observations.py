            caption=observation_photo.name,
            use_container_width=True,
        )

    submit_observation = st.form_submit_button(
        "➕ Add Site Observation",
        type="primary",
        use_container_width=True,
    )

if submit_observation:
    if not equipment_names:
        st.error("Upload the equipment master file before entering a site observation.")
    elif not observation_equipment:
        st.error("Please select an equipment name from the equipment list.")
    elif not observation_description.strip():
        st.error("Please enter the observation details.")
    else:
        selected_functional_location = equipment_mapping.get(
            observation_equipment, ""
        )

        photograph_reference = ""
        if observation_photo is not None:
            photo_extension = (
                observation_photo.name.rsplit(".", 1)[-1].lower()
                if "." in observation_photo.name else "jpg"
            )
            stored_photo_name = (
                f"{uuid.uuid4().hex}.{photo_extension}"
            )
            st.session_state.observation_photos[stored_photo_name] = {
                "data": observation_photo.getvalue(),
                "original_name": observation_photo.name,
            }
            photograph_reference = stored_photo_name

        new_observation = pd.DataFrame([{
            "Notif.date": observation_date,
            "Description": observation_description.strip(),
            "Functional Loc.": selected_functional_location,
            "equipment": observation_equipment,
            "Photograph": photograph_reference,
        }])

        added = append_to_master(new_observation)
        if added:
            st.success(
                "Site observation added to the master register. "
                f"Functional Location fetched: {selected_functional_location or 'Not available'}."
            )
        else:
            st.info("This observation already exists in the master register.")

        st.session_state.observation_form_reset += 1
        st.rerun()


# -------------------------------------------------------------------
# 4. Master register and downloads
# -------------------------------------------------------------------
st.markdown("---")
st.header("4. Master Notifications Data")

master_df = clean_master_frame(st.session_state.master_data)
st.session_state.master_data = master_df

m1, m2, m3 = st.columns(3)
m1.metric("Total records in master register", f"{len(master_df):,}")
m2.metric(
    "Unique equipment",
    f"{master_df['equipment'].replace('', pd.NA).nunique():,}",
)
m3.metric(
    "Site observation photographs",
    f"{len(st.session_state.observation_photos):,}",
)

if master_df.empty:
    st.info(
        "No records have been fetched yet. Select uploaded notifications "
        "or add a site observation."
    )
else:
    st.dataframe(master_df, use_container_width=True, hide_index=True)

    d1, d2 = st.columns(2)
    with d1:
        st.download_button(
            "📥 Download Master_Notifications_Data.xlsx",
            data=make_excel_download(master_df),
            file_name=MASTER_FILE_NAME,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary",
            use_container_width=True,
        )

    with d2:
        st.download_button(
            "🗂️ Download Master Data + Photographs (ZIP)",
            data=make_complete_zip(
                master_df, st.session_state.observation_photos
            ),
            file_name="Master_Notifications_Data_with_Photographs.zip",
            mime="application/zip",
            use_container_width=True,
        )

st.caption(
    "Storage note: Streamlit session storage is temporary. Download the Excel or ZIP "
    "after updates. The ZIP includes the master workbook and site-observation photographs. "
    "For permanent multi-user storage, connect this page to a database or shared storage."
)
