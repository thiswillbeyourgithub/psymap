/*
 * HTML helpers shared by the search page (app.js) and the print page
 * (print.js), so both render phones, source links, footers and the CPOA the
 * same way, and the zone filter (zoneData) used by the search page.
 *
 * They take the parsed data as an argument instead of reading a module
 * global: each page loads it itself with loadData().
 *
 * The page start-up, Web Storage access and error banners are in page.js,
 * the release notes in changelog.js and the search box helpers in
 * searchbox.js.
 */

/**
 * Parse web/data.jsonl, the generated data file (JSON Lines, one record per
 * line with a type `t`, written by parser/datafile.py write_data). Mirror of
 * read_data in parser/datafile.py: both must stay in sync.
 * @param {string} text file content
 * @returns {{generated: string, guides: object, cpoa: object,
 *   sectors: Object<string, object>, communes: object[], streets: Array[],
 *   voies: Array[], units: object[], issues: object[]}}
 * @example parseDataJsonl('{"t":"meta","generated":"2026-12-02","guides":{},"cpoa":{}}\n' +
 *   '{"t":"sector","code":"75G01","d":"75"}')
 *   // {sectors: {"75G01": {d: "75"}}, communes: [], streets: [], voies: [], units: [], issues: [],
 *   //  generated: "2026-12-02", guides: {}, cpoa: {}}
 */
export function parseDataJsonl(text) {
  const data = { sectors: {}, communes: [], streets: [], voies: [], units: [], issues: [] };
  for (const line of text.split("\n")) {
    if (!line) continue;
    const { t, ...rec } = JSON.parse(line);
    if (t === "meta") Object.assign(data, rec);
    else if (t === "sector") {
      const { code, ...sector } = rec;
      data.sectors[code] = sector;
    } else if (t === "commune") data.communes.push(rec);
    else if (t === "street") data.streets.push(rec.r);
    // Streets missing from the street indexes, with their nearest index
    // rows (parser/ban.py, see search.js approxVoies).
    else if (t === "voie") data.voies.push(rec.r);
    // Units keep the file order: their index j is their code "U<j>".
    else if (t === "unit") data.units.push(rec);
    // Discrepancies found at build time (parser/issues.py), see placeIssues.
    else if (t === "issue") data.issues.push(rec);
    else throw new Error(`unknown record type ${t} in data.jsonl`);
  }
  return data;
}

/**
 * Load and parse a data file next to the page. The files are generated (not
 * committed): a 404 means the build did not run, hence the explicit error.
 * @param {string} file "data.jsonl" (Île-de-France and Hauts-de-France,
 *   loaded at startup) or "france.jsonl" (the other departments, from the
 *   ANAP map, loaded only for the zone "fr", see mergeData)
 * @returns {Promise<object>} the parsed data (see parseDataJsonl)
 */
export async function loadData(file = "data.jsonl") {
  const r = await fetch(file);
  if (!r.ok) throw new Error(`${file}: HTTP ${r.status}`);
  return parseDataJsonl(await r.text());
}

/**
 * Add france.jsonl to data.jsonl. Mirror of merge_data in
 * parser/datafile.py. The communes of `extra` are appended: the build writes
 * both files from one commune list, data.jsonl first, so the street indexes
 * stay valid and the Île-de-France communes stay a prefix (zoneData).
 * @param {object} base parsed data.jsonl (left untouched)
 * @param {object} extra parsed france.jsonl (left untouched)
 * @returns {object} a new data object, with the meta fields of `base`
 *   except "coverage", which joins both
 * @example mergeData({communes: [a], guides: {"75": g}, ...}, {communes: [b], guides: {anap: h}, ...})
 *   // {communes: [a, b], guides: {"75": g, anap: h}, ...}
 */
export function mergeData(base, extra) {
  return {
    ...base,
    guides: { ...base.guides, ...extra.guides },
    sectors: { ...base.sectors, ...extra.sectors },
    units: [...base.units, ...extra.units],
    communes: [...base.communes, ...extra.communes],
    streets: [...base.streets, ...extra.streets],
    // Voies point to street rows by index, still valid: the streets of
    // `extra` come after those of `base`.
    voies: [...base.voies, ...extra.voies],
    issues: [...base.issues, ...extra.issues],
    // Reliability tier of each department (parser/coverage.py): each file
    // has its own departments.
    coverage: { ...base.coverage, ...extra.coverage },
  };
}

/**
 * Public address of psymap, shown in the footer of the search page and on
 * the printed sheet (a patient or a colleague can find the tool again).
 */
export const SITE = "psymap.olicorne.org";

/** Escape text for innerHTML. */
export const esc = (s) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

/** tel: link for a French phone number ("01 45 65 81 09" -> tel:0145658109). */
export const tel = (p) => `<a class="tel" href="tel:${p.replace(/\D/g, "")}">${esc(p)}</a>`;

/**
 * Key in data.guides of the document a record comes from: its `g` when it
 * has one (records read from the Hauts-de-France documents, e.g.
 * "hdf-arrete"), else its department, whose Psycom guide is keyed by it.
 * @param {{d: string, g?: string}} rec a commune, sector or unit
 * @returns {string} e.g. {d: "75"} -> "75", {d: "60", g: "hdf-arrete"} -> "hdf-arrete"
 */
export const src = (rec) => rec.g ?? rec.d;

/**
 * Name of a source document in the text: its `name` when the build gives
 * one (Hauts-de-France documents, e.g. "arrêté ARS Hauts-de-France
 * n°2023-76 du 26/12/2023"), else "guide <title> <edition>" (Psycom guides,
 * e.g. "guide Paris 2021").
 * @param {{name?: string, title: string, edition: string}} g data.guides[key]
 * @returns {string}
 */
const sourceName = (g) => g.name ?? `guide ${g.title} ${g.edition}`;

/**
 * Link to the place of a source a record comes from, so every result can be
 * checked. Mirror of source_link in parser/llm_pages.py.
 *
 * For a PDF, its physical page: #page=N works in desktop viewers and
 * Firefox; some mobile viewers ignore it, hence the page in the text. A
 * source that is not a PDF (the ANAP map, parser/anap_parser.py) has a
 * `link` template whose "{}" takes the record's `page` (there an INSEE
 * code, the map then shows that commune with its sectors) and an `at`
 * template for the text.
 *
 * A web page (`page` 0, see PDF_SOURCES in parser/pdf_sources.py) is linked
 * as a whole, without page.
 *
 * A PDF with an `archive` (Wayback Machine copy of the very same file, see
 * GUIDES in parser/guides.py) gets a second link to the same page of
 * that copy, so the result can still be checked if the publisher removes
 * or replaces the PDF.
 * @param {object} data parsed data
 * @param {string} key key in data.guides, see `src` ("75", "hdf-arrete", "anap")
 * @param {number|string} page 1-based physical PDF page, 0 for a web page, or the value of the
 *   `link` template (e.g. "01001")
 * @param {string} what what the page is ("Fiche secteur")
 * @example sourceLink(data, "75", 12, "Fiche secteur")
 *   // <span class="src"><a ...>Fiche secteur : guide Paris 2021, page 12 du PDF</a>
 *   //   (<a ...web.archive.org/...#page=12>copie archivée</a>)</span>
 * @example sourceLink(data, "anap", "01001", "Index des communes")
 *   // <span class="src"><a href="https://public.tableau.com/...?Code%20INSEE=01001&...">Index des communes :
 *   //   carte ANAP ..., carte filtrée sur la commune 01001</a> (<a ...web.archive.org/...>copie archivée</a>)</span>
 */
export function sourceLink(data, key, page, what) {
  const g = data.guides[key];
  const a = (href, text) => `<a href="${esc(href)}" target="_blank" rel="noopener">${esc(text)}</a>`;
  // A link template filters a live tool (the ANAP map); its archived copy cannot be filtered, so it is linked whole.
  const [href, text, at] = g.link
    ? [g.link.replace("{}", encodeURIComponent(page)), `, ${g.at.replace("{}", page)}`, ""]
    : page
      ? [`${g.url}#page=${page}`, `, page ${page} du PDF`, `#page=${page}`]
      : [g.url, "", ""];
  const archived = g.archive ? ` (${a(`${g.archive}${at}`, "copie archivée")})` : "";
  return `<span class="src">${a(href, `${what} : ${sourceName(g)}${text}`)}${archived}</span>`;
}

/**
 * The issues (discrepancies found at build time, parser/issues.py) shown on
 * the card of a commune or of a sector. Mirror of place_issues in
 * parser/datafile.py: an issue naming communes goes to them, one naming only
 * sectors to these sectors, so a Toulouse quartier listed by two CMPs shows
 * once on the Toulouse card and not on each of its 8 sector cards.
 * @param {object} data parsed data
 * @param {{insee?: string, code?: string}} where the commune or the sector
 * @returns {object[]} matching issues, in file order
 * @example placeIssues(data, {insee: "31555"})
 *   // [{kind: "overlap", d: "31", insee: ["31555"], codes: ["31G04", "31G08"], text: "...", src: [...]}, ...]
 */
export function placeIssues(data, { insee, code }) {
  if (insee !== undefined) return data.issues.filter((i) => (i.insee ?? []).includes(insee));
  return data.issues.filter((i) => !i.insee && (i.codes ?? []).includes(code));
}

/**
 * One issue as HTML: its text, then the links to its sources (sourceLink),
 * so it can be checked. Shared by the cards (issuesHtml) and the status page.
 * @param {object} data parsed data
 * @param {object} issue an issue record (parser/issues.py)
 * @returns {string} HTML
 */
export function issueText(data, issue) {
  return `${esc(issue.text)}${issue.src.map(([key, page, what]) => sourceLink(data, key, page, what)).join("")}`;
}

/**
 * An admonition listing some issues, each with the links to its sources
 * (sourceLink), so the user sees the discrepancy and can check it.
 * @param {object} data parsed data
 * @param {object[]} issues from placeIssues
 * @returns {string} HTML, "" for no issue
 * @example issuesHtml(data, [{text: "Le quartier « Guilheméry » ...", src: [["chgm-cmp", 2, "Quartiers des CMP"]]}])
 *   // <div class="warn issues"><b>Sources en désaccord ...</b><ul><li>Le quartier ...<span class="src">...</span></li></ul></div>
 */
export function issuesHtml(data, issues) {
  if (!issues.length) return "";
  const items = issues.map((i) => `<li>${issueText(data, i)}</li>`);
  return `<div class="warn issues"><b>Sources en désaccord ou imprécises :</b><ul>${items.join("")}</ul></div>`;
}

/**
 * Badge of a reliability tier (parser/coverage.py), colored by its key.
 * @param {object} data parsed data, with the "tiers" legends of the meta record
 * @param {string} tier "ok", "fragile", "probable", "unchecked" or "absent"
 * @returns {string} HTML, e.g. '<span class="tier tier-ok" title="Source officielle récente ...">Vérifié</span>'
 */
export function tierBadge(data, tier) {
  const [label, about] = data.tiers?.[tier] ?? [tier, ""];
  return `<span class="tier tier-${esc(tier)}" title="${esc(about)}">${esc(label)}</span>`;
}

/**
 * Reliability line of a department, under a commune card: its tier, why
 * (except when all is well) and a link to its row of the status page.
 * @param {object} data parsed data
 * @param {string} d department code, e.g. "92"
 * @param {string} [status] URL of the status page, relative to the page
 * @returns {string} HTML, "" for a data file without "coverage" (old cache)
 * @example tierHtml(data, "92")
 *   // '<p class="small">Fiabilité des données (Hauts-de-Seine) : <span class="tier tier-fragile" ...>Fragile</span>
 *   //  guide Hauts-de-Seine 2018 : édition de plus de 10 ans ... <a href="status/#d-92">État des sources</a></p>'
 */
export function tierHtml(data, d, status = "status/") {
  const c = data.coverage?.[d];
  if (!c) return "";
  const why = c.tier === "ok" ? "" : ` ${esc(c.why)}`;
  return `<p class="small">Fiabilité des données (${esc(c.name)}) : ${tierBadge(data, c.tier)}${why} <a href="${status}#d-${esc(d)}">État des sources</a></p>`;
}

/**
 * The sources of some records, as one plain-text phrase for the footers of
 * the search page and of the printed sheet. The Psycom guides are grouped,
 * the other documents named one by one.
 * @param {object} data parsed data
 * @param {string[]} keys keys in data.guides (see `src`), repeats allowed
 * @returns {string} "" for no key, e.g. ["75", "92", "hdf-arrete"] ->
 *   "guides santé mentale du Psycom (Paris 2021, Hauts-de-Seine 2025) ; arrêté ARS Hauts-de-France n°2023-76 du 26/12/2023"
 */
export function sourcesText(data, keys) {
  const gs = [...new Set(keys)].map((k) => data.guides[k]);
  const psycom = gs.filter((g) => !g.name).map((g) => `${g.title} ${g.edition}`);
  const out = gs.filter((g) => g.name).map((g) => g.name);
  if (psycom.length) out.unshift(`guide${psycom.length > 1 ? "s" : ""} santé mentale du Psycom (${psycom.join(", ")})`);
  return out.join(" ; ");
}

/**
 * Department of a commune from its INSEE code: two characters ("2A004" is
 * in "2A", where the postcode starts with "20"), three overseas ("97411"
 * is in "974").
 * @param {string} insee commune code, e.g. the BAN "citycode"
 * @returns {string} department code
 * @example inseeDept("75056") // "75"
 * @example inseeDept("2B033") // "2B"
 * @example inseeDept("97411") // "974"
 */
export function inseeDept(insee) {
  return insee.slice(0, insee.startsWith("97") ? 3 : 2);
}

/*
 * Zones of the zone selector (index.html, app.js). "idf" is the historical
 * coverage, from the Psycom guides; "fr" adds the departments read from
 * other documents (Oise and Aisne, see parser/hdf_parser.py, then the rest
 * of metropolitan France from the ANAP map, france.jsonl, see app.js), still
 * experimental, so it is never the default.
 */
export const IDF_DEPTS = new Set(["75", "77", "78", "91", "92", "93", "94", "95"]);
export const ZONES = ["idf", "fr"];

/**
 * The data restricted to a zone, for buildIndex.
 *
 * "fr" keeps everything. "idf" keeps the Île-de-France communes, sectors and
 * sources. Streets refer to communes by their index in data.communes, and
 * the build writes the Île-de-France communes first (parser/official_communes.py
 * fetch_official_communes), so the kept communes are a prefix of the list
 * and every street index stays valid: with 1285 IDF communes then the
 * Hauts-de-France ones, communes[0..1284] are kept as is. Units ("U<j>", indices in
 * data.units) all come from the Psycom guides, so they are kept whole and
 * their codes stay the same in both zones. The Île-de-France issues
 * (placeIssues) are kept, and every source the kept records cite, which
 * may be a source of another region (the ANAP map, when it disagrees with
 * a guide).
 * @param {object} data parsed data (left untouched)
 * @param {"idf"|"fr"} zone
 * @returns {object} a shallow copy with `zone` set
 * @throws {Error} when the Île-de-France communes are not a prefix
 */
export function zoneData(data, zone) {
  if (zone !== "idf") return { ...data, zone };
  const communes = data.communes.filter((c) => IDF_DEPTS.has(c.d));
  if (communes.some((c, i) => data.communes[i] !== c)) throw new Error("data.jsonl: Île-de-France communes must come first");
  const keep = (obj, ok) => Object.fromEntries(Object.entries(obj).filter(([k, v]) => ok(k, v)));
  const issues = data.issues.filter((i) => IDF_DEPTS.has(i.d));
  const sectors = keep(data.sectors, (_, s) => IDF_DEPTS.has(s.d));
  // Every source a kept record cites besides its department guide: those of
  // the issues, of sectors and structures (Santé.fr fiches, hospital
  // pages, "psysudparis-92g09") and of the commune cross-checks (chk).
  const cited = new Set([
    ...issues.flatMap((i) => i.src.map(([key]) => key)),
    ...[...Object.values(sectors), ...data.units].flatMap((s) => [s.g, ...(s.st ?? []).map((x) => x.g)]),
    ...communes.flatMap((c) => [c.g, ...c.parts.map((p) => p.g), ...(c.chk ?? []).map(([, key]) => key)]),
    // The street rows whose adult sector comes from a map (the GHU Paris one).
    ...data.streets.map((s) => s[7]?.g),
  ]);
  return {
    ...data,
    zone,
    communes,
    sectors,
    // "ban" (Base Adresse Nationale) is the source of the approximate
    // streets (data.voies), all in Paris, Saint-Denis and Montreuil.
    guides: keep(data.guides, (k) => IDF_DEPTS.has(k) || cited.has(k) || k === "ban"),
    issues,
  };
}

/**
 * The "call the CPOA" box, shown whenever an address or a sector cannot be
 * found: the CPOA is the regional psychiatric emergency service and takes
 * anyone from 16 years old, whatever their address (data.cpoa, from the
 * guides, see parser/build_data.py).
 * @param {object} data parsed data
 * With `data.zone` "fr" (see zoneData), a line adds that outside
 * Île-de-France the emergency number is the 15.
 * @param {string} reason first sentence, e.g. "Adresse introuvable."
 */
export function cpoaHtml(data, reason) {
  const c = data.cpoa;
  return `<div class="cpoa">
    <p><b>${esc(reason)}</b> En cas de doute ou d'urgence, appelez le <b>CPOA</b> : ${esc(c.note)}</p>
    <p>${c.phones.map(tel).join(" ")}</p>
    <p class="small">${esc(c.name)}, ${esc(c.addr)}.</p>
    ${data.zone === "fr" ? `<p class="small">Le CPOA est un service parisien : hors Île-de-France, appelez le <b>15</b> (SAMU) en cas d'urgence.</p>` : ""}
    ${sourceLink(data, c.d, c.page, "Source")}
  </div>`;
}

/**
 * A structure of a sector or a unit (see `holder`), with readable keys and every optional field
 * present (data.jsonl omits the empty ones to stay small, see the
 * docstring of parser/build_data.py).
 *
 * `site` is the site the structure belongs to when the guide prints one
 * address above several structures: the 15e block reads "CMP Centre Eugène
 * Millon / 3-5, rue Eugène Millon", then "CMP Vaugirard", "CMP Javel" with
 * one phone each. The parser gives each of them the address and the name of
 * the site, so a structure printed alone keeps its address.
 * @param {object} sector data.sectors[code], or a unit data.units[j]
 * @param {number} i index in sector.st
 * `aliases` are other names of the structure, from the GHU Paris guide
 * (Paris only, see parser/ghu_parser.py): the 75G05-06 "CMP" of 7 rue de
 * Bucarest is "CMP Amsterdam" there. They are searchable and shown, never
 * in place of the Psycom name.
 * `group` is the number the build shares between the copies of a structure
 * printed several times (key "k", see parser/identity.py and structure-search.js
 * structureId), null for a structure printed once.
 * `web` is the website of the structure (data/websites.csv), "" if none.
 * `src` is the key in data.guides of a structure's own source when it is
 * not the sector's (key "g", sector_assembly.append_structures: the Santé.fr
 * fiche of a CMP after the older guide of its sector), "" otherwise.
 * @returns {{name: string, site: string|null, addr: string, phones: string[],
 *   fax: string[], emails: string[], note: string, aliases: string[],
 *   group: number|null, web: string, src: string}}
 * @example structure(data.sectors["75G16"], 0)
 *   // {name: "CMP (centre médico-psychologique) Javel",
 *   //  site: "CMP (centre médico-psychologique) Centre Eugène Millon",
 *   //  addr: "3-5, rue Eugène Millon, 75015 Paris", phones: ["01 45 65 61 11"],
 *   //  fax: [], emails: [], note: "", aliases: [], group: null, web: "", src: ""}
 */
export function structure(sector, i) {
  const x = sector.st[i];
  return {
    name: x.n,
    site: x.site || null,
    addr: x.a,
    phones: x.p,
    fax: x.f || [],
    emails: x.e || [],
    note: x.note || "",
    aliases: x.al || [],
    group: x.k ?? null,
    web: x.w || "",
    src: x.g || "",
    // "cmp", "hosp" (full-time unit), "hdj"... read from the name by
    // parser/structure_names.py tag_kinds, labels in data.stkinds
    kind: x.kd || "",
  };
}

/**
 * What a list of structures holds, by kind (labels of the meta record,
 * parser/structure_names.py STRUCTURE_KINDS), most frequent first, for the
 * summary of the structures folded on a sector card. Structures of no kind
 * are left out.
 * @param {object} data parsed data, with the "stkinds" labels
 * @param {Array<{kind: string}>} list structures, as given by structure()
 * @returns {string} e.g. "CATTP ou CATTG (2), Hôpital de jour", "" when none
 *   has a kind
 */
export function kindsSummary(data, list) {
  const counts = new Map();
  for (const { kind } of list) {
    const label = data.stkinds?.[kind];
    if (label) counts.set(label, (counts.get(label) ?? 0) + 1);
  }
  return [...counts]
    .sort((a, b) => b[1] - a[1])
    .map(([label, n]) => (n > 1 ? `${label} (${n})` : label))
    .join(", ");
}

/**
 * Link to a website (data/websites.csv, http(s) only, checked by the
 * build), opened in a new tab: the visitor keeps their search.
 * @param {string} url
 * @param {string} text link text
 * @returns {string} HTML
 * @example webLink("https://www.epsm-quimper.fr/", "Site web")
 *   // '<a href="https://www.epsm-quimper.fr/" target="_blank" rel="noopener">Site web</a>'
 */
export const webLink = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener">${esc(text)}</a>`;

/**
 * Website links of a sector (its "w": one URL, or one per établissement
 * désigné for a sector they share, data/websites.csv), each named after its
 * site when there are several.
 * @param {string|string[]|undefined} w
 * @returns {string} HTML, "" without URL
 * @example sectorWebHtml(["https://www.ch-limoux.fr/psy", "https://ch-narbonne.fr/"])
 *   // '<div class="web"><a ...>Site web du secteur (ch-limoux.fr)</a></div><div class="web"><a ...>Site web du secteur (ch-narbonne.fr)</a></div>'
 */
export function sectorWebHtml(w) {
  const urls = [].concat(w || []);
  const text = (u) => (urls.length > 1 ? `Site web du secteur (${new URL(u).hostname.replace(/^www\./, "")})` : "Site web du secteur");
  return urls.map((u) => `<div class="web">${webLink(u, text(u))}</div>`).join("");
}

/**
 * Other names, fax numbers, emails, note and website of a structure (see
 * `structure`), as HTML paragraphs shared by the search cards and the print
 * page. Fax numbers are plain text: a tel: link would make a phone call a
 * fax machine.
 * @param {ReturnType<typeof structure>} x
 * @returns {string} "" when the structure has none of them
 */
export function extrasHtml(x) {
  const out = [];
  if (x.aliases.length) out.push(`<span class="alias">Aussi appelé ${x.aliases.map((a) => `« ${esc(a)} »`).join(", ")} (guide GHU Paris)</span>`);
  if (x.fax.length) out.push(`<span class="fax">Fax : ${x.fax.map(esc).join(", ")}</span>`);
  if (x.emails.length) out.push(`<span class="mail">${x.emails.map((e) => `<a href="mailto:${esc(e)}">${esc(e)}</a>`).join(" ")}</span>`);
  if (x.note) out.push(`<span class="snote">${esc(x.note)}</span>`);
  if (x.web) out.push(`<span class="web">${webLink(x.web, "Site web")}</span>`);
  return out.join("");
}

/**
 * Selection keys of structures for the print page: "<holder code>:<index in
 * holder.st>", e.g. "75G16:1" or "U12:0" (see `holder`). Sector codes never
 * contain ":" ("75G01-02", "75I09-Sud", "95G05-A").
 */
export const structureKey = (code, i) => `${code}:${i}`;

/**
 * Labels of the unit categories (data.units[j].cat, see
 * parser/unit_parser.py): structures listed in the guides outside the sector
 * blocks.
 */
export const UNIT_LABELS = {
  inter: "Intersectoriel",
  nonsect: "Non sectorisé",
  urg: "Urgences",
};

/**
 * Code of a unit, used wherever a sector code is (selection keys, search
 * hits): "U" and its index in data.units. Sector codes start with the
 * department number, so they never start with "U".
 * @param {number} j index in data.units
 * @returns {string} e.g. "U12"
 */
export const unitCode = (j) => `U${j}`;

/**
 * The record holding the structures of a code: a sector (data.sectors) or
 * a unit (data.units, code "U<j>"). Both have `d`, `page` and `st`, so
 * `structure(holder(data, code), i)` works for either.
 * @param {object} data parsed data
 * @param {string} code "75G16" or "U12"
 * @returns {object|undefined} undefined for an unknown code
 */
export const holder = (data, code) => (code.startsWith("U") ? data.units[+code.slice(1)] : data.sectors[code]);

/**
 * Adult ("a") or child ("c") sector, from the letter of its code: G for
 * "général" (adults), I for "infanto-juvénile".
 * @param {string} code e.g. "75G16" -> "a", "75I07" -> "c"
 * @returns {"a"|"c"}
 */
export const sectorKind = (code) => (/^\d[\dab]I/i.test(code) ? "c" : "a");

/**
 * Ages a unit takes: its `age` when the guide prints it ("a" adults, "c"
 * children, "y" both), else the kinds of the sectors it serves, else both.
 * @param {object} unit data.units[j]
 * @returns {Array<"a"|"c">} e.g. {age: "y"} -> ["a", "c"],
 *   {s: ["95G01", "95G02"]} -> ["a"], {} -> ["a", "c"]
 */
export function unitKinds(unit) {
  if (unit.age === "a" || unit.age === "c") return [unit.age];
  if (unit.age === "y" || !unit.s?.length) return ["a", "c"];
  return [...new Set(unit.s.map(sectorKind))].sort();
}

/**
 * One line describing a unit: its category, the sectors it serves and the
 * heading of its list in the guide, so a unit never passes for a sector
 * structure.
 * @param {object} unit data.units[j]
 * @returns {string} plain text, e.g. "Intersectoriel, secteurs 95G01, 95G02"
 *   or "Urgences (Accueil des urgences psychiatriques pédiatriques)"
 */
export function unitLabel(unit) {
  const s = unit.s?.length ? `, secteur${unit.s.length > 1 ? "s" : ""} ${unit.s.join(", ")}` : "";
  return `${UNIT_LABELS[unit.cat]}${s}${unit.sub ? ` (${unit.sub})` : ""}`;
}

/**
 * Parse selection keys back, dropping unknown ones (a link made with an
 * older data file).
 * @param {object} data parsed data
 * @param {string[]} keys e.g. ["75G16:1", "75I07:0", "U12:0"]
 * @returns {Array<{key: string, code: string, i: number}>}
 */
export function parseKeys(data, keys) {
  const out = [];
  for (const key of keys) {
    const k = key.lastIndexOf(":");
    const code = key.slice(0, k);
    const i = parseInt(key.slice(k + 1), 10);
    if (holder(data, code)?.st[i]) out.push({ key, code, i });
  }
  return out;
}
