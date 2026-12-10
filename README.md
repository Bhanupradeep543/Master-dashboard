# NTPC Korba Maintenance & Procurement Dashboard

A Streamlit multipage application with three independent manual-upload modules:

1. Notifications & Site Observations
2. Material Procurement Status
3. SAP Notifications Analysis

## Repository structure

```text
.
├── app.py
├── utils.py
├── requirements.txt
└── pages/
    ├── 1_Notifications_Site_Observations.py
    ├── 2_Material_Procurement_Status.py
    └── 3_SAP_Notifications_Analysis.py
```

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy on Streamlit Community Cloud

1. Push all files and the `pages` folder to GitHub.
2. In Streamlit Community Cloud, open the app's settings.
3. Set the Main file path to `app.py`.
4. Save and reboot the app.

## Upload formats

- Page 1: `.xlsx`, `.xls`, `.csv`
- Page 2: `.xlsx`, `.xls`, `.csv`
- Page 3: one or more `.xlsx` / `.csv` files, one file per plant.

## SAP page required columns

Each plant file must contain these exact headers:

- `Notif.date`
- `equipment`
- `Description`
- `Functional Loc.`

## Notes

- The first two pages automatically detect common column headings. Detection is best-effort; verify the detected columns against the source workbook.
- If your workbook uses different headings, add the actual header to the relevant `*_candidates` list in the corresponding page file.
- Uploads are held in the active Streamlit session and are not written to GitHub or a permanent database.
- The SAP defect categories use keyword matching. A notification can match more than one category if its description contains keywords from multiple patterns.
- The equipment interval calculation is a simple indicative calculation (520 weeks divided by notification count), not a statistically validated failure interval.
- The forecast uses the average gap between recorded notifications. Treat it as a basic estimate, not a predictive-maintenance model.
