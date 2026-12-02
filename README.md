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