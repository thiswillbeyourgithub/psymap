/*
 * psymap user interface: renders the results of search.js.
 *
 * The HTML of the result cards is built by results.js, the print selection
 * lives in selection.js and the autocomplete lists of the advanced search
 * in autocomplete.js; this file wires them to the page.
 *
 * Everything runs in the browser from data.jsonl (plus streets-idf.jsonl
 * and france.jsonl, fetched when needed); the only network request
 * besides the static files is the optional address check (BAN geocoder of
 * the IGN, data.geopf.fr), sent only when the user presses the button.
 *
 * The query is mirrored in the URL fragment (#q=...) so a result can be
 * bookmarked or shared.
 */

import { buildIndex, search, communeCompletions, streetCompletions, mainCompletions, searchFields } from "./search.js";
import { norm } from "./streets.js";
import { searchStructures } from "./structure-search.js";
import { esc, cpoaHtml, zoneData, mergeData, ZONES, loadData, SITE, inseeDept } from "./common.js";
import { LOAD_ERROR, showError, initPage, debugMode, formatLogs, storageGet, storageSet } from "./page.js";
import { compareVersions, unseenVersions, takeSeenVersion, changelogHtml } from "./changelog.js";
import { adaptiveDebounce, RECENT_KEY, pruneRecent, addRecent, navMove } from "./searchbox.js";
import { selected, toggleSelected, renderSelBar, openPrint } from "./selection.js";
import { autocomplete } from "./autocomplete.js";
import { parseStreetList } from "./idf-streets.js";
import {
  idx, setIndex, ages, setAges, kinds, setKinds, setQuery, kindFilterHtml, structuresHtml, communeHtml, approxHtml, groupHtml, showAllHtml,
} from "./results.js";
import { allKinds, kindShown } from "./kind-filter.js";

const GEOCODER = "https://data.geopf.fr/geocodage/search";
const $ = (sel) => document.querySelector(sel);
const CLIPBOARD_ERROR = "Copie impossible dans le presse-papiers (navigateur trop ancien ou page non sécurisée).";
const input = $("#q");
const out = $("#results");

/* Zone searched (common.js ZONES and zoneData): "idf" by default, "fr" adds
 * the experimental departments outside Île-de-France. Kept across visits
 * like the ages. `fullData` is data.jsonl, plus france.jsonl once loaded;
 * `idx` is rebuilt from its zone restriction on each change (buildIndex
 * takes ~100 ms for data.jsonl alone).
 *
 * france.jsonl (the other departments, from the ANAP map, about 530 KB
 * compressed, twice data.jsonl) is only fetched the first time the zone
 * "fr" is used: most users stay in Île-de-France and should not pay for it.
 * `franceLoad` is that fetch, shared by every caller; it is reset on
 * failure so the next zone change tries again. */
const ZONE_KEY = "psymap.zone";
const savedZone = storageGet("localStorage", ZONE_KEY);
let zone = ZONES.includes(savedZone) ? savedZone : "idf";
let fullData = null;
let franceLoad = null;
let franceLoaded = false;

/* The Île-de-France street list (idf-streets.js parseStreetList, from
 * streets-idf.jsonl, about 650 KB compressed): the "did you mean" of a
 * street typed without its commune, and the street completions of the
 * search field, through idx.idfStreets (zone "idf" only). Fetched by the
 * first keystroke or search of that zone, after the first render, so the
 * page never waits for it. Optional: on failure the search works as before, with a
 * console warning and no retry before the next visit. */
let streetList = null;
let streetLoad = null;
function ensureStreets() {
  if (streetLoad || zone !== "idf") return;
  streetLoad = fetch("streets-idf.jsonl")
    .then((resp) => {
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      return resp.text();
    })
    .then(
      (text) => {
        streetList = parseStreetList(text, zoneData(fullData, "idf").communes);
        if (zone !== "idf") return;
        idx.idfStreets = streetList;
        // Redraw the query on screen with the suggestions, unless the user
        // is on its results (the redraw would lose their focus).
        if (!adv.on && !out.contains(document.activeElement)) render();
        mainList.refresh();
      },
      (err) => console.warn("streets-idf.jsonl", err),
    );
}

/* Recent searches (searchbox.js addRecent / pruneRecent: last 5, 72 h, this
 * browser only). Shown in place of the results while the search box is
 * empty, as buttons that fill it (the [data-fill] handler). A query is
 * remembered once it has results and the typing has paused for
 * RECENT_IDLE_MS, so the letters typed on the way ("12 rue l") are not
 * kept; Enter, a suggestion button or leaving the page remembers it at once.
 * A read failure (corrupted value, storage disabled) gives an empty list
 * rather than a broken page. */
const RECENT_IDLE_MS = 2000;
function readRecent() {
  try {
    return pruneRecent(JSON.parse(storageGet("localStorage", RECENT_KEY)), Date.now());
  } catch {
    return [];
  }
}
function writeRecent(list) {
  // Storage full or disabled: the feature is a convenience, skip it.
  storageSet("localStorage", RECENT_KEY, list.length ? JSON.stringify(list) : null);
}
let toRemember = "";
const remember = adaptiveDebounce(() => writeRecent(addRecent(readRecent(), toRemember, Date.now())), {
  min: RECENT_IDLE_MS,
  max: RECENT_IDLE_MS,
});
/** Buttons for the recent searches, or "" when there are none. Expired
 * entries are also deleted from the storage here, so a patient address does
 * not stay in the browser past 72 h just because nobody searched since. */
function recentHtml() {
  const list = readRecent();
  writeRecent(list);
  if (!list.length) return "";
  return `<div class="sugg recent">Recherches récentes (gardées 72 h dans ce navigateur) : ${list
    .map((e) => `<button type="button" data-fill="${esc(e.q)}">${esc(e.q)}</button>`)
    .join("")}<button type="button" id="recent-clear" class="link">Effacer</button></div>`;
}

// Query of the results on screen, so a keystroke that does not change the
// text (arrows, shift) does not search again.
let shown = null;

// "Afficher tout": search() caps the list at 12 streets and
// searchStructures() at 8 structures, so a short query stays readable. The
// button lifts both caps for the query on screen only: queryKey identifies
// that query (simple box or advanced fields), allFor the query whose button
// was pressed, so typing anything else brings the caps back.
let queryKey = "";
let allFor = null;
// Cap to pass to search/searchFields/searchStructures: undefined keeps their
// default, Infinity shows everything (slice(0, Infinity) keeps the whole list
// and their "more" count becomes 0).
const cap = () => (allFor === queryKey ? Infinity : undefined);

function render() {
  const raw = input.value;
  shown = raw;
  history.replaceState(null, "", raw ? "#q=" + encodeURIComponent(raw) : location.pathname);
  if (!raw.trim()) {
    remember.cancel();
    out.innerHTML = recentHtml();
    return;
  }
  queryKey = "q:" + raw;
  ensureStreets();
  // Kind words of the query ("cmp g14") override the type filter (results.js setQuery).
  const sr = searchStructures(idx, raw, cap());
  setQuery(sr);
  const found = showResult(search(idx, raw, cap()), "Vérifiez l'orthographe, ou utilisez « Vérifier l'adresse » ci-dessus.", structuresHtml(sr));
  if (found) {
    toRemember = raw;
    remember();
  } else remember.cancel();
}

/**
 * One line of clickable suggestions; a click types `fill` in the search field.
 * @param {string} title text before the buttons
 * @param {{fill: string, label: string}[]} items
 * @returns {string} HTML
 */
function suggHtml(title, items) {
  return `<div class="sugg">${title} : ${items
    .map((x) => `<button type="button" data-fill="${esc(x.fill)}">${esc(x.label)}</button>`)
    .join("")}</div>`;
}

/**
 * Render a search.js result (from `search` or `searchFields`).
 * @param {object} r the result
 * @param {string} hint advice after "Aucun résultat." when nothing matched
 * @param {string} before HTML shown first (results.js structuresHtml), which also
 *   counts as a result
 * @returns {boolean} whether anything was found
 */
function showResult(r, hint, before = "") {
  const html = [before];
  const names = r.suggestions.map((ci) => idx.communes[ci].name);
  if (names.length) html.push(suggHtml(r.fuzzy ? "Vouliez-vous dire" : "Communes", names.map((n) => ({ fill: n, label: n }))));
  if (r.streets.length) html.push(suggHtml("Vouliez-vous dire", r.streets));
  html.push(...r.communes.map(communeHtml));
  html.push(...r.approx.map(approxHtml));
  html.push(...r.groups.map(groupHtml));
  if (r.more) html.push(showAllHtml(r.more, "voie(s)"));
  const found = Boolean(before || r.communes.length || r.approx.length || r.groups.length || r.suggestions.length || r.streets.length);
  if (!found) {
    // In Île-de-France mode an address elsewhere finds nothing: say where to
    // look instead of only blaming the spelling.
    const other = zone === "idf" ? " Adresse hors Île-de-France ? Choisissez la zone « Toute la France » (expérimental)." : "";
    html.push(`<p class="info">Aucun résultat. ${esc(hint)}${other}</p>`);
    html.push(cpoaHtml(idx.data, "Adresse introuvable."));
  } else html.unshift(kindFilterHtml());
  out.innerHTML = html.join("");
  return found;
}

/*
 * Advanced search: commune, then street, then number, each field with an
 * autocomplete list. The commune field resolves to commune indices
 * (adv.communes), possibly several ("Paris (tous les arrondissements)");
 * the street list only offers the streets of those communes, so a picked
 * label is an exact index label and the results are unambiguous.
 * Not mirrored in the URL: the commune is only known once picked from the
 * list, a free-text "#q=" link is the shareable form.
 */
const adv = { on: false, communes: [] };
const fCommune = $("#f-commune");
const fStreet = $("#f-street");
const fNumber = $("#f-number");

/** Set the communes of the advanced search and enable the street field when
 * at least one of them has a street index (Paris, Saint-Denis, Montreuil;
 * elsewhere the commune card gives the sector directly). */
function setCommunes(communes) {
  adv.communes = communes;
  const indexed = communes.some((ci) => idx.communes[ci].streets);
  fStreet.disabled = fNumber.disabled = !indexed;
  if (!indexed) fStreet.value = fNumber.value = "";
  fStreet.placeholder = !communes.length ? "Choisissez d'abord la commune" : indexed ? "ex. rue Lecourbe" : "Pas d'index des rues";
  const note = $("#adv-note");
  note.hidden = !communes.length || indexed;
  note.textContent = "Le guide ne liste pas les rues de cette commune : son secteur (ou ses quartiers) est donné ci-dessous.";
}

function renderAdv() {
  setQuery(null);
  const street = fStreet.value.trim();
  if (!adv.communes.length) {
    out.innerHTML = fCommune.value.trim() ? `<p class="info">Choisissez une commune dans la liste.</p>` : "";
    return;
  }
  queryKey = "adv:" + JSON.stringify([adv.communes, street, fNumber.value]);
  const r = searchFields(idx, { communes: adv.communes, street, number: fNumber.value }, cap());
  if (street && !r.groups.length && !r.approx.length) {
    out.innerHTML = `<p class="info">Voie introuvable dans l'index du guide. Vérifiez l'orthographe ou choisissez une voie dans la liste.</p>${cpoaHtml(idx.data, "Adresse introuvable.")}`;
  } else if (!street && adv.communes.length > 1) {
    // "Paris (tous les arrondissements)": 20 commune cards would say nothing.
    out.innerHTML = `<p class="info">Tapez le nom de la voie.</p>`;
  } else showResult(r, "");
}

/** Redraw the results of the search mode in use, after a setting changed. */
function redraw() {
  if (adv.on) renderAdv();
  else render();
}

autocomplete(fCommune, $("#ac-commune"), (t) => communeCompletions(idx, t), (x) => {
  communeTyped.cancel();
  setCommunes(x.communes);
  renderAdv();
  if (!fStreet.disabled) fStreet.focus();
});
// Typed without picking: accepted when it is exactly a commune label
// ("Étampes", "paris 15e"), else the results wait for a pick.
// Debounced like the main search (adaptiveDebounce).
const communeTyped = adaptiveDebounce(() => {
  const exact = communeCompletions(idx, fCommune.value).find((x) => norm(x.label) === norm(fCommune.value));
  setCommunes(exact ? exact.communes : []);
  renderAdv();
});
fCommune.addEventListener("input", communeTyped);
const advTyped = adaptiveDebounce(renderAdv);
autocomplete(fStreet, $("#ac-street"), (t) => streetCompletions(idx, adv.communes, t), () => {
  advTyped.cancel();
  renderAdv();
  fNumber.focus();
});
fStreet.addEventListener("input", advTyped);
fNumber.addEventListener("input", advTyped);

$("#adv-toggle").addEventListener("click", () => {
  adv.on = !adv.on;
  document.body.classList.toggle("adv-on", adv.on);
  $("#adv").hidden = !adv.on;
  $(".bar").hidden = $("#geo").hidden = adv.on;
  $("#ban").innerHTML = "";
  const b = $("#adv-toggle");
  b.setAttribute("aria-expanded", String(adv.on));
  b.textContent = adv.on ? "Recherche simple (texte libre)" : "Recherche avancée (commune, voie, numéro)";
  if (adv.on) {
    history.replaceState(null, "", location.pathname);
    renderAdv();
    fCommune.focus();
  } else {
    render();
    input.focus();
  }
});

/** Optional address check with the national address base (BAN). */
async function geocode() {
  const box = $("#ban");
  const q = input.value.trim();
  if (q.length < 3) return;
  box.innerHTML = `<p class="small">Recherche…</p>`;
  try {
    const resp = await fetch(`${GEOCODER}?q=${encodeURIComponent(q)}&limit=5&index=address`);
    const json = await resp.json();
    // Only addresses of the departments searched (those of the zone).
    const depts = new Set(idx.communes.map((c) => c.d));
    // By INSEE code, not postcode: Corsican postcodes start with "20".
    const feats = (json.features || []).filter((f) => depts.has(inseeDept(f.properties.citycode || "")));
    box.innerHTML = feats.length
      ? `<div class="sugg">Adresses officielles : ${feats
          .map((f) => {
            const p = f.properties;
            // Arrondissement for Paris ("Paris 15e") because the index uses it.
            const city = p.district ? p.district.replace(" Arrondissement", "") : p.city;
            const fill = `${p.name} ${p.postcode} ${city}`;
            return `<button type="button" data-fill="${esc(fill)}">${esc(p.label)}</button>`;
          })
          .join("")}</div>`
      : `<p class="small">Aucune adresse trouvée ${zone === "idf" ? "en Île-de-France" : `dans les départements couverts (${[...depts].sort().join(", ")})`}.</p>`;
  } catch (e) {
    console.warn("geocoder", e);
    box.innerHTML = "";
    showError("Service d'adresses (Base Adresse Nationale) injoignable : vérifiez votre connexion. La recherche dans psymap reste possible sans lui.");
  }
}

/** Copy the "#q=..." URL fragment into the input; true if it changed it. */
function loadHash() {
  const m = location.hash.match(/^#q=(.*)$/);
  const q = m ? decodeURIComponent(m[1]) : "";
  if (q === input.value) return false;
  input.value = q;
  return true;
}

// Search while typing, after a pause that grows on slow devices (see
// adaptiveDebounce); Enter searches at once.
const typed = adaptiveDebounce(() => input.value !== shown && render());
input.addEventListener("input", typed);
// Completions of communes and streets: arrows then Enter pick one, Enter
// alone searches what is typed. The streets come once streetList is loaded
// (ensureStreets, started by the first keystroke).
input.addEventListener("input", ensureStreets);
const mainList = autocomplete(input, $("#ac-q"), (t) => mainCompletions(idx, t), () => {
  typed.cancel();
  render();
  remember.flush();
}, { openOnFocus: false, enterPicksFirst: false });
// Enter is caught as a key, not as the form "submit" event: the form has
// several text fields (advanced search) and no submit button, so browsers
// never submit it implicitly. The autocomplete fields handle Enter
// themselves (autocomplete), the number field ends the advanced search.
// Never submitted anyway (no inline handler: the Content-Security-Policy
// forbids them), in case a browser submits it implicitly.
$("#f").addEventListener("submit", (e) => e.preventDefault());
$("#f").addEventListener("keydown", (e) => {
  if (e.key !== "Enter" || !e.target.matches("#q, #f-number")) return;
  e.preventDefault();
  (adv.on ? advTyped : typed).flush();
  remember.flush();
});
// A query still waiting for its pause is remembered when leaving the page.
window.addEventListener("pagehide", () => remember.flush());
// Print selection. The checkbox toggles a structure; shift+click on the print
// button or anywhere on the structure (except links) toggles it too, so
// several structures can be gathered quickly with the mouse. A plain click on
// the print button opens the print page: with that structure alone when
// nothing is selected, else with the selection plus that structure.
document.addEventListener("change", (e) => {
  if (!e.target.matches("[data-pick]")) return;
  toggleSelected(e.target.closest("li").dataset.key, e.target.checked);
});
document.addEventListener("click", (e) => {
  const li = e.target.closest("li[data-key]");
  if (!li || e.target.matches("[data-pick]")) return;
  const key = li.dataset.key;
  if (e.shiftKey && !e.target.closest("a")) {
    e.preventDefault();
    toggleSelected(key);
  } else if (e.target.closest("[data-print]")) {
    if (selected.size) toggleSelected(key, true);
    openPrint(selected.size ? [...selected] : [key]);
  }
});
$("#sel-print").addEventListener("click", () => openPrint([...selected]));
$("#sel-clear").addEventListener("click", () => {
  for (const key of [...selected]) toggleSelected(key, false);
});
/* Keyboard navigation of the results (searchbox.js navMove): Tab from the last
 * search field goes to the result cards (straight to the structures of a
 * single card), up and down move, right and left switch between a card and
 * its structures. Structures folded in a closed "N autre(s) structure(s)"
 * are skipped. Cards and structures get tabindex -1 when focused, so the
 * templates need no change and Tab still walks through their links. */
const navGroups = () => [...out.querySelectorAll(".card, .cards > .sector")];
const navUnits = (group) => [...group.querySelectorAll("li.stl")].filter((li) => !li.closest("details:not([open])"));
const navSizes = (groups) => groups.map((x) => navUnits(x).length);
function navFocus(groups, { g, u }) {
  const el = u < 0 ? groups[g] : navUnits(groups[g])[u];
  el.tabIndex = -1;
  el.focus();
}
document.addEventListener("keydown", (e) => {
  const last = adv.on ? (fStreet.disabled ? fCommune : fNumber) : input;
  if (e.key !== "Tab" || e.shiftKey || e.target !== last) return;
  // Tab right after typing: the results of what is typed now.
  if (adv.on) {
    communeTyped.flush();
    advTyped.flush();
  } else typed.flush();
  const groups = navGroups();
  const pos = navMove(null, "Tab", navSizes(groups));
  if (!pos) return;
  e.preventDefault();
  navFocus(groups, pos);
});
// Keyboard shortcuts, outside the text fields and the dialogs, without
// Ctrl, Alt or Cmd (listed in the #keys dialog): "f" or "/" focuses the
// search field (the commune field in advanced search), arrows navigate the
// results, space ticks the focused structure, "p" opens the print page, "c"
// empties the print selection, "?" shows the shortcuts.
document.addEventListener("keydown", (e) => {
  if (e.ctrlKey || e.metaKey || e.altKey || e.target.closest("input, textarea, select, [contenteditable]") || $("dialog[open]")) return;
  const li = e.target.closest("li[data-key]");
  if (e.key === "f" || e.key === "/") {
    const field = adv.on ? fCommune : input;
    if (field.disabled) return;
    field.focus();
    field.select();
  } else if (e.key.startsWith("Arrow")) {
    const groups = navGroups();
    const g = groups.findIndex((x) => x.contains(e.target));
    const u = li ? navUnits(groups[g]).indexOf(li) : -1;
    // Only from a card or a structure itself, not from a link inside them.
    if (g < 0 || (li ? li !== e.target || u < 0 : groups[g] !== e.target)) return;
    const pos = navMove({ g, u }, e.key, navSizes(groups));
    if (!pos) return;
    navFocus(groups, pos);
  } else if (e.key === " " && li === e.target) {
    toggleSelected(li.dataset.key);
  } else if (e.key === "p" && (selected.size || li)) {
    openPrint(selected.size ? [...selected] : [li.dataset.key]);
  } else if (e.key === "c" && selected.size) {
    $("#sel-clear").click();
  } else if (e.key === "?") {
    $("#keys").showModal();
  } else return;
  e.preventDefault();
});
// Phone numbers: a tap on a touch screen follows the tel: link and calls; a
// mouse click copies the number as displayed ("01 45 65 81 09"), since a
// computer rarely places calls and the tel: link there opens an app picker.
document.addEventListener("click", async (e) => {
  const a = e.target.closest("a.tel");
  if (!a || matchMedia("(pointer: coarse)").matches) return;
  e.preventDefault();
  try {
    await navigator.clipboard.writeText(a.textContent);
    a.dataset.copied = "";
    setTimeout(() => { delete a.dataset.copied; }, 1500);
  } catch (err) {
    console.warn("clipboard", err);
    showError(CLIPBOARD_ERROR);
  }
});
document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-fill]");
  if (!b) return;
  input.value = b.dataset.fill;
  $("#ban").innerHTML = "";
  render();
  remember.flush();
  input.focus();
});
out.addEventListener("click", (e) => {
  if (e.target.closest("[data-show-all]")) {
    allFor = queryKey;
    redraw();
    return;
  }
  if (e.target.id !== "recent-clear") return;
  remember.cancel();
  writeRecent([]);
  render();
});
// Age selector: restore the saved choice, save and re-render on change.
const agesRadio = (v) => document.querySelector(`input[name="ages"][value="${v}"]`);
agesRadio(ages).checked = true;
document.addEventListener("change", (e) => {
  if (e.target.name !== "ages") return;
  setAges(e.target.value);
  if (idx) redraw();
});
/* "Réglages avancés": one checkbox per structure kind of the data
 * (meta.stkinds), plus the structures without a kind, ticked when the type
 * filter (results.js `kinds`, kind-filter.js) shows them. Built once the
 * data is loaded, rebuilt by "Tout afficher". */
function showKinds() {
  $("#kinds-list").innerHTML = Object.entries(idx.data.stkinds)
    .map(([k, label]) => `<label><input type="checkbox" data-kind="${esc(k)}"${kindShown(kinds, k) ? " checked" : ""}> ${esc(label)}</label>`)
    .join("");
  $("#kinds-none").checked = kinds.none;
}
document.addEventListener("change", (e) => {
  if (!e.target.closest("#kinds")) return;
  const off = [...document.querySelectorAll("#kinds-list input:not(:checked)")].map((x) => x.dataset.kind);
  setKinds({ off: new Set(off), none: $("#kinds-none").checked });
  if (idx) redraw();
});
// "Tout afficher", in the panel and in the line above the results
// (results.js kindFilterHtml).
document.addEventListener("click", (e) => {
  if (!e.target.closest("[data-kinds-reset]")) return;
  setKinds(allKinds());
  if (!idx) return;
  showKinds();
  redraw();
});
// Zone selector: same as the ages, but the index itself changes.
const zoneRadio = (v) => document.querySelector(`input[name="zone"][value="${v}"]`);
zoneRadio(zone).checked = true;
document.addEventListener("change", (e) => {
  if (e.target.name !== "zone") return;
  zone = e.target.value;
  storageSet("localStorage", ZONE_KEY, zone);
  // "change" fires only on a user's click, never for the zone restored at
  // load (set through .checked above), so the warning is not shown on every
  // visit of someone who stays in "fr", only each time they pick it.
  if (zone === "fr") $("#zone-fr-warn").showModal();
  if (!fullData) return;
  refreshZone();
  ensureFrance();
});
$("#geo").addEventListener("click", geocode);
$("#about-btn").addEventListener("click", () => $("#about").showModal());
$("#keys-btn").addEventListener("click", () => {
  $("#about").close();
  $("#keys").showModal();
});
// "Nouveautés" (changelog.js, changelog.json): opened once after an update
// with the releases this browser has not run yet, and from About with every
// release. changelog.json is fetched only then, not on every visit.
async function showReleases(title, pick) {
  const resp = await fetch("changelog.json");
  if (!resp.ok) throw new Error(`changelog.json: HTTP ${resp.status}`);
  const releases = pick(await resp.json());
  if (!releases.length) return;
  $("#whats-new-title").textContent = title;
  $("#whats-new-list").innerHTML = changelogHtml(releases);
  $("#whats-new").showModal();
}
$("#whats-new-btn").addEventListener("click", () => {
  $("#about").close();
  showReleases("Historique des versions", (all) => all).catch((err) => {
    console.warn("changelog", err);
    showError("Impossible de charger l'historique des versions. Vérifiez votre connexion.");
  });
});
{
  const current = globalThis.PSYMAP_CONFIG?.version;
  const seen = takeSeenVersion(current);
  if (seen && current && compareVersions(current, seen) > 0) {
    const pick = (all) => {
      const fresh = unseenVersions(all.map((r) => r.version), seen, current);
      return all.filter((r) => fresh.includes(r.version));
    };
    // Not worth a red banner: the visitor did not ask for these notes.
    showReleases("Nouveautés depuis votre dernière visite", pick).catch((err) => console.warn("changelog", err));
  }
}
// "Copier les journaux" (About): console entries recorded by logger.js, the
// searched address hidden unless the user opened the page with ?debug=1.
if (debugMode()) {
  $("#copy-logs-note").textContent = "Mode débogage : l'adresse cherchée y figure, vérifiez avant de partager.";
}
$("#copy-logs").addEventListener("click", async (e) => {
  const btn = e.currentTarget;
  const hash = location.hash.slice(1);
  let decoded = hash;
  try {
    decoded = decodeURIComponent(hash);
  } catch {
    // a malformed fragment: the raw one is hidden anyway
  }
  const text = formatLogs(globalThis.psymapLogs?.entries() ?? [], {
    version: globalThis.PSYMAP_CONFIG?.version,
    userAgent: navigator.userAgent,
    href: location.href,
    debug: debugMode(),
    secrets: [input.value, hash, decoded, decoded.replace(/^q=/, ""), ...readRecent().map((r) => r.q)],
  });
  try {
    await navigator.clipboard.writeText(text);
    btn.textContent = "Journaux copiés";
    setTimeout(() => { btn.textContent = "Copier les journaux"; }, 2000);
  } catch (err) {
    console.warn("clipboard", err);
    showError(CLIPBOARD_ERROR);
  }
});
// Smooth scroll is decorative: users who ask the system for reduced motion
// get an instant jump (CSS scroll-behavior cannot override an explicit
// behavior: "smooth" passed to scrollTo).
$("#totop").addEventListener("click", () => window.scrollTo({
  top: 0,
  behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth",
}));
$("#clear").addEventListener("click", () => {
  input.value = "";
  $("#ban").innerHTML = "";
  render();
  input.focus();
});

initPage();
$("#site").textContent = SITE;
$("#site").href = `https://${SITE}`;

/** Index the data of the current zone and show its date in the footer. */
function useZone() {
  setIndex({ ...buildIndex(zoneData(fullData, zone)), idfStreets: zone === "idf" ? streetList : null });
  const pending = zone === "fr" && !franceLoaded ? " Chargement des autres départements…" : "";
  $("#meta").textContent = `Données extraites le ${fullData.generated}.${pending}`;
}

/**
 * The #sources dialog of a result: the source links of its card, one per
 * line, each saying what was read there, without repeats (a street card
 * shows the same sector twice when several ranges share it). The sectors
 * and structures of the result come first, then the sources of the
 * discrepancies, then those of single structures (units).
 * @param {Element} box the card (.card, or .sector of a sector code search)
 */
function showSources(box) {
  const seen = new Set();
  const rank = (x) => (x.closest("li.stl") ? 2 : x.closest(".issues") ? 1 : 0);
  const items = [...box.querySelectorAll(".src")]
    .filter((x) => !seen.has(x.textContent) && seen.add(x.textContent))
    .sort((x, y) => rank(x) - rank(y));
  $("#sources-list").innerHTML = items.map((x) => `<li>${x.innerHTML}</li>`).join("");
  $("#sources").showModal();
}
out.addEventListener("click", (e) => {
  const b = e.target.closest("[data-sources]");
  if (b) showSources(b.closest(".card, .sector"));
});

/** Re-index after a zone or data change, and redraw what is on screen. */
function refreshZone() {
  useZone();
  // Communes picked in the advanced search may be outside the new zone.
  setCommunes(adv.communes.filter((ci) => ci < idx.communes.length));
  redraw();
}

/**
 * Fetch france.jsonl once (see `franceLoad`), then redraw if the zone is
 * still "fr". On failure the app keeps working with data.jsonl alone.
 */
function ensureFrance() {
  if (franceLoaded || zone !== "fr") return;
  franceLoad ??= loadData("france.jsonl").then(
    (extra) => {
      fullData = mergeData(fullData, extra);
      franceLoaded = true;
      if (zone === "fr") refreshZone();
    },
    (err) => {
      console.warn("france.jsonl", err);
      franceLoad = null;
      showError("Impossible de charger les départements hors Île-de-France (france.jsonl). Vérifiez votre connexion et rechargez la page.");
    },
  );
}

loadData()
  .then((data) => {
    fullData = data;
    useZone();
    showKinds();
    loadHash();
    renderSelBar();
    // Links to "#q=..." (or editing the URL) run a new search.
    window.addEventListener("hashchange", () => loadHash() && render());
    input.disabled = false;
    input.placeholder = "ex. 12 rue Lecourbe 75015, Étampes, rue Hoche Montreuil";
    render();
    // Ready to type, unless the user already went elsewhere during the load.
    if (document.activeElement === document.body) input.focus();
    ensureFrance();
  })
  .catch((err) => {
    console.error(err);
    out.innerHTML = "";
    showError(LOAD_ERROR);
  });
