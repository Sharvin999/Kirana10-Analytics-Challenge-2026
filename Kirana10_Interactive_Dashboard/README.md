# Kirana10 Business Intelligence Dashboard

A read-only, static executive analytics dashboard for the Hack4Hack Analytics Challenge 2026 — Kirana10 Round 1.

## What is included

- Executive overview with clean monthly operating performance and reconciliation of raw dashboard GMV to clean delivered-order GMV.
- September-to-November contribution-margin bridge.
- FEST50 campaign economics.
- App v4.9 vs v5.0 overall and city-level conversion comparisons.
- October channel CAC comparison.
- Store late-delivery performance, B03 weekly trend, city refund incidence and refund-anomaly review signals.
- 90-day action priorities with explicitly labelled what-if scenarios.
- Methodology, assumptions and limitations.
- Six navigable dashboard sections with period and city filters. The city selector updates all applicable metrics and charts across the dashboard, including financials, the margin bridge, campaign economics, app conversion, city CAC, store operations and refund diagnostics.

## Data and privacy

The dashboard uses only aggregated, derived analysis outputs. It does **not** include the original six CSV files, order IDs, customer IDs, device IDs, pincodes, or individual customer-level rows. The rider identifiers shown are the four flagged IDs from the supplied challenge analysis and should be treated as investigation leads, not proof of misconduct.

**The dashboard contains derived challenge results. A public Vercel URL makes the aggregated figures and analysis accessible to anyone with the URL. Check the event's pre-results sharing instructions before making the site public.**

## Run locally

This is a dependency-free static site: **no `npm install`, build step, API keys or database are required**. Python 3 is sufficient. The dashboard loads its aggregated data from `data/dashboard-data.json`, so serve the folder over HTTP rather than opening the HTML file directly.

```powershell
cd path\to\Kirana10_Interactive_Dashboard
python -m http.server 8000
```

Open `http://localhost:8000` in your browser. Do not open `index.html` with `file://`; the browser needs to load the JSON data file over HTTP.

## Design and accessibility

The interface uses a larger type scale, higher-contrast labels, more generous card spacing, clearer navigation, and larger chart/table labels. KPI cards no longer use the decorative corner shape that previously crowded the top-right icon. The layout adapts for tablet and mobile screens.

## Deploy to Vercel after obtaining permission

1. Add the contents of this folder to a dedicated GitHub repository (or a dashboard folder in your challenge repo, if the organizer approves that arrangement).
2. Import the repository into Vercel.
3. Choose **Other** as the framework preset.
4. Leave the Build Command empty and set the Output Directory to `.` (project root).
5. Deploy and test all six sections on desktop and mobile.

This app has no API, database, authentication or server-side processing. All figures are embedded in `data/dashboard-data.json` and rendered in the browser. Anyone who can access the deployed site can inspect this file, so do not treat a hard-to-guess URL as access control.

## Data conventions

- Currency: INR.
- Reporting timezone: IST (UTC+05:30).
- Unless stated otherwise, financial and operations summaries are based on clean delivered orders.
- App conversion uses `app_sessions_daily.csv` for 1 September–30 November 2026, as required by the problem statement.
- CAC uses October 2026 marketing spend divided by non-QA October sign-ups by acquisition channel. The city filter uses the city recorded in `customers.csv` for CAC and joins to city-level marketing spend.
- Pune POS adjustment: amounts for stores P01–P03 from 15 September 2026 onward are divided by 100 based on an observed paise-to-rupee discontinuity. This is an analytical inference, not an explicit source instruction; it is disclosed in the dashboard.
- Financial, campaign, store and refund metrics use the service city associated with the fulfilling store in `stores.csv`. App conversion uses the city recorded in `app_sessions_daily.csv`. CAC uses customer home city from `customers.csv`. The dashboard documents these data-source definitions in its methodology section.
- The action-plan slider is an illustrative gross-discount-spend scenario. It is not a forecast of incremental contribution margin.

## Files

```text
Kirana10_Interactive_Dashboard/
├── index.html
├── styles.css
├── app.js
├── data/
│   └── dashboard-data.json
└── README.md
```
