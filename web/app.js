import("./scene.js").catch(() => {}); // decoration only: the form and login must work even if a photo fails to load
import("./night.js").catch(() => {});
import("./skyline.js").catch(() => {});
import { dashboardUrl } from "./config.js";
import { ZIPPTO, nightResult, rupees } from "./calc.js";
import * as cloud from "./cloud.js";

const $ = (s) => document.querySelector(s);
const form = $("#store-form");
const NUMBERS = Object.keys(ZIPPTO);
let user = null, ready = false, stopWatching = null;

// Dashboard link: local copy while developing, public address once deployed
const local = ["localhost", "127.0.0.1"].includes(location.hostname);
const dash = dashboardUrl || (local ? "http://localhost:8501" : "");
document.querySelectorAll("[data-dashboard]").forEach((a) => { if (dash) a.href = dash; else a.hidden = true; });

// Inside the Streamlit app the page sits in a frame, so the button asks the app to switch pages.
if (new URLSearchParams(location.search).has("streamlitUrl")) {
  const tell = (type, more) => parent.postMessage({ isStreamlitMessage: true, type: `streamlit:${type}`, ...more }, "*");
  tell("componentReady", { apiVersion: 1 });
  document.querySelectorAll("[data-dashboard]").forEach((a) => a.addEventListener("click", (e) => {
    if (e.ctrlKey || e.metaKey) return; // opening in a new tab works as usual
    e.preventDefault(); tell("setComponentValue", { value: Date.now(), dataType: "json" });
  }));
}

function say(text, bad = false) {
  const el = $("#message");
  el.textContent = text; el.classList.toggle("bad", bad);
}

function readForm() {
  const s = { name: form.elements.name.value.trim(), city: form.elements.city.value.trim() };
  NUMBERS.forEach((k) => { s[k] = form.elements[k].valueAsNumber; });
  return s;
}

function showResult() {
  const s = readForm();
  if (NUMBERS.some((k) => !Number.isFinite(s[k]))) return;
  const { perOrder, profit, breakEven } = nightResult(s);
  $("#profit").textContent = rupees(Math.abs(profit));
  $("#result").classList.toggle("loss", profit < 0);
  $("#profit-label").textContent = profit < 0 ? "lost per night" : "earned per night";
  $("#per-order").textContent = rupees(perOrder);
  $("#needed").textContent = breakEven ?? "None";
  const gap = breakEven === null ? 0 : breakEven - s.orders;
  $("#advice").textContent =
    breakEven === null ? "Each order loses money before the store is paid for, so more orders make it worse. Raise the fee or cut costs first."
    : gap > 0 ? `You need ${gap} more ${gap === 1 ? "order" : "orders"} a night to cover the store.`
    : "This store covers its night cost.";
  drawCurve(s, perOrder, profit, breakEven);
  drawSplit(s, perOrder);
  document.querySelectorAll(".presets button").forEach((b) => b.setAttribute("aria-pressed", String(Number(b.dataset.orders) === s.orders && b.dataset.city === s.city)));
}

// Nightly profit for every order count, with this store marked on the line
function drawCurve(s, perOrder, profit, breakEven) {
  const most = Math.max(100, Math.ceil((s.orders * 1.25) / 50) * 50), at = (n) => perOrder * n - s.storeCost;
  const top = Math.max(at(most), s.storeCost * 0.4, 1), low = Math.min(-s.storeCost, at(most), -1);
  const X = (n) => 8 + (n / most) * 384, Y = (v) => 14 + ((top - v) / (top - low)) * 136, zero = Y(0);
  const cross = breakEven === null ? most : Math.min(most, s.storeCost / perOrder);
  const roomLeft = X(cross) > 150; // the line runs below zero on the left and above it on the right
  $("#curve").innerHTML = `
    <path class="down" d="M${X(0)} ${zero}L${X(0)} ${Y(at(0))}L${X(cross)} ${Y(at(cross))}L${X(cross)} ${zero}Z"/>
    <path class="gain" d="M${X(cross)} ${zero}L${X(most)} ${Y(at(most))}L${X(most)} ${zero}Z" ${cross >= most ? "hidden" : ""}/>
    <path class="zero" d="M8 ${zero}H392"/><path class="line" d="M${X(0)} ${Y(at(0))}L${X(most)} ${Y(at(most))}"/>
    ${breakEven !== null && breakEven <= most ? `<text x="${X(cross) + (roomLeft ? -12 : 12)}" y="${zero + (roomLeft ? -10 : 20)}" text-anchor="${roomLeft ? "end" : "start"}">break even at ${breakEven}</text>` : ""}
    <circle cx="${X(s.orders)}" cy="${Y(profit)}" r="8"/>`;
  const slider = $("#slider"); slider.max = most; slider.value = s.orders;
}

// Where the money from one average order goes
function drawSplit(s, perOrder) {
  const store = s.orders > 0 ? s.storeCost / s.orders : null, goods = (s.marginPct / 100) * (s.orderValue - s.discounts);
  const rows = [["Earned on goods", goods], ["Delivery fee", s.fee], ["Rider", -s.rider], ["Packaging", -s.packaging], ["Share of store cost", store === null ? null : -store]];
  const most = Math.max(...rows.map(([, v]) => Math.abs(v ?? 0)), 1);
  $("#split-title").textContent = store === null ? "Each order" : `Each order ${perOrder - store < 0 ? "loses" : "earns"} ${rupees(Math.abs(perOrder - store))}`;
  $("#split").replaceChildren(...rows.map(([name, v]) => {
    const li = document.createElement("li"), label = document.createElement("span"), bar = document.createElement("i"), fill = document.createElement("b"), num = document.createElement("strong");
    label.textContent = name; num.textContent = v === null ? "–" : rupees(v); fill.style.width = `${(Math.abs(v ?? 0) / most) * 100}%`;
    li.className = v < 0 ? "cost" : "income"; bar.append(fill); li.append(label, bar, num); return li;
  }));
}

function drawStores(rows) {
  const list = $("#stores");
  list.replaceChildren(...rows.map((r) => {
    const li = document.createElement("li");
    const label = document.createElement("div");
    const name = document.createElement("strong"); name.textContent = r.name;
    const more = document.createElement("span"); more.textContent = [r.city, `${r.orders} orders a night`].filter(Boolean).join(", ");
    label.append(name, more);
    const money = document.createElement("b");
    const { profit } = nightResult(r);
    money.textContent = `${rupees(profit)} a night`; money.className = profit < 0 ? "neg" : "pos";
    const del = document.createElement("button");
    del.type = "button"; del.className = "text"; del.textContent = "Delete"; del.setAttribute("aria-label", `Delete ${r.name}`);
    del.onclick = () => confirm(`Delete ${r.name}? This can't be undone.`) &&
      cloud.deleteStore(r.id).catch(() => say("Couldn't delete that store. Try again.", true));
    li.append(label, money, del);
    return li;
  }));
  $("#no-stores").hidden = rows.length > 0;
}

function onUser(u) {
  user = u; ready = true;
  stopWatching?.(); stopWatching = null;
  $("#signin").hidden = Boolean(u); $("#account").hidden = !u; $("#saved").hidden = !u;
  $("#save").textContent = u ? "Save this store" : "Sign in with Google to save";
  if (u) {
    $("#who").textContent = u.displayName || u.email;
    stopWatching = cloud.watchStores(drawStores, () => say("Couldn't load your saved stores. Reload the page to try again.", true));
  } else drawStores([]);
}

async function signIn() {
  if (!cloud.connected) { say("Google sign-in isn't connected yet. The calculator works without it.", true); $("#message").scrollIntoView({ block: "center" }); return false; }
  if (!ready) { say("Sign-in is still loading. Try again in a moment.", true); return false; }
  try { await cloud.signIn(); say(""); return true; }
  catch (e) {
    if (e.code === "auth/popup-closed-by-user" || e.code === "auth/cancelled-popup-request") say("Sign-in was closed before it finished.");
    else if (e.code === "auth/popup-blocked") say("Your browser blocked the Google window. Allow pop-ups for this page and try again.", true);
    else if (e.code === "auth/unauthorized-domain") say("Google sign-in isn't switched on for this address yet. The calculator works without it.", true);
    else say("Google sign-in didn't work. Check your connection and try again.", true);
    return false;
  }
}

form.addEventListener("input", showResult);
$("#slider").addEventListener("input", (e) => { form.elements.orders.value = e.target.value; showResult(); });
document.querySelectorAll(".presets button").forEach((b) => b.addEventListener("click", () => {
  NUMBERS.forEach((k) => { form.elements[k].value = ZIPPTO[k]; });
  form.elements.orders.value = b.dataset.orders; form.elements.city.value = b.dataset.city; showResult();
}));
form.addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!user && !(await signIn())) return;
  const btn = $("#save"); btn.disabled = true;
  try { await cloud.saveStore(readForm()); say("Store saved."); }
  catch { say("Couldn't save the store. Check your connection and try again.", true); }
  finally { btn.disabled = false; }
});
form.addEventListener("invalid", (e) => { const d = e.target.closest("details"); if (d) d.open = true; }, true);
$("#signin").addEventListener("click", signIn);
$("#signout").addEventListener("click", () => cloud.signOut());

NUMBERS.forEach((k) => { form.elements[k].value = ZIPPTO[k]; });
showResult();
cloud.start(onUser).catch(() => say("Couldn't load Google sign-in. The calculator still works.", true));
