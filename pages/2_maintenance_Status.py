        filtered_records.sort(key=lambda r: (r["unit_area"].casefold(), r["work_date"]))

    st.subheader(f"Filtered records: {len(filtered_records):,}")
    filtered_df = build_records_dataframe(filtered_records)
    st.dataframe(
        filtered_df.drop(columns=["Record ID", "Entered On"]),
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("### Equipment-wise work details, reports and photographs")

    if not filtered_records:
        st.warning("No records match the selected filters.")
    else:
        for record in filtered_records:
            heading = (
                f"{record['work_date'].strftime('%d-%m-%Y')} | "
                f"{record['equipment']} | {record['report_type']} | "
                f"WO: {record['work_order']}"
            )
            with st.expander(heading, expanded=False):
                d1, d2 = st.columns(2)
                with d1:
                    st.markdown(f"**Report Type:** {record['report_type']}")
                    st.markdown(f"**Work Order Number:** {record['work_order']}")
                    st.markdown(f"**Unit / Stage / Area:** {record['unit_area']}")
                    st.markdown(f"**Equipment Name:** {record['equipment']}")
                    st.markdown(
                        f"**Functional Location:** {record.get('functional_location', '') or 'Not available'}"
                    )
                with d2:
                    st.markdown(f"**Date:** {record['work_date'].strftime('%d-%m-%Y')}")
                    st.markdown(f"**Record ID:** `{record['record_id']}`")
                    st.markdown(f"**Entered On:** {record['entered_on']}")

                st.markdown("**Works Carried Out**")
                st.write(record["work_done"] or "Not entered")

                st.markdown("**Material Consumed**")
                st.write(record["material"] or "Not entered")

                st.markdown(f"**Supporting Report Files ({len(record['report_files'])})**")
                if record["report_files"]:
                    for index, report in enumerate(record["report_files"], start=1):
                        st.download_button(
                            label=f"⬇️ Download {report['name']}",
                            data=report["data"],
                            file_name=report["name"],
                            mime=report["type"],
                            key=f"report_{record['record_id']}_{index}",
                        )
                else:
                    st.caption("No supporting report files were attached.")

                st.markdown(f"**Photographs ({len(record['images'])})**")
                if record["images"]:
                    image_cols = st.columns(min(len(record["images"]), 3))
                    for index, photo in enumerate(record["images"]):
                        with image_cols[index % len(image_cols)]:
                            st.image(
                                photo["data"],
                                caption=photo["name"],
                                use_container_width=True,
                            )
                else:
                    st.caption("No photographs were attached to this record.")


# ------------------------------------------------------------
# Export
# ------------------------------------------------------------
st.markdown("---")
st.header("4. Download Maintenance Records")

if records:
    e1, e2 = st.columns(2)

    with e1:
        st.download_button(
            "📗 Download Excel Work Log",
            data=make_excel_bytes(records),
            file_name="NTPC_Maintenance_Work_Log.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

    with e2:
        st.download_button(
            "🗂️ Download Work Log + Reports + Photographs (ZIP)",
            data=make_complete_zip(records),
            file_name="NTPC_Maintenance_Work_Log_with_Attachments.zip",
            mime="application/zip",
            type="primary",
            use_container_width=True,
        )

    st.caption(
        "The Excel file contains the work register and report metadata. "
        "The ZIP contains the Excel file plus all uploaded report documents and photographs, "
        "grouped by Record ID."
    )
else:
    st.info("Download options will appear after at least one maintenance record is saved.")


st.caption(
    "Storage note: records and uploaded files are held only in the active Streamlit session. "
    "They are not permanently saved to GitHub or a database. Download the ZIP regularly, "
    "or connect persistent storage (for example, Supabase) before deploying for multi-user use."
)
