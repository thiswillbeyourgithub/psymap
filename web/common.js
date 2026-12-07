/*
 * HTML helpers shared by the search page (app.js) and the print page
 * (print.js), so both render phones, guide links and the CPOA the same way.
 *
 * They take the parsed data as an argument instead of reading a module
 * global: each page loads it itself with loadData().
 */

/**
 * Parse web/data.jsonl, the generated data file (JSON Lines, one record per
 * line with a type `t`, written by parser/datafile.py write_data). Mirror of
 * read_data in parser/datafile.py: both must stay in sync.
 * @param {string} text file content
 * @returns {{generated: string, guides: object, cpoa: object,
 *   sectors: Object<string, object>, communes: object[], streets: Array[]}}
 * @example parseDataJsonl('{"t":"meta","generated":"2026-12-02","guides":{},"cpoa":{}}\n' +
 *   '{"t":"sector","code":"75G01","d":"75"}')
 *   // {sectors: {"75G01": {d: "75"}}, communes: [], streets: [],
 *   //  generated: "2026-12-02", guides: {}, cpoa: {}}
 */
export function parseDataJsonl(text) {
  const data = { sectors: {}, communes: [], streets: [] };
  for (const line of text.split("\n")) {
    if (!line) continue;
    const { t, ...rec } = JSON.parse(line);
    if (t === "meta") Object.assign(data, rec);
    else if (t === "sector") {
      const { code, ...sector } = rec;
      data.sectors[code] = sector;
    } else if (t === "commune") data.communes.push(rec);
    else if (t === "street") data.streets.push(rec.r);
    else throw new Error(`unknown record type ${t} in data.jsonl`);
  }
  return data;
}

/**
 * Load and parse data.jsonl, next to the page. The file is generated (not
 * committed): a 404 means the build did not run, hence the explicit error.
 * @returns {Promise<object>} the parsed data (see parseDataJsonl)
 */
export async function loadData() {
  const r = await fetch("data.jsonl");
  if (!r.ok) throw new Error(`data.jsonl: HTTP ${r.status}`);
  return parseDataJsonl(await r.text());
}

/**
 * Add the umami analytics tag described by site-config.js, if any.
 *
 * site-config.js (generated from the PSYMAP_UMAMI_* environment variables by
 * parser/build_data.py, see its docstring) sets for example
 *   window.PSYMAP_CONFIG = {umami: {url: "https://u.example.org/script.js",
 *                                   websiteId: "02fbf761-...", dnt: "false"}}
 * and this adds to <head>
 *   <script src="https://u.example.org/script.js" data-website-id="02fbf761-..."
 *           data-do-not-track="false" data-exclude-hash="true"></script>
 * data-exclude-hash is essential: the searched address is in the URL hash
 * (#q=40 rue ...), and the print page hash holds the chosen sectors, which
 * umami would otherwise record with every page view.
 * A script added this way runs asynchronously, like a "defer" one.
 *
 * @param {object} [cfg] the config, window.PSYMAP_CONFIG by default
 * @param {Document} [doc] the document, a stand-in in the node tests
 * @returns {HTMLScriptElement|null} the added tag, null when analytics is off
 */
export function injectAnalytics(cfg = globalThis.PSYMAP_CONFIG, doc = globalThis.document) {
  const u = cfg?.umami;
  if (!u?.url || !u?.websiteId) return null;
  const s = doc.createElement("script");
  s.setAttribute("src", u.url);
  s.setAttribute("data-website-id", u.websiteId);
  s.setAttribute("data-do-not-track", u.dnt === "false" ? "false" : "true");
  s.setAttribute("data-exclude-hash", "true");
  doc.head.appendChild(s);
  return s;
}

/**
 * Message shown when loadData() fails.
 */
export const LOAD_ERROR =
  "Impossible de charger data.jsonl. Les données sont générées à partir des guides Psycom : lancez " +
  "<code>python parser/build_data.py serve</code> (voir le README) et ouvrez la page via ce serveur, pas en file://.";

/** Escape text for innerHTML. */
export const esc = (s) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

/** tel: link for a French phone number ("01 45 65 81 09" -> tel:0145658109). */
export const tel = (p) => `<a class="tel" href="tel:${p.replace(/\D/g, "")}">${esc(p)}</a>`;

/**
 * Link to a physical page of a guide. #page=N works in desktop viewers and
 * Firefox; some mobile viewers ignore it, hence the page in the text.
 * @param {object} data parsed data
 * @param {string} dept guide department ("75")
 * @param {number} page 1-based physical PDF page
 * @param {string} what what the page is ("Fiche secteur")
 */
export function pdfLink(data, dept, page, what) {
  const g = data.guides[dept];
  return `<a class="src" href="${esc(g.url)}#page=${page}" target="_blank" rel="noopener">${esc(what)} : guide ${esc(g.title)} ${esc(g.edition)}, page ${page} du PDF</a>`;
}

/**
 * The "call the CPOA" box, shown whenever an address or a sector cannot be
 * found: the CPOA is the regional psychiatric emergency service and takes
 * anyone from 16 years old, whatever their address (data.cpoa, from the
 * guides, see parser/build_data.py).
 * @param {object} data parsed data
 * @param {string} reason first sentence, e.g. "Adresse introuvable."
 */
export function cpoaHtml(data, reason) {
  const c = data.cpoa;
  return `<div class="cpoa">
    <p><b>${esc(reason)}</b> En cas de doute ou d'urgence, appelez le <b>CPOA</b> : ${esc(c.note)}</p>
    <p>${c.phones.map(tel).join(" ")}</p>
    <p class="small">${esc(c.name)}, ${esc(c.addr)}.</p>
    ${pdfLink(data, c.d, c.page, "Source")}
  </div>`;
}

/**
 * A structure of a sector, with the address of its site when the guide
 * prints it only once above several structures. The 15e arrondissement block
 * reads "CMP Centre Eugène Millon / 3-5, rue Eugène Millon" (no phone), then
 * "CMP Vaugirard : 01 45 65 61 19", "CMP Javel : 01 45 65 61 11" (no
 * address): printed alone, CMP Javel would lose its address. So a structure
 * without address takes the one of the closest structure above it that has
 * an address and no phone (the site header).
 * @param {object} sector data.sectors[code]
 * @param {number} i index in sector.st
 * @returns {{name: string, site: string|null, addr: string, phones: string[]}}
 * @example structure(data.sectors["75G16"], 1)
 *   // {name: "CMP Javel", site: "CMP Centre Eugène Millon",
 *   //  addr: "3-5, rue Eugène Millon, 75015 Paris", phones: ["01 45 65 61 11"]}
 */
export function structure(sector, i) {
  const [name, addr, phones] = sector.st[i];
  let site = null;
  let siteAddr = addr;
  if (!addr) {
    let j = i - 1;
    while (j >= 0 && !sector.st[j][1]) j--;
    if (j >= 0 && !sector.st[j][2].length) {
      site = sector.st[j][0];
      siteAddr = sector.st[j][1];
    }
  }
  return { name, site, addr: siteAddr, phones };
}

/**
 * Selection keys of structures for the print page: "<sector code>:<index in
 * sector.st>", e.g. "75G16:1". Sector codes never contain ":" ("75G01-02",
 * "75I09-Sud", "95G05-A").
 */
export const structureKey = (code, i) => `${code}:${i}`;

/**
 * Parse selection keys back, dropping unknown ones (a link made with an
 * older data file).
 * @param {object} data parsed data
 * @param {string[]} keys e.g. ["75G16:1", "75I07:0"]
 * @returns {Array<{key: string, code: string, i: number}>}
 */
export function parseKeys(data, keys) {
  const out = [];
  for (const key of keys) {
    const k = key.lastIndexOf(":");
    const code = key.slice(0, k);
    const i = parseInt(key.slice(k + 1), 10);
    if (data.sectors[code] && data.sectors[code].st[i]) out.push({ key, code, i });
  }
  return out;
}
