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
  serverTimestamp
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
  }
};