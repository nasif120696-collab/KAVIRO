(() => {
  "use strict";

  const firebaseMethod = name => {
    const method = window.KAVIRO_FIREBASE?.[name];
    if (typeof method !== "function") {
      throw new Error("Firebase is not ready. Retry after signing in.");
    }
    return method.bind(window.KAVIRO_FIREBASE);
  };

  const apiBaseUrl =
    window.location.protocol === "file:" ? "http://127.0.0.1:8765" : "";
  const apiUrl = path => `${apiBaseUrl}${path}`;

  const API = {
    url(path) {
      return apiUrl(path);
    },

    async requestJSON(url, options = {}) {
      let response;
      try {
        response = await fetch(apiUrl(url), options);
      } catch {
        if (window.location.protocol === "file:") {
          throw new Error(
            "Local KAVIRO server not reachable. Start it with .\\.venv\\Scripts\\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8765, then try again."
          );
        }
        throw new Error(
          "Could not connect to the KAVIRO server. Check your connection or deployment and try again."
        );
      }

      let data;

      try {
        data = await response.json();
      } catch {
        throw new Error(`Server returned an invalid response (${response.status}).`);
      }

      if (!response.ok) {
        throw new Error(
          data?.detail || data?.error || `Request failed (${response.status}).`
        );
      }

      if (data?.error) throw new Error(data.error);
      return data;
    },

    async checkPresent(featureArray) {
      return this.requestJSON("/predict/present", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ features: featureArray })
      });
    },

    async scanECG(file) {
      if (!file) throw new Error("Please select an ECG file.");

      const form = new FormData();
      form.append("file", file);

      const res = await this.requestJSON("/predict/ecg", {
        method: "POST",
        body: form
      });
      window.KAVIRO_FIREBASE?.track("kaviro_scan_ecg", { file_type: file.type || file.name.split(".").pop() });
      return res;
    },

    async scanReport(text = "", file = null) {
      const form = new FormData();
      form.append("text", text || "");
      if (file) form.append("file", file);

      const res = await this.requestJSON("/predict/report", {
        method: "POST",
        body: form
      });
      window.KAVIRO_FIREBASE?.track("kaviro_scan_report", { has_file: Boolean(file) });
      return res;
    },

    async recordCampScreening(campCode, zone) {
      const code = String(campCode || "").trim().toUpperCase();
      if (!/^[A-Z0-9][A-Z0-9_-]{2,31}$/.test(code)) {
        throw new Error("Camp Code must be 3–32 letters, numbers, hyphens, or underscores.");
      }
      if (!["good", "watch", "risk"].includes(zone)) {
        throw new Error("Select a valid screening zone.");
      }

      return firebaseMethod("incrementCampZoneCount")(code, zone);
    },

    async getCampZoneCounts(campCode) {
      const code = String(campCode || "").trim().toUpperCase();
      if (!/^[A-Z0-9][A-Z0-9_-]{2,31}$/.test(code)) {
        throw new Error("Camp Code must be 3–32 letters, numbers, hyphens, or underscores.");
      }
      return firebaseMethod("getCampZoneCounts")(code);
    },

    async saveMedicationRefill(payload = {}) {
      const medicineName = String(payload.medicineName || "").trim();
      const intervalDays = Number(payload.intervalDays);
      if (!medicineName || medicineName.length > 120) {
        throw new Error("Enter a medicine name of 1–120 characters.");
      }
      if (![15, 30].includes(intervalDays)) {
        throw new Error("Choose a 15-day or 30-day reminder.");
      }

      return firebaseMethod("saveMedicationRefill")({
        medicineName,
        intervalDays
      });
    },

    async listMedicationRefills() {
      return firebaseMethod("listMedicationRefills")();
    },

    async markMedicationRefilled(id) {
      const refillId = String(id || "").trim();
      if (!refillId || refillId.includes("/")) {
        throw new Error("Invalid refill reminder.");
      }
      return firebaseMethod("markMedicationRefilled")(refillId);
    },

    async deleteMedicationRefill(id) {
      const refillId = String(id || "").trim();
      if (!refillId || refillId.includes("/")) {
        throw new Error("Invalid refill reminder.");
      }
      return firebaseMethod("deleteMedicationRefill")(refillId);
    },

    openNearestCardiacHospital() {
      window.KAVIRO_FIREBASE?.track("kaviro_open_hospital_map");

      const mapsSearch = query =>
        `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(query)}`;

      const mapWindow = window.open("about:blank", "_blank");
      if (mapWindow) mapWindow.opener = null;

      const openMap = url => {
        if (mapWindow) {
          mapWindow.location.href = url;
        } else {
          window.location.href = url;
        }
      };

      const fallbackUrl = mapsSearch("cardiac hospital emergency near me");

      if (!navigator.geolocation) {
        openMap(fallbackUrl);
        return;
      }

      navigator.geolocation.getCurrentPosition(
        position => {
          const lat = position.coords.latitude.toFixed(6);
          const lng = position.coords.longitude.toFixed(6);
          openMap(mapsSearch(`cardiac hospital emergency near ${lat},${lng}`));
        },
        () => openMap(fallbackUrl),
        { enableHighAccuracy: true, timeout: 7000, maximumAge: 30000 }
      );
    }
  };

  window.KAVIRO_AI = API;

  document.addEventListener("DOMContentLoaded", () => {
    const searchInput =
      document.getElementById("mq") ||
      Array.from(document.querySelectorAll("input")).find(el =>
        (el.placeholder || "").toLowerCase().includes("medicine")
      );

    const findStatusText = () =>
      Array.from(document.querySelectorAll("span, p, div")).find(
        el =>
          el.children.length === 0 &&
          el.id !== "kaviro-safe-panel" &&
          (
            (el.textContent || "").includes("Not yet registered") ||
            (el.textContent || "").includes("Searching database") ||
            (el.textContent || "").includes("Registered Cardiac Medicine")
          )
      );

    const getSafePanel = () => {
      let panel = document.getElementById("kaviro-safe-panel");
      if (panel) return panel;
      if (!searchInput) return null;

      const searchRow = searchInput.closest("div") || searchInput.parentElement;

      panel = document.createElement("div");
      panel.id = "kaviro-safe-panel";
      panel.style.cssText =
        "display:none;margin-top:12px;padding:14px 16px;border-radius:16px;" +
        "background:#ffffff;border:1px solid rgba(153,27,27,0.18);" +
        "box-shadow:0 8px 22px rgba(0,0,0,0.06);text-align:left;" +
        "max-height:48vh;overflow-y:auto;";

      searchRow.insertAdjacentElement("afterend", panel);
      return panel;
    };

    const resetPanel = () => {
      const panel = document.getElementById("kaviro-safe-panel");

      if (panel) {
        panel.style.display = "none";
        panel.replaceChildren();
      }

      const status = findStatusText();
      if (status) {
        status.textContent = "Not yet registered • এখনো নিবন্ধিত নয়";
      }
    };

    const showResult = result => {
      const panel = getSafePanel();
      if (!panel || !result || !result.category) return;

      panel.replaceChildren();
      panel.style.display = "block";

      const heading = document.createElement("div");
      heading.textContent = "SERVER RESULT • সার্ভারের ফলাফল";
      heading.style.cssText =
        "font-size:11px;font-weight:700;letter-spacing:0.08em;" +
        "color:#991b1b;margin-bottom:6px;";

      const category = document.createElement("div");
      category.textContent = String(result.category);
      category.style.cssText =
        "font-size:13px;line-height:1.45;white-space:pre-line;color:#111827;";

      const footer = document.createElement("div");
      footer.style.cssText =
        "margin-top:8px;padding-top:6px;border-top:1px solid rgba(0,0,0,0.08);" +
        "font-size:11.5px;line-height:1.4;color:#4b5563;";

      const confidence = document.createElement("strong");
      confidence.textContent =
        Number.isFinite(Number(result.confidence))
          ? `${Number(result.confidence)}%`
          : "Not provided";

      footer.append(
        document.createTextNode("Confidence • আস্থা: "),
        confidence,
        document.createTextNode(
          " • Confirm with a doctor or pharmacist. KAVIRO is a screening aid, not a diagnosis. • ডাক্তার বা ফার্মাসিস্টের সাথে নিশ্চিত করুন। কাভিরো স্ক্রিনিং সহায়ক, রোগ নির্ণয় নয়।"
        )
      );

      panel.append(heading, category, footer);
    };

    if (searchInput) {
      const listId = "kaviro-med-datalist";
      let datalist = document.getElementById(listId);

      if (!datalist) {
        datalist = document.createElement("datalist");
        datalist.id = listId;
        document.body.appendChild(datalist);
      }

      searchInput.setAttribute("list", listId);

      let suggestionTimer = null;
      let latestRequest = 0;

      searchInput.addEventListener("input", () => {
        const value = searchInput.value.trim();

        if (!value) {
          clearTimeout(suggestionTimer);
          datalist.replaceChildren();
          resetPanel();
          return;
        }

        const status = findStatusText();
        if (status) status.textContent = "Searching database...";

        clearTimeout(suggestionTimer);

        suggestionTimer = setTimeout(async () => {
          const requestNumber = ++latestRequest;

          try {
            const result = await API.requestJSON(
              `/suggest/medicine?q=${encodeURIComponent(value)}`
            );

            if (requestNumber !== latestRequest) return;

            datalist.replaceChildren();

            (result.suggestions || []).forEach(item => {
              const option = document.createElement("option");
              option.value = String(item);
              datalist.appendChild(option);
            });
          } catch (error) {
            console.error("Medicine suggestion error:", error);
          }
        }, 250);
      });

      let searchInProgress = false;

      const runSearch = async () => {
        const query = searchInput.value.trim();

        if (!query || searchInProgress) {
          if (!query) resetPanel();
          return;
        }

        searchInProgress = true;

        try {
          const result = await API.scanReport(query);
          const mmiss = document.getElementById("mmiss");
          if (mmiss) mmiss.textContent = "";

          if (!result?.category) {
            resetPanel();
            return;
          }

          const status = findStatusText();
          if (status) {
            status.textContent =
              "Registered Cardiac Medicine • নিবন্ধিত হৃদরোগের ওষুধ";
          }

          showResult(result);
        } catch (error) {
          console.error("Medicine lookup error:", error);
          const mmiss = document.getElementById("mmiss");
          if (mmiss) mmiss.textContent = error.message || "Medicine search failed.";
        } finally {
          searchInProgress = false;
        }
      };

      searchInput.addEventListener(
        "keydown",
        event => {
          if (event.key === "Enter") {
            event.preventDefault();
            event.stopImmediatePropagation();
            runSearch();
          }
        },
        true
      );

      searchInput.addEventListener("change", runSearch);
      searchInput.addEventListener("search", () => {
        if (!searchInput.value.trim()) resetPanel();
      });
    }

    document.querySelectorAll('input[type="file"]').forEach(input => {
      input.addEventListener(
        "change",
        async event => {
          const file = event.target.files?.[0];
          if (!file) return;

          const isECG =
            input.id === "file" ||
            Boolean(input.closest('[data-page="ecg"], #ecg-view, .ecg-upload, #clinic'));

          const isReport =
            input.id === "mfile" ||
            Boolean(input.closest('[data-page="meds"], #meds, .report-upload'));

          if (!isECG && !isReport) return;

          event.preventDefault();
          event.stopImmediatePropagation();
          input.disabled = true;

          try {
            const mnote = document.getElementById("mnote");
            if (mnote) mnote.textContent = "";

            if (isECG) {
              const result = await API.scanECG(file);
              window.dispatchEvent(
                new CustomEvent("kaviro:ecg-result", {
                  detail: { file, result }
                })
              );
            } else {
              const result = await API.scanReport(file.name, file);
              showResult(result);
              window.dispatchEvent(
                new CustomEvent("kaviro:report-result", {
                  detail: { file, result }
                })
              );
            }
          } catch (error) {
            console.error("AI file prediction error:", error);
            if (isECG) {
              window.dispatchEvent(
                new CustomEvent("kaviro:ecg-error", {
                  detail: { file, message: error.message || "ECG analysis failed." }
                })
              );
            } else {
              const mnote = document.getElementById("mnote");
              if (mnote) {
                mnote.textContent = error.message || "Report analysis failed.";
              }
            }
          } finally {
            input.disabled = false;
            event.target.value = "";
          }
        },
        true
      );
    });
  });
})();