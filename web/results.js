/*
 * HTML of the search results of the search page (app.js): commune, street
 * and approximate street cards, sector cards with their structures and
 * units, and the structures found by name. Pure string builders; app.js
 * puts them on screen and handles the clicks.
 *
 * They read three pieces of state owned here: `idx`, the search.js index of
 * the current zone (set by app.js through setIndex), `ages`, the age
 * selector (setAges), and `kinds`, the structure-type filter (setKinds).
 * All are live bindings: app.js imports them and sees every change.
 */

import { communeSectorSummary } from "./search.js";
import { streetLabel } from "./streets.js";
import { structureId } from "./structure-search.js";
import {
  esc, tel, sourceLink, placeIssues, issuesHtml, tierHtml, cpoaHtml, src, structure,
  extrasHtml, structureKey, holder, sectorKind, unitCode, unitKinds, unitLabel, UNIT_LABELS,
  sectorWebHtml, kindsSummary,
} from "./common.js";
import { storageGet, storageSet } from "./page.js";
import { selected } from "./selection.js";
import { loadKindFilter, saveKindFilter, applyKindFilter, kindShown, kindFilterSummary, queryKindFilter } from "./kind-filter.js";

/** Index of the current zone (search.js buildIndex), null until loaded. */
export let idx = null;
/** Set `idx` (app.js, at load and on each zone change). */
export function setIndex(i) {
  idx = i;
}

/* Which sectors to show: "a" adult only, "c" child only, "both". Kept across
 * visits in localStorage (unlike the print selection of selection.js, it is
 * a lasting preference: a child psychiatrist always wants the child
 * sectors). Applied when rendering (sectorsHtml, structuresHtml), so app.js
 * re-renders after setAges. */
const AGES_KEY = "psymap.ages";
const AGES = ["both", "a", "c"];
const savedAges = storageGet("localStorage", AGES_KEY);
export let ages = AGES.includes(savedAges) ? savedAges : "both";
/** Set and save `ages` (app.js, on a change of the age selector). */
export function setAges(v) {
  ages = v;
  storageSet("localStorage", AGES_KEY, ages);
}

/* Structure-type filter (kind-filter.js) of the "Réglages avancés" panel,
 * kept across visits like the ages. Applied when rendering (sectorHtml,
 * unitsHtml, structuresHtml), so app.js re-renders after setKinds. */
export let kinds = loadKindFilter();
/* Kind words of the query on screen ("cmp g14", from searchStructures),
 * which override `kinds` for that query, and the filter in effect
 * (kind-filter.js queryKindFilter). Set by app.js through setQuery before
 * each render. */
let query = { kinds: [], bySector: false };
let shownKinds = kinds;
/** Set and save `kinds` (app.js, on a change in the panel). */
export function setKinds(f) {
  kinds = f;
  saveKindFilter(f);
  setQuery(query);
}
/**
 * Set the query whose results are rendered next.
 * @param {{kinds: string[], bySector: boolean}|null} r from searchStructures,
 *   null for the advanced search (no kind words)
 */
export function setQuery(r) {
  query = r ? { kinds: r.kinds, bySector: r.bySector } : { kinds: [], bySector: false };
  shownKinds = idx ? queryKindFilter(kinds, query.kinds, query.bySector, idx.data.stkinds) : kinds;
}

/**
 * Line above the results saying which types they leave out: those of the
 * saved filter, with a button showing everything again ([data-kinds-reset],
 * app.js), e.g. "Filtre de types (Réglages avancés), masqués : Addictologie,
 * non catégorisées.", or those the query asks for ("cmp g14": "Recherche
 * limitée aux types : CMP.").
 * @returns {string} HTML, "" when nothing is left out
 */
export function kindFilterHtml() {
  const saved = kindFilterSummary(kinds, idx.data.stkinds);
  const named = query.kinds.map((k) => idx.data.stkinds[k]).join(", ");
  const ignored = "le filtre des Réglages avancés est ignoré pour cette recherche";
  if (named && query.bySector) return `<p class="info">Recherche limitée aux types : ${esc(named)}${saved ? ` ; ${ignored}` : ""}.</p>`;
  if (named && saved) return `<p class="info">La recherche nomme un type de structure (${esc(named)}) : ${ignored}.</p>`;
  return saved ? `<p class="info">Filtre de types (Réglages avancés), masqués : ${esc(saved)}. <button type="button" class="link" data-kinds-reset>Tout afficher</button></p>` : "";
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
export function structuresHtml(r) {
  // The sector letter tells adult (G, "général") from child (I, "infanto-juvénile").
  // Typed sector codes are shown whatever the age selector says: the user
  // asked for that sector.
  const cards = r.sectors.map((code) => sectorHtml(code, sectorKind(code), true));
  // Structures keep only the sectors of the selected ages; one shared by
  // adult and child sectors stays if either is selected. The type filter
  // drops the structures of a hidden kind.
  const keep = (h) => showHit(h.code) && kindShown(shownKinds, structure(holder(idx.data, h.code), h.i).kind);
  const shown = r.structures.map((x) => ({ ...x, hits: x.hits.filter(keep) })).filter((x) => x.hits.length);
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
  // units, the others behind a toggle; the kinds hidden by the type filter
  // left out and counted in a note.
  const { shown: all, hidden } = applyKindFilter(shownKinds, s.st.map((_, i) => ({ i, ...structure(s, i) })));
  const cmp = all.filter((x) => x.kind === "cmp");
  const first = cmp.length ? cmp : all.slice(0, 1);
  const main = [...first, ...all.filter((x) => !first.includes(x) && x.kind === "hosp")];
  const rest = all.filter((x) => !main.includes(x));
  // What is folded, e.g. "3 autre(s) structure(s) : CATTP ou CATTG (2), Hôpital de jour".
  const restKinds = kindsSummary(idx.data, rest);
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
  const units = unitsHtml(code, kind, s);
  const masked = hidden + units.hidden;
  if (masked) notes.push(`${masked} structure(s) masquée(s) par le filtre de types.`);
  return `<div class="sector">
    <div class="sh"><span class="kind">${title}</span> <b>${esc(code)}</b>${alone ? SOURCES_BTN : ""}</div>
    ${s.att ? `<div class="att">${esc(s.att)}</div>` : ""}
    ${sectorWebHtml(s.w)}
    <ul class="st">${main.map(st).join("")}</ul>
    ${rest.length ? `<details><summary>${rest.length} autre(s) structure(s)${restKinds ? ` : ${esc(restKinds)}` : ""}</summary><ul class="st">${rest.map(st).join("")}</ul></details>` : ""}
    ${units.html}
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
 * (same structure, see structure-search.js structureId). The units of a
 * kind hidden by the type filter are left out and counted.
 * @param {string} code sector code
 * @param {"a"|"c"} kind age of the card
 * @param {object} s data.sectors[code]
 * @returns {{html: string, hidden: number}} html "" when no unit is shown
 */
function unitsHtml(code, kind, s) {
  const own = new Set(s.st.map((_, i) => structureId(structure(s, i))));
  const rels = [...(idx.bySector.get(code) || []), ...(idx.byDept.get(s.d) || []).map((j) => ({ j, rel: "d" }))];
  const groups = new Map(GROUPS.map((g) => [g.id, []]));
  const seen = new Set();
  let hidden = 0;
  for (const { j, rel } of rels) {
    const u = idx.data.units[j];
    const x = structure(u, 0);
    const id = structureId(x);
    if (own.has(id) || seen.has(id) || !unitKinds(u).includes(kind)) continue;
    seen.add(id);
    if (!kindShown(shownKinds, x.kind)) {
      hidden++;
      continue;
    }
    const gid = rel === "s" ? `s-${u.cat}` : rel;
    groups.get(gid).push(structureLi(unitCode(j), { i: 0, ...x }, `<span class="note ulabel">${esc(unitLabel(u))}</span>${srcLink(src(u), u.page, `Autres structures (${UNIT_LABELS[u.cat].toLowerCase()})`)}`));
  }
  const html = GROUPS.filter((g) => groups.get(g.id).length)
    .map((g) => `<details class="units"><summary>${groups.get(g.id).length} ${g.title}</summary><ul class="st">${groups.get(g.id).join("")}</ul></details>`)
    .join("");
  return { html, hidden };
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
    ${r.note ? `<p class="note">${esc(r.note)}</p>` : ""}
    ${r.g ? srcLink(r.g, 0, "Secteur adulte de la voie (carte du GHU Paris)") : ""}
    ${srcLink(src(c), r.page, r.g ? "Secteur enfant de la voie (index des rues)" : "Secteurs de la voie (index des rues)")}
  </div>`;
}

export function groupHtml(g) {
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
export function approxHtml(v) {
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

export function communeHtml(c) {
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

/**
 * Count of the results left out by a cap, with the button that shows them.
 * @param {number} more how many were left out
 * @param {string} what what they are, e.g. "voie(s)"
 * @returns {string} HTML
 */
export function showAllHtml(more, what) {
  return `<p class="small">… ${more} autre(s) ${what} non affichée(s). <button type="button" class="link" data-show-all>Afficher tout</button></p>`;
}
