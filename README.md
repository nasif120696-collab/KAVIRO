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