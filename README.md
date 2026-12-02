# KAVIRO

## Google Places hospital search

The backend uses Google Places Nearby Search (New) when `GOOGLE_MAPS_API_KEY`
is set. Enable Places API (New) and billing in Google Cloud, and restrict the
key to that API. This request uses the Nearby Search Pro SKU, which is
billable; configure quotas and a budget.

In PowerShell, set the rotated, restricted key and then start the backend:

```powershell
$env:GOOGLE_MAPS_API_KEY = "YOUR_RESTRICTED_API_KEY"
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8765
```

The key is read by the backend and must not be added to source files or GitHub.
If Places is unavailable or the key is not configured, the backend falls back
to OpenStreetMap Overpass providers.

## Vercel hospital search

Vercel serves the frontend as a static site and uses
`api/hospitals/nearby.py` for the live-search endpoint. Set
`GOOGLE_MAPS_API_KEY` in the Vercel project under **Settings → Environment
Variables** for Production (and Preview if needed), using a newly rotated key
restricted to Places API (New). Redeploy after saving the variable. Without a
configured key, the endpoint tries OpenStreetMap Overpass providers.

## Clinic, camp, and refill tools

The Clinic Kiosk creates a printable, one-page pre-visit summary from the most
recent Quick Check. The Patient ID is used only in the current browser session
and on the printout; it is not sent to Firebase.

Health Camp Mode and Pharmacy Refill Companion require a signed-in Firebase
account. Camp data is limited to aggregate Good/Watch/Risk counts by Camp Code;
patient names and IDs are not saved with those counts. Refill records are
private to the signed-in account. Browser refill notifications require
permission and are checked only while KAVIRO is open.

The Diagnostic & Doctor Portal saves patient details and ECG screening scores
in the `diagnostic_cases` collection. Cases are readable only by the
authenticated account that created them; the original ECG file is not stored
in Firestore. The live queue shows the newest 100 cases for that account.

Before using camp counters, refill records, or diagnostic cases in a deployed
environment, deploy the updated Firestore rules and query index:

```powershell
firebase deploy --only firestore:rules,firestore:indexes
```
