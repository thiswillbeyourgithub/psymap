/*
 * Structure search: "cmp javel", "centre medico psychologique javel",
 * "hopital de jour", "75G16". Independent of the address search of
 * search.js: the app shows both, structures first. search.js buildIndex
 * uses the word helpers below to index the structures. Pure functions, no
 * DOM, tested with node (tests/test_search.mjs).
 */

import { STOPWORDS, STREET_TYPES, norm } from "./streets.js";

// Acronyms of the guides and their meanings, normalized with `norm`. Used
// in both directions: "CMP Javel" is also found by "centre medico
// psychologique", and "Centre médico-psychologique Artemisia" by "cmp".
// Only the well-established meanings are listed; an acronym whose meaning
// is printed next to it in the guide ("Unité mobile ... (UMAAC)") needs no
// entry.
export const ACRONYMS = {
  cmp: "centre medico psychologique",
  cmpp: "centre medico psycho pedagogique",
  cattp: "centre d accueil therapeutique a temps partiel",
  hj: "hopital de jour",
  hdj: "hopital de jour",
  had: "hospitalisation a domicile",
  vad: "visites a domicile",
  sad: "soins a domicile",
  sau: "service d accueil des urgences",
  uia: "unite intersectorielle d accueil",
  uhtp: "unite d hospitalisation temps plein",
  empp: "equipe mobile psychiatrie precarite",
  empsa: "equipe mobile psychiatrie du sujet age",
  emppa: "equipe mobile psychiatrie de la personne agee",
  cpoa: "centre psychiatrique d orientation et d accueil",
  camsp: "centre d action medico sociale precoce",
  csapa: "centre de soins d accompagnement et de prevention en addictologie",
  aft: "accueil familial therapeutique",
  uapb: "unite d accompagnement parents bebes",
  mda: "maison des adolescents",
  ime: "institut medico educatif",
  sessad: "service d education speciale et de soins a domicile",
  gem: "groupe d entraide mutuelle",
  ghu: "groupe hospitalier universitaire",
  eps: "etablissement public de sante",
  chs: "centre hospitalier specialise",
};

/**
 * Searchable words of a structure: its name and site, plus the acronyms of
 * the meanings it spells out and the meanings of the acronyms it uses.
 * @param {string} text name and site of the structure
 * @returns {Set<string>} e.g. "CMP Javel" -> {cmp, javel, centre, medico,
 *   psychologique}
 */
export function structureWords(text) {
  const n = norm(text);
  const words = new Set(n.split(" ").filter(Boolean));
  for (const [acro, meaning] of Object.entries(ACRONYMS)) {
    if (words.has(acro)) meaning.split(" ").forEach((w) => words.add(w));
    if (` ${n} `.includes(` ${meaning} `)) words.add(acro);
  }
  return words;
}

/**
 * Searchable words of an address, street types in their canonical form, so
 * "cmp bd ney" finds "124, boulevard Ney, 75018 Paris".
 * @param {string} addr address of a structure
 * @returns {Set<string>} e.g. "124, bd Ney, 75018 Paris" -> {124, boulevard, ney, 75018, paris}
 */
export function addressWords(addr) {
  return new Set(norm(addr || "").split(" ").filter((w) => w && !STOPWORDS.has(w)).map((w) => STREET_TYPES[w] || w));
}

/**
 * Identity of a structure across holders: the same CMP printed in the
 * blocks of sectors 75G20 and 75G21, in a sector block and in the
 * intersector list, or the CPOA of Sainte-Anne printed in every guide. Used
 * to merge search results and to avoid listing a unit twice on a sector
 * card.
 *
 * The copies are rarely written the same way ("CPOA" / "Hôpital
 * Sainte-Anne : 1, rue Cabanis - 75014 Paris" and "CPOA Hôpital
 * Sainte-Anne" / "1, rue Cabanis, 75014 Paris"), so the build finds them
 * (parser/identity.py) and gives them the same group number, `group` of
 * common.js structure. A structure without a group was found printed once
 * with phones; the exact name, address and phones then still merge the
 * copies of a structure that has no phone.
 * @param {{name: string, addr: string, phones: string[], group: number|null}} x from common.js structure
 * @returns {string} e.g. "k146" (group), or "3-5, rue Eugène Millon, 75015 Paris|01 45 65 61 11|CMP Javel"
 */
export function structureId(x) {
  return x.group !== null ? `k${x.group}` : [x.addr, ...x.phones, x.name].join("|");
}

/**
 * Whether a structure is a CMP (adult) or CMPP (child), by acronym or in full
 * ("Centre médico-psychologique Artemisia"). Shared by the search ranking
 * (CMP first) and the sector cards of results.js (CMP shown, the rest folded),
 * so both agree on what a CMP is.
 * @param {string} name structure name
 * @returns {boolean}
 * @example isCmp("Centre médico-psychologique Artemisia") // true
 * @example isCmp("CMPP Pichon-Rivière") // true
 * @example isCmp("Hôpital de jour") // false
 */
export function isCmp(name) {
  const words = structureWords(name);
  return words.has("cmp") || words.has("cmpp");
}

/**
 * Whether a structure is an inpatient unit: full-time or weekly
 * hospitalization, not day hospital or home hospitalization (HAD).
 * @example isHospitalUnit("Unité d’hospitalisation Rosa Parks") // true
 * @example isHospitalUnit("UHTP La Nacelle") // true
 * @example isHospitalUnit("HAD - Hospitalisation à Domicile") // false
 */
export function isHospitalUnit(name) {
  const words = structureWords(name);
  return words.has("hospitalisation") && !words.has("had") && !` ${norm(name)} `.includes(" hospitalisation de jour ");
}

/**
 * Codes a sector code stands for, lower case: "75G01-02" -> ["75g01-02",
 * "75g01", "75g02"], so typing "75G02" finds the joint sector. Other suffixes
 * ("95G05-A", "75I09-Sud") are part of the code.
 */
function sectorCodes(code) {
  const c = code.toLowerCase();
  const m = c.match(/^(\d[\dab][gi])(\d\d)-(\d\d)$/);
  return m ? [c, m[1] + m[2], m[1] + m[3]] : [c];
}

// A typed sector code: "75G16", "75 g 16", "75g1" (prefix), "95g05-a",
// "2ag01" (Corsica: departments 2A and 2B, zone "fr"), or without department
// "g18" (every department's 18th adult sector).
const SECTOR_QUERY_RE = /^(\d[\dab])?\s*([gi])\s*(\d{0,2}(?:-[a-z0-9]+)?)$/i;

/**
 * Sectors whose code matches a typed code, in data order (by department).
 *
 * With a department the typed code is a prefix: "75g1" -> 75G10 to 75G19.
 * Without one it needs both digits and matches the number exactly, in every
 * department: "g18" -> 75G17-18, 78G18, 91G18, 92G18... but not 91G01 for
 * "g1", which would list a hundred sectors while "g18" is being typed. A
 * suffixed code counts as its number: "g05" also gives 95G05-A.
 * @param {object} data from parseDataJsonl
 * @param {string[]} m match of SECTOR_QUERY_RE
 * @returns {string[] | null} codes, null when the input is not a sector code
 *   ("g", "g1": left to the structure search)
 */
function sectorQuery(data, m) {
  const [, dept, letter, rest] = m;
  const q = (letter + rest).toLowerCase();
  // dept is lowered too: sectorCodes gives lower case codes, and "2AG01"
  // (Corsica) must find "2ag01".
  if (dept) return Object.keys(data.sectors).filter((code) => sectorCodes(code).some((c) => c.startsWith(dept.toLowerCase() + q)));
  if (!/^\d\d/.test(rest)) return null;
  const hit = (c) => c.slice(2) === q || c.slice(2).startsWith(q + "-");
  return Object.keys(data.sectors).filter((code) => sectorCodes(code).some(hit));
}

/**
 * Sectors whose code is typed, and structures whose name, site or acronyms
 * hold every typed word, words of the address counting too once one word is
 * in the name: "cmp ney 75018" or "cmp boulevard ney" find the CMP
 * Policlinique Ney (124, boulevard Ney, 75018 Paris), "12 rue lecourbe"
 * alone finds no structure (it is an address search).
 *
 * A structure printed in several sector blocks (a site shared by sectors
 * 75G20 and 75G21) is one result listing all its sectors. Units (intersector,
 * non-sectorized and emergency structures, see common.js holder) are hits
 * with a code "U<j>". Results are
 * ordered by number of exactly typed words, then CMP first, then shorter
 * names first.
 * @param {object} idx from buildIndex
 * @param {string} raw user input
 * @param {number} limit maximum number of structure results
 * @returns {{sectors: string[], structures: Array<{name: string,
 *   hits: Array<{code: string, i: number}>}>, more: number}}
 * @example searchStructures(idx, "cmp javel")
 *   // {sectors: [], structures: [{name: "CMP Javel", hits: [{code: "75G16", i: 0}]}], more: 0}
 */
export function searchStructures(idx, raw, limit = 8) {
  const m = raw.trim().match(SECTOR_QUERY_RE);
  const sectors = m && sectorQuery(idx.data, m);
  if (sectors) return { sectors, structures: [], more: 0 };
  const toks = norm(raw).split(" ").filter((t) => t && !STOPWORDS.has(t));
  if (!toks.length) return { sectors: [], structures: [], more: 0 };
  const found = new Map();
  for (const st of idx.structures) {
    let exact = 0;
    let named = false;
    const ok = toks.every((t) => {
      if (st.words.has(t)) return (named = true) && ++exact;
      // A word of the heading of a unit list counts half: for "urgences
      // psychiatriques pontoise", "URGENCES PSYCHIATRIQUES - HÔPITAL NOVO"
      // ranks before "Hôpital NOVO - Site de Pontoise" listed under
      // "Structures répondant aux urgences psychiatriques".
      if (st.sub?.has(t)) return (named = true) && (exact += 0.5);
      // Prefixes from 2 letters ("hop" for hopital), not single letters.
      const pre = (w) => w.startsWith(t);
      if (t.length > 1 && ([...st.words].some(pre) || (st.sub !== null && [...st.sub].some(pre)))) return (named = true);
      // A word of the address counts a quarter, so a word of the name
      // still ranks first; prefixes from 3 letters ("cmp lecou").
      if (st.addr.has(STREET_TYPES[t] || t)) return (exact += 0.25);
      return t.length > 2 && [...st.addr].some(pre);
    });
    if (!ok || !named) continue;
    const prev = found.get(st.key);
    if (prev) prev.hits.push({ code: st.code, i: st.i });
    else found.set(st.key, { name: st.name, cmp: st.cmp, exact, hits: [{ code: st.code, i: st.i }] });
  }
  const list = [...found.values()].sort(
    // Shorter names first among equals: the typed words are then a larger
    // part of the name ("HJ Les Arbres" before a long paragraph that only
    // mentions an "HJ").
    (a, b) => b.exact - a.exact || Number(b.cmp) - Number(a.cmp) || a.name.length - b.name.length || a.hits[0].code.localeCompare(b.hits[0].code),
  );
  return {
    sectors: [],
    structures: list.slice(0, limit).map(({ name, hits }) => ({ name, hits })),
    more: Math.max(0, list.length - limit),
  };
}
