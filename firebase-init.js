import { initializeApp } from "https://www.gstatic.com/firebasejs/11.6.0/firebase-app.js";
import { getAnalytics, isSupported as analyticsSupported, logEvent } from "https://www.gstatic.com/firebasejs/11.6.0/firebase-analytics.js";
import {
  getAuth,
  signInWithEmailAndPassword,
  createUserWithEmailAndPassword,
  updateProfile,
  signOut as firebaseSignOut,
  onAuthStateChanged
} from "https://www.gstatic.com/firebasejs/11.6.0/firebase-auth.js";
import {
  getFirestore,
  collection,
  addDoc,
  serverTimestamp,
  doc,
  getDoc,
  getDocs,
  query,
  where,
  orderBy,
  limit,
  onSnapshot,
  runTransaction,
  Timestamp,
  updateDoc,
  deleteDoc
} from "https://www.gstatic.com/firebasejs/11.6.0/firebase-firestore.js";

const firebaseConfig = {
  apiKey: "AIzaSyDirB4jqjCQggjrUUbIs7IiFQdVBpYNzM4",
  authDomain: "kaviro-a2c7a.firebaseapp.com",
  projectId: "kaviro-a2c7a",
  storageBucket: "kaviro-a2c7a.firebasestorage.app",
  messagingSenderId: "102786444120",
  appId: "1:102786444120:web:c07b9195b679ba435fd32d",
  measurementId: "G-H72VJHN8GE"
};


const firebaseApp = initializeApp(firebaseConfig);
const auth = getAuth(firebaseApp);
const db = getFirestore(firebaseApp);

let analytics = null;
analyticsSupported()
  .then((ok) => {
    if (ok) analytics = getAnalytics(firebaseApp);
  })
  .catch((error) => console.warn("Firebase Analytics is unavailable:", error));

function track(eventName, params = {}) {
  if (!analytics) return;
  try {
    logEvent(analytics, eventName, params);
  } catch (error) {
    console.warn("Firebase Analytics event failed:", error);
  }
}

function requireSignedInUser() {
  const user = auth.currentUser;
  if (!user) throw new Error("Sign in to save or view this information.");
  return user;
}

function validateCampCode(value) {
  const campCode = String(value || "").trim().toUpperCase();
  if (!/^[A-Z0-9][A-Z0-9_-]{2,31}$/.test(campCode)) {
    throw new Error("Camp Code must be 3–32 letters, numbers, hyphens, or underscores.");
  }
  return campCode;
}

function validateCampZone(zone) {
  if (!["good", "watch", "risk"].includes(zone)) {
    throw new Error("Select a valid screening zone.");
  }
  return zone;
}

function validateDiagnosticCase(payload = {}) {
  const centerName = String(payload.centerName || "").trim();
  const tokenNumber = String(payload.tokenNumber || "").trim();
  const patientName = String(payload.patientName || "").trim();
  const age = Number(payload.age);
  const sex = String(payload.sex || "").trim();
  const symptoms = String(payload.symptoms || "").trim();
  const medicationsLabs = String(payload.medicationsLabs || "").trim();
  const pastScarPercent = Number(payload.pastScarPercent);
  const futureRhythmPercent = Number(payload.futureRhythmPercent);

  if (!centerName || centerName.length > 120) {
    throw new Error("Center Name must be 1–120 characters.");
  }
  if (!tokenNumber || tokenNumber.length > 80) {
    throw new Error("Token # must be 1–80 characters.");
  }
  if (!patientName || patientName.length > 120) {
    throw new Error("Patient Name must be 1–120 characters.");
  }
  if (!Number.isInteger(age) || age < 0 || age > 120) {
    throw new Error("Patient Age must be a whole number from 0 to 120.");
  }
  if (!["male", "female", "other"].includes(sex)) {
    throw new Error("Select a valid patient sex.");
  }
  if (symptoms.length > 1200 || medicationsLabs.length > 1600) {
    throw new Error("Symptoms or medication/lab details are too long.");
  }
  if (
    !Number.isFinite(pastScarPercent) ||
    pastScarPercent < 0 ||
    pastScarPercent > 100 ||
    !Number.isFinite(futureRhythmPercent) ||
    futureRhythmPercent < 0 ||
    futureRhythmPercent > 100
  ) {
    throw new Error("ECG analysis returned invalid risk scores.");
  }

  return {
    centerName,
    tokenNumber,
    patientName,
    age,
    sex,
    symptoms,
    medicationsLabs,
    pastScarPercent,
    futureRhythmPercent
  };
}

function diagnosticCaseFromSnapshot(snapshot, uid) {
  const data = snapshot.data({ serverTimestamps: "estimate" });
  const createdAt = data.createdAt?.toDate?.();
  if (
    data.createdByUid !== uid ||
    typeof data.centerName !== "string" ||
    !data.centerName.length ||
    data.centerName.length > 120 ||
    typeof data.tokenNumber !== "string" ||
    !data.tokenNumber.length ||
    data.tokenNumber.length > 80 ||
    typeof data.patientName !== "string" ||
    !data.patientName.length ||
    data.patientName.length > 120 ||
    !Number.isInteger(data.age) ||
    data.age < 0 ||
    data.age > 120 ||
    !["male", "female", "other"].includes(data.sex) ||
    typeof data.symptoms !== "string" ||
    data.symptoms.length > 1200 ||
    typeof data.medicationsLabs !== "string" ||
    data.medicationsLabs.length > 1600 ||
    !Number.isFinite(data.pastScarPercent) ||
    data.pastScarPercent < 0 ||
    data.pastScarPercent > 100 ||
    !Number.isFinite(data.futureRhythmPercent) ||
    data.futureRhythmPercent < 0 ||
    data.futureRhythmPercent > 100 ||
    typeof data.reviewed !== "boolean" ||
    !(createdAt instanceof Date) ||
    !Number.isFinite(createdAt.getTime())
  ) {
    throw new Error("A diagnostic case contains invalid data.");
  }

  return {
    id: snapshot.id,
    centerName: data.centerName,
    tokenNumber: data.tokenNumber,
    patientName: data.patientName,
    age: data.age,
    sex: data.sex,
    symptoms: data.symptoms,
    medicationsLabs: data.medicationsLabs,
    pastScarPercent: data.pastScarPercent,
    futureRhythmPercent: data.futureRhythmPercent,
    reviewed: data.reviewed,
    createdAt: createdAt.toISOString()
  };
}

window.onFirebaseLogin = async ({ mode, name, email, password }) => {
  const cleanEmail = String(email || "").trim().toLowerCase();
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(cleanEmail)) {
    throw new Error("Use an email address. Phone sign-in requires SMS verification.");
  }

  let credential;
  if (mode === "register") {
    credential = await createUserWithEmailAndPassword(auth, cleanEmail, password);
    const displayName = String(name || "").trim();
    if (displayName) {
      await updateProfile(credential.user, { displayName });
    }
    track("kaviro_register", { method: "email" });
  } else if (mode === "signin") {
    credential = await signInWithEmailAndPassword(auth, cleanEmail, password);
    track("kaviro_login", { method: "email" });
  } else {
    throw new Error("Unsupported authentication mode.");
  }

  const u = credential.user;
  return {
    uid: u.uid,
    name: u.displayName || cleanEmail.split("@")[0],
    email: u.email || cleanEmail
  };
};

window.onFirebaseLogout = async () => {
  await firebaseSignOut(auth);
  track("kaviro_logout");
};

onAuthStateChanged(auth, (user) => {
  window.dispatchEvent(new CustomEvent("kaviro:firebase-auth", { detail: { user: user || null } }));
});

window.KAVIRO_FIREBASE = {
  app: firebaseApp,
  auth,
  db,
  track,
  async saveScreeningSummary(payload = {}) {
    const currentUser = auth.currentUser;
    if (!currentUser) {
      throw new Error("Sign in before saving a screening summary.");
    }

    const pastScarPercent = Number(payload.pastScarPercent);
    const futureRhythmPercent = Number(payload.futureRhythmPercent);
    const source = String(payload.source || "").trim();
    const summaryText = String(payload.summaryText || "").trim();
    if (
      !Number.isFinite(pastScarPercent) ||
      pastScarPercent < 0 ||
      pastScarPercent > 100 ||
      !Number.isFinite(futureRhythmPercent) ||
      futureRhythmPercent < 0 ||
      futureRhythmPercent > 100 ||
      source.length > 80 ||
      summaryText.length > 2000
    ) {
      throw new Error("Screening summary contains invalid values.");
    }

    const docRef = await addDoc(collection(db, "screening_summaries"), {
      uid: currentUser.uid,
      source,
      pastScarPercent,
      futureRhythmPercent,
      summaryText,
      createdAt: serverTimestamp()
    });
    track("kaviro_save_summary", { authenticated: Boolean(currentUser) });
    return docRef.id;
  },

  async incrementCampZoneCount(campCodeValue, zoneValue) {
    const user = requireSignedInUser();
    const campCode = validateCampCode(campCodeValue);
    const zone = validateCampZone(zoneValue);
    const counterRef = doc(db, "health_camp_counters", `${campCode}_${zone}`);
    const count = await runTransaction(db, async (transaction) => {
      const snapshot = await transaction.get(counterRef);
      const currentCount = snapshot.exists() ? snapshot.data().count : 0;
      if (!Number.isInteger(currentCount) || currentCount < 0 || currentCount >= 10000000) {
        throw new Error("Camp counter contains an invalid value.");
      }

      const nextCount = currentCount + 1;
      const update = {
        campCode,
        zone,
        count: nextCount,
        updatedByUid: user.uid,
        updatedAt: serverTimestamp()
      };
      if (!snapshot.exists()) update.createdAt = serverTimestamp();
      transaction.set(counterRef, update, { merge: true });
      return nextCount;
    });
    track("kaviro_camp_zone_recorded", { zone });
    return { campCode, zone, count };
  },

  async getCampZoneCounts(campCodeValue) {
    requireSignedInUser();
    const campCode = validateCampCode(campCodeValue);
    const snapshot = await getDocs(
      query(collection(db, "health_camp_counters"), where("campCode", "==", campCode))
    );
    const counts = { good: 0, watch: 0, risk: 0 };
    snapshot.forEach((counter) => {
      const data = counter.data();
      if (
        data.campCode !== campCode ||
        !Object.prototype.hasOwnProperty.call(counts, data.zone) ||
        !Number.isInteger(data.count) ||
        data.count < 0
      ) {
        throw new Error("Camp summary contains invalid data.");
      }
      counts[data.zone] += data.count;
    });
    return counts;
  },

  async saveMedicationRefill(payload = {}) {
    const user = requireSignedInUser();
    const medicineName = String(payload.medicineName || "").trim();
    const intervalDays = Number(payload.intervalDays);
    if (!medicineName || medicineName.length > 120) {
      throw new Error("Enter a medicine name of 1–120 characters.");
    }
    if (![15, 30].includes(intervalDays)) {
      throw new Error("Choose a 15-day or 30-day reminder.");
    }

    const startedAt = Timestamp.now();
    const nextRefillDate = new Date();
    nextRefillDate.setDate(nextRefillDate.getDate() + intervalDays);
    const docRef = await addDoc(collection(db, "medication_refills"), {
      uid: user.uid,
      medicineName,
      intervalDays,
      startedAt,
      nextRefillAt: Timestamp.fromDate(nextRefillDate),
      createdAt: serverTimestamp(),
      updatedAt: serverTimestamp()
    });
    track("kaviro_refill_reminder_saved", { interval_days: intervalDays });
    return docRef.id;
  },

  async listMedicationRefills() {
    const user = requireSignedInUser();
    const snapshot = await getDocs(
      query(collection(db, "medication_refills"), where("uid", "==", user.uid))
    );
    return snapshot.docs.map((refill) => {
      const data = refill.data();
      if (
        data.uid !== user.uid ||
        typeof data.medicineName !== "string" ||
        ![15, 30].includes(data.intervalDays) ||
        typeof data.nextRefillAt?.toDate !== "function"
      ) {
        throw new Error("A saved refill reminder contains invalid data.");
      }
      return {
        id: refill.id,
        medicineName: data.medicineName,
        intervalDays: data.intervalDays,
        nextRefillAt: data.nextRefillAt.toDate().toISOString()
      };
    });
  },

  async markMedicationRefilled(refillId) {
    const user = requireSignedInUser();
    if (typeof refillId !== "string" || !refillId.trim() || refillId.includes("/")) {
      throw new Error("Invalid refill reminder.");
    }
    const refillRef = doc(db, "medication_refills", refillId);
    const snapshot = await getDoc(refillRef);
    if (!snapshot.exists() || snapshot.data().uid !== user.uid) {
      throw new Error("Refill reminder was not found in your account.");
    }
    const intervalDays = snapshot.data().intervalDays;
    if (![15, 30].includes(intervalDays)) {
      throw new Error("Saved refill interval is invalid.");
    }
    const nextRefillDate = new Date();
    nextRefillDate.setDate(nextRefillDate.getDate() + intervalDays);
    await updateDoc(refillRef, {
      nextRefillAt: Timestamp.fromDate(nextRefillDate),
      updatedAt: serverTimestamp()
    });
    return true;
  },

  async deleteMedicationRefill(refillId) {
    requireSignedInUser();
    if (typeof refillId !== "string" || !refillId.trim() || refillId.includes("/")) {
      throw new Error("Invalid refill reminder.");
    }
    await deleteDoc(doc(db, "medication_refills", refillId));
    return true;
  },

  async saveDiagnosticCase(payload = {}) {
    const user = requireSignedInUser();
    const caseData = validateDiagnosticCase(payload);
    const caseRef = await addDoc(collection(db, "diagnostic_cases"), {
      ...caseData,
      createdByUid: user.uid,
      createdAt: serverTimestamp(),
      reviewed: false,
      reviewedAt: null,
      reviewedByUid: null
    });
    track("kaviro_diagnostic_case_saved", {
      priority:
        caseData.pastScarPercent >= 50 || caseData.futureRhythmPercent >= 50
    });
    return caseRef.id;
  },

  watchDiagnosticCases(onCases, onError) {
    const user = requireSignedInUser();
    if (typeof onCases !== "function" || typeof onError !== "function") {
      throw new Error("Diagnostic queue callbacks are required.");
    }

    const casesQuery = query(
      collection(db, "diagnostic_cases"),
      where("createdByUid", "==", user.uid),
      orderBy("createdAt", "desc"),
      limit(100)
    );
    return onSnapshot(
      casesQuery,
      snapshot => {
        try {
          const cases = snapshot.docs
            .map(caseSnapshot => diagnosticCaseFromSnapshot(caseSnapshot, user.uid))
            .sort((a, b) => Date.parse(b.createdAt) - Date.parse(a.createdAt));
          onCases(cases);
        } catch (error) {
          onError(error);
        }
      },
      onError
    );
  },

  async markDiagnosticCaseReviewed(caseId) {
    const user = requireSignedInUser();
    if (typeof caseId !== "string" || !caseId.trim() || caseId.includes("/")) {
      throw new Error("Invalid diagnostic case.");
    }

    const caseRef = doc(db, "diagnostic_cases", caseId);
    const snapshot = await getDoc(caseRef);
    if (!snapshot.exists() || snapshot.data().createdByUid !== user.uid) {
      throw new Error("Diagnostic case was not found in your account.");
    }
    if (snapshot.data().reviewed === true) return false;

    await updateDoc(caseRef, {
      reviewed: true,
      reviewedAt: serverTimestamp(),
      reviewedByUid: user.uid
    });
    track("kaviro_diagnostic_case_reviewed");
    return true;
  }
};