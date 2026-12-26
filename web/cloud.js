// Google sign-in and saved stores. Firebase loads only when config.js is filled in.
import { firebaseConfig } from "./config.js";

const CDN = "https://www.gstatic.com/firebasejs/12.10.0";
export const connected = Boolean(firebaseConfig.apiKey && firebaseConfig.projectId);
let auth, db, A, F;

export async function start(onUser) {
  if (!connected) return;
  const [{ initializeApp }, authLib, storeLib] = await Promise.all([
    import(`${CDN}/firebase-app.js`), import(`${CDN}/firebase-auth.js`), import(`${CDN}/firebase-firestore.js`),
  ]);
  A = authLib; F = storeLib;
  const app = initializeApp(firebaseConfig);
  auth = A.getAuth(app); db = F.getFirestore(app);
  A.onAuthStateChanged(auth, onUser);
}

export const signIn = () => A.signInWithPopup(auth, new A.GoogleAuthProvider());
export const signOut = () => A.signOut(auth);

const mine = () => F.collection(db, "users", auth.currentUser.uid, "stores");
export const saveStore = (store) => F.addDoc(mine(), { ...store, createdAt: F.serverTimestamp() });
export const deleteStore = (id) => F.deleteDoc(F.doc(mine(), id));
export const watchStores = (onRows, onError) =>
  F.onSnapshot(F.query(mine(), F.orderBy("createdAt", "desc"), F.limit(50)),
    (snap) => onRows(snap.docs.map((d) => ({ id: d.id, ...d.data() }))), onError);
