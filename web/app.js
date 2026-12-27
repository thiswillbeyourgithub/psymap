/*
 * psymap user interface: renders the results of search.js.
 *
 * Everything runs in the browser from data.jsonl; the only network request
 * besides the static files is the optional address check (BAN geocoder of
 * the IGN, data.geopf.fr), sent only when the user presses the button.
 *
 * The query is mirrored in the URL fragment (#q=...) so a result can be
 * bookmarked or shared.
 */

import {
  buildIndex, search, communeSectorSummary, communeCompletions, streetCompletions, searchFields,
} from "./search.js";
import { norm, streetLabel } from "./streets.js";
import { searchStructures, isCmp, isHospitalUnit, structureId } from "./structure-search.js";
import {
  esc, tel, sourceLink, placeIssues, issuesHtml, tierHtml, cpoaHtml, src, zoneData, mergeData, ZONES, structure,
  extrasHtml, structureKey, holder, sectorKind, unitCode, unitKinds, unitLabel, UNIT_LABELS, loadData,
  sectorWebHtml, SITE, inseeDept,
} from "./common.js";
import { LOAD_ERROR, showError, initPage, debugMode, formatLogs, storageGet, storageSet } from "./page.js";
import { compareVersions, unseenVersions, takeSeenVersion, changelogHtml } from "./changelog.js";
import { adaptiveDebounce, RECENT_KEY, pruneRecent, addRecent, navMove } from "./searchbox.js";

const GEOCODER = "https://data.geopf.fr/geocodage/search";
const $ = (sel) => document.querySelector(sel);
const input = $("#q");
const out = $("#results");
let idx = null;

/* Structures picked for the print page, as common.js structureKey strings.
 * Kept across searches (a patient may need an adult and a child CMP, or two
 * addresses) and across reloads of the tab (sessionStorage, which is never
 * shared with other tabs and is dropped when the tab closes). Every storage
 * access goes through page.js storageGet/storageSet, which never throw:
 * with cookies blocked the page works, without remembering anything. */
const SEL_KEY = "psymap.selection";
function readSelection() {
  try {
    const keys = JSON.parse(storageGet("sessionStorage", SEL_KEY));
    return Array.isArray(keys) ? keys : [];
  } catch {
    return []; // corrupted value
  }
}
const selected = new Set(readSelection());

/* Which sectors to show: "a" adult only, "c" child only, "both". Kept across
 * visits in localStorage (unlike the selection above, it is a lasting
 * preference: a child psychiatrist always wants the child sectors). Applied
 * when rendering (sectorsHtml, structuresHtml), so a change re-renders. */
const AGES_KEY = "psymap.ages";
const AGES = ["both", "a", "c"];
const savedAges = storageGet("localStorage", AGES_KEY);
let ages = AGES.includes(savedAges) ? savedAges : "both";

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

/** Whether the age selector shows sectors of this kind ("a" or "c"). */
const showKind = (kind) => ages === "both" || ages === kind;
/** Whether the age selector shows a search hit: a sector structure by the
 * letter of its sector code, a unit ("U<j>") by the ages it takes. */
const showHit = (code) => (code.startsWith("U") ? unitKinds(holder(idx.data, code)).some(showKind) : showKind(sectorKind(code)));

const PRINTER_SVG = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9V2h12v7"/><path d="M6 18H4a2 2 0 01-2-2v-5a2 2 0 012-2h16a2 2 0 012 2v5a2 2 0 01-2 2h-2"/><path d="M6 14h12v8H6z"/></svg>`;

/** Source link, PDF page or ANAP map (common.js sourceLink bound to the loaded data). */
// `key` is the source of the record, see common.js src.
const srcLink = (key, page, what) => sourceLink(idx.data, key, page, what);
// Each link text says what psymap read in that source ("Secteurs de la
// commune : carte ANAP ..."), so the #sources dialog of a card (showSources)
// is a list of what comes from where.
const SOURCES_BTN = `<button type="button" class="link srcbtn" data-sources>Sources</button>`;
/**
 * A result card, with a "Sources" button when its body has source links.
 * @param {string} head HTML of the heading
 * @param {string} body HTML
 * @returns {string} HTML
 */
const card = (head, body) => `<article class="card"><h2>${head}${body.includes('class="src"') ? SOURCES_BTN : ""}</h2>${body}</article>`;
/** Admonition of the issues of a commune ({insee}) or a sector ({code}), see common.js placeIssues. */
const issuesAt = (where) => issuesHtml(idx.data, placeIssues(idx.data, where));

/**
 * One structure: a checkbox to add it to the print selection, its details,
 * and a print button (see the click handler for shift+click). Shared by the
 * sector cards and the structure search results.
 * @param {string} code code of the sector or unit holding the structure
 *   (common.js holder)
 * @param {object} x `structure(sector, i)` plus its index `i`
 * @param {string} extra HTML appended to the details (sector codes in the
 *   structure search results)
 */
function structureLi(code, x, extra = "") {
  const key = structureKey(code, x.i);
  const on = selected.has(key);
  return `<li class="stl${on ? " sel" : ""}" data-key="${esc(key)}">
    <input type="checkbox" class="pick" data-pick${on ? " checked" : ""} aria-label="Ajouter à la page à imprimer" title="Ajouter à la page à imprimer">
    <div class="stb"><span class="sn">${esc(x.name)}</span>${x.site ? `<span class="sa">${esc(x.site)}</span>` : ""}${x.addr ? `<span class="sa">${esc(x.addr)}</span>` : ""}${x.phones.map(tel).join(" ")}${extrasHtml(x)}${x.src ? srcLink(x.src, 0, "Fiche de la structure") : ""}${extra}</div>
    <button type="button" class="icon-btn" data-print aria-label="Page à imprimer pour le patient" title="Page à imprimer pour le patient (Maj+clic : ajouter à la sélection)">${PRINTER_SVG}</button>
  </li>`;
}

/**
 * Sector cards and structures matching a sector code or a structure name
 * ("75G16", "cmp javel", "hopital de jour"), shown above the address results.
 * @param {{sectors: string[], structures: Array<{name: string, hits: Array<{code: string, i: number}>}>, more: number}} r
 *   from searchStructures
 * @returns {string} HTML, empty when nothing matched
 */
function structuresHtml(r) {
  // The sector letter tells adult (G, "général") from child (I, "infanto-juvénile").
  // Typed sector codes are shown whatever the age selector says: the user
  // asked for that sector.
  const cards = r.sectors.map((code) => sectorHtml(code, sectorKind(code), true));
  // Structures keep only the sectors of the selected ages; one shared by
  // adult and child sectors stays if either is selected.
  const shown = r.structures.map((x) => ({ ...x, hits: x.hits.filter((h) => showHit(h.code)) })).filter((x) => x.hits.length);
  // .cards spaces the blocks out ("g18" lists one card per department).
  const wrap = (blocks) => (blocks.length ? `<div class="cards">${blocks.join("")}</div>` : "");
  if (!shown.length) return wrap(cards);
  const items = shown.map(({ hits }) => {
    const { code, i } = hits[0];
    // Where the structure is listed: its sectors, then its unit lists
    // labeled by category, e.g. "Secteurs 95G01, 95G02" and
    // "Intersectoriel, secteurs 95G01, 95G02".
    // Unit labels are framed like on the sector cards (unitsHtml).
    const sectors = hits.filter((h) => !h.code.startsWith("U")).map((h) => h.code);
    const units = [...new Set(hits.filter((h) => h.code.startsWith("U")).map((h) => unitLabel(holder(idx.data, h.code))))];
    const extra =
      (sectors.length ? `<span class="note">Secteur${sectors.length > 1 ? "s" : ""} ${esc(sectors.join(", "))}</span>` : "") +
      units.map((n) => `<span class="note ulabel">${esc(n)}</span>`).join("");
    return structureLi(code, { i, ...structure(holder(idx.data, code), i) }, extra);
  });
  const more = r.more ? showAllHtml(r.more, "structure(s)") : "";
  return wrap([...cards, `<div class="sector"><div class="sh"><b>Structures correspondantes</b></div><ul class="st">${items.join("")}</ul>${more}</div>`]);
}

/**
 * Card of a sector: its structures, units, notes, issues and source.
 * @param {string} code sector code
 * @param {"a"|"c"} kind age of the card
 * @param {boolean} [alone] a result by itself (sector code search), with its
 *   own "Sources" button; inside a commune or street card, that card's
 *   button lists its sources
 */
function sectorHtml(code, kind, alone = false) {
  const s = idx.data.sectors[code];
  const title = kind === "a" ? "Adulte" : "Enfant / ado";
  // A street table can leave the child sector of some numbers blank (Toulouse).
  if (!code) return `<div class="sector"><div class="sh"><span class="kind">${title}</span> <b>?</b></div><p class="warn">Secteur non précisé par la source pour ces numéros : renseignez-vous auprès de celle-ci.</p></div>`;
  if (!s) return `<div class="sector"><div class="sh"><span class="kind">${title}</span> <b>${esc(code || "?")}</b></div><p class="warn">Secteur introuvable dans le guide.</p>${cpoaHtml(idx.data, "Secteur introuvable.")}</div>`;
  // CMP first (already sorted at build time), then the hospitalization
  // units, the others behind a toggle.
  const all = s.st.map((_, i) => ({ i, ...structure(s, i) }));
  const cmp = all.filter((x) => isCmp(x.name));
  const first = cmp.length ? cmp : all.slice(0, 1);
  const main = [...first, ...all.filter((x) => !first.includes(x) && isHospitalUnit(x.name))];
  const rest = all.filter((x) => !main.includes(x));
  const st = (x) => structureLi(code, x);
  const notes = [];
  if (s.shared.length) notes.push(`Bloc commun avec ${s.shared.map(esc).join(", ")}.`);
  if (!s.own) notes.push("Pas de page propre dans le guide : coordonnées tirées d'une liste intersectorielle.");
  // ANAP sectors: the map gives the établissement désigné, not its CMPs.
  // Same text as parser/llm_pages.py NO_STRUCTURE.
  if (!s.st.length) notes.push("Pas de coordonnées dans la source : contactez l'établissement désigné pour connaître le CMP du secteur.");
  // Searched without result (data/websites.csv): said so, unless one of its
  // structures has its own website.
  if (s.w === "" && !s.st.some((x) => x.w)) notes.push("Pas de site web trouvé pour ce secteur.");
  return `<div class="sector">
    <div class="sh"><span class="kind">${title}</span> <b>${esc(code)}</b>${alone ? SOURCES_BTN : ""}</div>
    ${s.att ? `<div class="att">${esc(s.att)}</div>` : ""}
    ${sectorWebHtml(s.w)}
    <ul class="st">${main.map(st).join("")}</ul>
    ${rest.length ? `<details><summary>${rest.length} autre(s) structure(s)</summary><ul class="st">${rest.map(st).join("")}</ul></details>` : ""}
    ${unitsHtml(code, kind, s)}
    ${notes.length ? `<p class="note">${notes.join(" ")}</p>` : ""}
    ${issuesAt({ code })}
    ${srcLink(src(s), s.page, `${s.st.length ? "Structures" : "Établissement désigné"} du secteur ${code}`)}
  </div>`;
}

/**
 * Units of a sector card: the structures the guide lists outside the
 * sector blocks (intersector, non-sectorized and emergency lists, see
 * common.js holder) that concern this sector, in collapsed groups whose
 * title says how they relate to it:
 *   - the units serving this sector (`s` of the unit), by category;
 *   - the units of its zone of proximity that serve no given sector;
 *   - the units of the whole department (emergency services).
 * Each unit also says its category and the sectors it serves
 * (common.js unitLabel), and only the units of the card's age are shown
 * (the zone of an adult sector lists child structures too).
 * A unit also printed in the sector block, or in two lists, is shown once
 * (same structure, see structure-search.js structureId).
 * @param {string} code sector code
 * @param {"a"|"c"} kind age of the card
 * @param {object} s data.sectors[code]
 * @returns {string} HTML, "" when no unit concerns the sector
 */
function unitsHtml(code, kind, s) {
  const own = new Set(s.st.map((_, i) => structureId(structure(s, i))));
  const rels = [...(idx.bySector.get(code) || []), ...(idx.byDept.get(s.d) || []).map((j) => ({ j, rel: "d" }))];
  const groups = new Map(GROUPS.map((g) => [g.id, []]));
  const seen = new Set();
  for (const { j, rel } of rels) {
    const u = idx.data.units[j];
    const x = structure(u, 0);
    const id = structureId(x);
    if (own.has(id) || seen.has(id) || !unitKinds(u).includes(kind)) continue;
    seen.add(id);
    const gid = rel === "s" ? `s-${u.cat}` : rel;
    groups.get(gid).push(structureLi(unitCode(j), { i: 0, ...x }, `<span class="note ulabel">${esc(unitLabel(u))}</span>${srcLink(src(u), u.page, `Autres structures (${UNIT_LABELS[u.cat].toLowerCase()})`)}`));
  }
  return GROUPS.filter((g) => groups.get(g.id).length)
    .map((g) => `<details class="units"><summary>${groups.get(g.id).length} ${g.title}</summary><ul class="st">${groups.get(g.id).join("")}</ul></details>`)
    .join("");
}

// Groups of unitsHtml, in display order: id ("s-<category>" for the units
// serving the sector, "z" zone, "d" department) and summary after the count.
const GROUPS = [
  { id: "s-inter", title: "structure(s) intersectorielle(s) desservant ce secteur" },
  { id: "s-nonsect", title: "structure(s) non sectorisée(s) desservant ce secteur" },
  { id: "s-urg", title: "service(s) d'urgences de ce secteur" },
  { id: "z", title: "autre(s) structure(s) de la zone de proximité (non rattachées à ce secteur)" },
  { id: "d", title: "service(s) d'urgences et structure(s) pour tout le département" },
];

/** The two sectors of an index row or commune part, side by side. */
const sectorsHtml = (a, c) => {
  const cards = [showKind("a") ? sectorHtml(a, "a") : "", showKind("c") ? sectorHtml(c, "c") : ""];
  // A single card spans the whole width.
  return `<div class="pair${ages === "both" ? "" : " one"}">${cards.join("")}</div>`;
};

const STATUS = {
  match: "",
  parity: `<p class="warn">Le numéro n'entre dans une tranche qu'en ignorant la parité (pair / impair) : vérifiez dans le guide.</p>`,
  check: `<p class="warn">Tranche de numéros non reconnue automatiquement : lisez-la.</p>`,
  choose: `<p class="info">Rue partagée entre plusieurs secteurs : précisez le numéro ou choisissez la tranche.</p>`,
  outside: `<p class="warn">Le numéro n'entre dans aucune tranche listée : vérifiez dans le guide.</p>`,
};

/**
 * One index row: commune, house-number range, sectors, source.
 * @param {object} r street row (search.js buildIndex)
 * @param {boolean} withSectors full sector cards, or only the codes
 * @param {string} head HTML put first in the row heading, e.g. the street
 *   and distance of a row near an approximate street ("à 81 m : Cardinet rue")
 */
function rowHtml(r, withSectors, head = "") {
  const c = idx.communes[r.commune];
  return `<div class="row">
    <div class="rh">${head}<span class="cm">${esc(c.name)}</span>${r.qualifier ? ` <span class="ql">n° ${esc(r.qualifier)}</span>` : ` <span class="ql">toute la voie</span>`}</div>
    ${withSectors ? sectorsHtml(r.adult, r.child) : `<div class="codes">${esc(r.adult)} / ${esc(r.child)}</div>`}
    ${srcLink(src(c), r.page, "Secteurs de la voie (index des rues)")}
  </div>`;
}

function groupHtml(g) {
  const area = g.otherArea
    ? `<p class="warn">Trouvée dans un autre arrondissement / une autre commune que celle saisie (le guide contient quelques erreurs d'arrondissement) : vérifiez.</p>`
    : "";
  // With several "best" rows (no number typed) the sectors are shown only
  // once per distinct pair, to keep the page short on mobile.
  const seen = new Set();
  const best = g.best
    .map((r) => {
      const k = r.adult + r.child;
      const full = !seen.has(k);
      seen.add(k);
      return rowHtml(r, full);
    })
    .join("");
  const others = g.others.length
    ? `<details><summary>${g.others.length} autre(s) tranche(s) / arrondissement(s) de cette voie</summary>${g.others.map((r) => rowHtml(r, false)).join("")}</details>`
    : "";
  // A number outside every listed range may be a guide gap or a wrong
  // number: the CPOA can orient the patient meanwhile.
  const cpoa = g.status === "outside" ? cpoaHtml(idx.data, "Numéro hors des tranches du guide.") : "";
  // Issues of the communes of the shown rows (a street is in one commune,
  // or in a few for an arrondissement mismatch).
  const communes = [...new Set(g.best.map((r) => r.commune))].map((ci) => idx.communes[ci]);
  const issues = [...new Set(communes.map((c) => c.insee))].map((insee) => issuesAt({ insee })).join("");
  // The commune or arrondissement next to the street name, as on the commune cards.
  const where = [...new Set(communes.map((c) => c.name))].join(", ");
  return card(`${esc(streetLabel(g.label))} <span class="cp">${esc(where)}</span>`, `${STATUS[g.status]}${area}${issues}${best}${others}${cpoa}`);
}

/**
 * A street missing from the guide index but known to the Base Adresse
 * Nationale (search.js approxVoies): the sectors of the nearest indexed
 * streets, one row per distinct sector pair, nearest first. Flagged
 * "approximatif": a new street usually takes the sector of its
 * neighbours, but a sector border may run between them, hence the advice
 * to confirm with the CMP.
 * @param {object} v approximate street {name, commune, id, near: [{s, m}]}
 * @returns {string} HTML card
 */
function approxHtml(v) {
  const c = idx.communes[v.commune];
  const rows = v.near.map(({ s, m }) => rowHtml(s, true, `à ${m} m : ${esc(streetLabel(s.label))}, `)).join("");
  const several = v.near.length > 1 ? `<p class="warn">Les voies indexées proches relèvent de secteurs différents : la limite passe peut-être par cette voie.</p>` : "";
  return card(
    `${esc(v.name)} <span class="cp">${esc(c.name)}</span> <span class="tag">approximatif</span>`,
    `<p class="warn">Voie absente de l'index des rues du guide (créée ou renommée depuis son édition ?). Secteur estimé d'après les voies indexées les plus proches : à confirmer auprès du CMP du secteur.</p>
    ${several}${issuesAt({ insee: c.insee })}${rows}${srcLink("ban", v.id, "Position de la voie")}${tierHtml(idx.data, c.d)}`,
  );
}

/**
 * Source links of a commune part. A Psycom guide gives both sectors on one
 * index page (`page`); the Hauts-de-France arrêté has one table per age,
 * so the adult sector is on `page` and the child one on `pc`. A commune
 * absent from the map whose ages come from two documents
 * (commune_checks.fill_absent) cites the child one in `gc`.
 * @example partSources({d: "60", g: "hdf-arrete"}, {page: 38, pc: 122})
 *   // two links: "Secteur adulte : arrêté ..., page 38 du PDF", "Secteur enfant : ..., page 122 du PDF"
 */
function partSources(c, p) {
  // A former commune kept next to a street table (Lomme in Lille) has its own source.
  const s = p.g ?? src(c);
  if (p.pc === undefined) return srcLink(s, p.page, "Secteurs de la commune");
  return `${showKind("a") ? srcLink(s, p.page, "Secteur adulte de la commune") : ""}${showKind("c") ? srcLink(p.gc ?? s, p.pc, "Secteur enfant de la commune") : ""}`;
}

/**
 * Links to the official documents confirming the sectors of an ANAP commune
 * (`chk`, parser/commune_checks.py), for the ages shown. A fourth item "h"
 * (llm_pages.HOSPITAL_CHECK): the document lists the communes of a hospital,
 * so only the hospital of the sector is confirmed; shown after the sector
 * confirmations.
 * @example checkSources({chk: [["a", "hdf-arrete", 25], ["c", "hdf-arrete", 61], ["a", "dac34", 37, "h"]]})
 *   // three links: "Secteur adulte confirmé par : arrêté ..., page 25 du PDF", "Secteur enfant confirmé par : ...",
 *   // "Établissement du secteur adulte confirmé par : DAC 34 ..."
 */
function checkSources(c) {
  const shown = (c.chk ?? []).filter(([kind]) => showKind(kind));
  return [...shown.filter((x) => x[3] !== "h"), ...shown.filter((x) => x[3] === "h")]
    .map(([kind, key, page, tier]) => {
      const what = `${kind === "a" ? "adulte" : "enfant"} confirmé par`;
      return srcLink(key, page, tier === "h" ? `Établissement du secteur ${what}` : `Secteur ${what}`);
    })
    .join("");
}

/** The rows of the parts of commune `c`, e.g. one per sector pair of a split city. */
function partsHtml(c) {
  const multi = c.parts.length > 1;
  return c.parts
    .map(
      (p) => `<div class="row">
      ${multi || p.part ? `<div class="rh"><span class="cm">${esc(p.label)}</span></div>` : ""}
      ${sectorsHtml(p.a, p.c)}
      ${partSources(c, p)}
    </div>`,
    )
    .join("")
    .concat(checkSources(c));
}

function communeHtml(c) {
  const name = `${esc(c.name)} <span class="cp">${esc(c.cp.join(", "))}</span>`;
  // Discrepancies of the sources about this commune (a Toulouse quartier
  // listed by two CMPs), above its sectors.
  const issues = issuesAt({ insee: c.insee });
  // Reliability of the department's sources, last on the card.
  const tier = tierHtml(idx.data, c.d);
  if (c.streets && c.parts.every((p) => p.part)) {
    // Paris arrondissements, Saint-Denis and Montreuil streets: the sector
    // depends on the street. A former commune the street table leaves out
    // (Lomme in Lille) keeps its own part.
    const sum = communeSectorSummary(idx, c.i);
    return card(
      name,
      `${issues}
      <p class="info">Le secteur dépend de la rue : tapez aussi le nom de la rue.</p>
      <p class="small">Secteurs de cette commune dans l'index : ${sum.map((x) => `${esc(x.adult)} / ${esc(x.child)} (${x.n} voies)`).join(", ")}</p>${partsHtml(c)}${tier}`,
    );
  }
  if (!c.parts.length) {
    // Only Psycom guides have maps to fall back on; a commune missing from
    // another source has no guide entry under its department.
    const g = idx.data.guides[src(c)];
    const where = g ? `Commune absente de l'index du guide ${esc(g.title)}. Consultez les cartes du guide.` : "Commune absente des sources.";
    return card(name, `<p class="warn">${where}</p>${issues}${g ? srcLink(src(c), 1, "Cartes des secteurs (guide)") : ""}${cpoaHtml(idx.data, "Secteur introuvable.")}${tier}`);
  }
  const multi = c.parts.length > 1;
  const parts = partsHtml(c);
  const streetHint = c.streets ? `<p class="info">Pour cette commune le guide a aussi un index des rues : tapez la rue pour être sûr.</p>` : "";
  // The ANAP map gives the sectors of a split city (Nice: 6 adult sectors)
  // but not which quartier goes to which.
  const unknownSplit = idx.data.guides[src(c)].link ? " La source ne dit pas lesquels : renseignez-vous auprès des établissements désignés." : "";
  const split = multi ? `<p class="info">Commune partagée entre plusieurs secteurs : le quartier décide.${unknownSplit}</p>` : "";
  return card(name, `${split}${issues}${streetHint}${parts}${tier}`);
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

/**
 * Count of the results left out by a cap, with the button that shows them.
 * @param {number} more how many were left out
 * @param {string} what what they are, e.g. "voie(s)"
 * @returns {string} HTML
 */
function showAllHtml(more, what) {
  return `<p class="small">… ${more} autre(s) ${what} non affichée(s). <button type="button" class="link" data-show-all>Afficher tout</button></p>`;
}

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
  const found = showResult(search(idx, raw, cap()), "Vérifiez l'orthographe, ou utilisez « Vérifier l'adresse » ci-dessus.", structuresHtml(searchStructures(idx, raw, cap())));
  if (found) {
    toRemember = raw;
    remember();
  } else remember.cancel();
}

/**
 * Render a search.js result (from `search` or `searchFields`).
 * @param {object} r the result
 * @param {string} hint advice after "Aucun résultat." when nothing matched
 * @param {string} before HTML shown first (structuresHtml), which also
 *   counts as a result
 * @returns {boolean} whether anything was found
 */
function showResult(r, hint, before = "") {
  const html = [before];
  if (r.suggestions.length) {
    html.push(
      `<div class="sugg">${r.fuzzy ? "Vouliez-vous dire" : "Communes"} : ${r.suggestions
        .map((ci) => `<button type="button" data-fill="${esc(idx.communes[ci].name)}">${esc(idx.communes[ci].name)}</button>`)
        .join("")}</div>`,
    );
  }
  html.push(...r.communes.map(communeHtml));
  html.push(...r.approx.map(approxHtml));
  html.push(...r.groups.map(groupHtml));
  if (r.more) html.push(showAllHtml(r.more, "voie(s)"));
  const found = Boolean(before || r.communes.length || r.approx.length || r.groups.length || r.suggestions.length);
  if (!found) {
    // In Île-de-France mode an address elsewhere finds nothing: say where to
    // look instead of only blaming the spelling.
    const other = zone === "idf" ? " Adresse hors Île-de-France ? Choisissez la zone « Toute la France » (expérimental)." : "";
    html.push(`<p class="info">Aucun résultat. ${esc(hint)}${other}</p>`);
    html.push(cpoaHtml(idx.data, "Adresse introuvable."));
  }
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

/**
 * Minimal accessible autocomplete (combobox pattern) for an input and its
 * <ul role="listbox">: arrows move, Enter picks (the first item when none is
 * highlighted, the fastest path when the right answer is on top), Escape or
 * leaving the field closes. Typo-corrected items (fuzzy) come after a
 * "Vouliez-vous dire" heading.
 * @param {HTMLInputElement} inp
 * @param {HTMLUListElement} list
 * @param {(text: string) => Array<{label: string, detail: string, fuzzy: boolean}>} complete
 * @param {(item: object) => void} onPick called after the input got item.label
 */
function autocomplete(inp, list, complete, onPick) {
  let items = [];
  let active = -1;
  const options = () => list.querySelectorAll("[data-k]");
  const close = () => {
    list.hidden = true;
    inp.setAttribute("aria-expanded", "false");
    inp.removeAttribute("aria-activedescendant");
    active = -1;
  };
  const open = () => {
    items = inp.disabled ? [] : complete(inp.value);
    active = -1;
    if (!items.length) return close();
    const firstFuzzy = items.findIndex((x) => x.fuzzy);
    list.innerHTML = items
      .map(
        (x, k) =>
          (k === firstFuzzy ? `<li class="dym" role="presentation">Vouliez-vous dire :</li>` : "") +
          `<li role="option" id="${list.id}-${k}" data-k="${k}">${esc(x.label)}${x.detail ? ` <span class="ad">${esc(x.detail)}</span>` : ""}</li>`,
      )
      .join("");
    list.hidden = false;
    inp.setAttribute("aria-expanded", "true");
  };
  const highlight = (k) => {
    active = k;
    options().forEach((li, j) => li.setAttribute("aria-selected", String(j === k)));
    inp.setAttribute("aria-activedescendant", `${list.id}-${k}`);
    options()[k].scrollIntoView({ block: "nearest" });
  };
  // Completions while typing are debounced like the main search; focus and
  // arrows open the list at once.
  const typedOpen = adaptiveDebounce(open);
  const choose = (k) => {
    typedOpen.cancel();
    const x = items[k];
    inp.value = x.label;
    close();
    onPick(x);
  };
  inp.addEventListener("input", typedOpen);
  inp.addEventListener("focus", open);
  inp.addEventListener("blur", () => {
    typedOpen.cancel();
    close();
  });
  inp.addEventListener("keydown", (e) => {
    // Arrows and Enter act on the list of what is typed now.
    if (["ArrowDown", "ArrowUp", "Enter"].includes(e.key)) typedOpen.flush();
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      if (list.hidden) open();
      if (!items.length) return;
      e.preventDefault();
      highlight((active + (e.key === "ArrowDown" ? 1 : -1) + items.length) % items.length);
    } else if (e.key === "Enter" && !list.hidden) {
      e.preventDefault();
      choose(Math.max(active, 0));
    } else if (e.key === "Escape") close();
  });
  // pointerdown (not click) with preventDefault keeps the focus in the
  // input: otherwise its blur would close the list before the tap lands.
  list.addEventListener("pointerdown", (e) => {
    const li = e.target.closest("[data-k]");
    if (!li) return;
    e.preventDefault();
    choose(+li.dataset.k);
  });
}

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

/** Add or remove a structure from the print selection, everywhere it is shown. */
function toggleSelected(key, on = !selected.has(key)) {
  if (on) selected.add(key);
  else selected.delete(key);
  storageSet("sessionStorage", SEL_KEY, JSON.stringify([...selected]));
  for (const li of document.querySelectorAll(`li[data-key="${CSS.escape(key)}"]`)) {
    li.classList.toggle("sel", on);
    li.querySelector("[data-pick]").checked = on;
  }
  renderSelBar();
}

/** Bottom bar with the size of the selection, shown when it is not empty. */
function renderSelBar() {
  const bar = $("#selbar");
  bar.hidden = selected.size === 0;
  // The bar is fixed over the page: keep room for it (style.css #selbar).
  document.body.classList.toggle("with-selbar", !bar.hidden);
  $("#selcount").textContent = `${selected.size} structure${selected.size > 1 ? "s" : ""} sélectionnée${selected.size > 1 ? "s" : ""}`;
}

/** Open the print page (print.js) with these structures, in a new tab so the
 * search stays as it was. */
function openPrint(keys) {
  window.open("print.html#s=" + encodeURIComponent(keys.join(",")), "_blank", "noopener");
}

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
    if (adv.on) renderAdv();
    else render();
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
  ages = e.target.value;
  storageSet("localStorage", AGES_KEY, ages);
  if (!idx) return;
  if (adv.on) renderAdv();
  else render();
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
    showError("Copie impossible dans le presse-papiers (navigateur trop ancien ou page non sécurisée).");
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
  idx = buildIndex(zoneData(fullData, zone));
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
  if (adv.on) renderAdv();
  else render();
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
