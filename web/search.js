/*
 * psymap search engine: from a free-text address to the matching index rows
 * of the sources (Psycom guides, Hauts-de-France arrêté). Pure functions, no
 * DOM, so it can be tested with node (tests/test_search.mjs) and used by
 * app.js.
 *
 * How a query is read, e.g. "12 bis rue de l'Abbé Groult 75015":
 *
 *   1. normalize            -> "12 bis rue de l abbe groult 75015"
 *   2. postcode             -> cp "75015"            (communes having it)
 *   3. Paris arrondissement -> "paris 15", "15e arrondissement"
 *   4. house number         -> 12 (only at the start, so "rue du 8 mai 1945"
 *                              keeps its numbers)
 *   5. commune name         -> the latest exact occurrence of a commune name
 *                              ("... montreuil"), unless it follows "de"/"rue"
 *                              ("rue de Montreuil" is a street)
 *   6. what remains is the street: type word ("rue") + core words
 *                              ("abbe", "groult"), matched against the index
 *                              labels ("Abbé Groult rue") word by word, in any
 *                              order, with prefix and 1-2 typo tolerance.
 *
 * Commune and arrondissement hints rank results but never hide Paris rows:
 * the Paris guide has a few wrong arrondissements (e.g. a "Lecourbe rue" row
 * printed in the 5e instead of the 15e), so a street found in another
 * arrondissement is still shown, flagged.
 *
 * A second, independent search (searchStructures, at the end of this file)
 * finds sectors by code ("75G16") and structures by name, site, acronym or
 * acronym meaning ("cmp javel", "centre medico psychologique javel").
 */

import { structure, unitCode } from "./common.js";

// Words ignored in street names: the Paris index drops them ("Abbé Groult
// rue" for "rue de l'Abbé Groult") so users' "de la" must not count.
const STOPWORDS = new Set(["de", "du", "des", "la", "le", "les", "l", "d", "a", "au", "aux", "et"]);

// Street type words and abbreviations of the indexes ("pl.", "imp.", "v.")
// mapped to one canonical form, so "bd" and "boulevard" compare equal.
const STREET_TYPES = {
  rue: "rue", r: "rue", ruelle: "ruelle", rueau: "ruelle",
  av: "avenue", ave: "avenue", avenue: "avenue",
  bd: "boulevard", bld: "boulevard", blvd: "boulevard", boul: "boulevard", boulevard: "boulevard",
  pl: "place", place: "place", pass: "passage", passage: "passage",
  imp: "impasse", impasse: "impasse", v: "villa", villa: "villa",
  sq: "square", square: "square", cite: "cite", al: "allee", all: "allee", allee: "allee",
  rte: "route", route: "route", pt: "pont", pont: "pont", q: "quai", quai: "quai",
  c: "cour", cour: "cour", cs: "cours", cours: "cours", port: "port",
  gal: "galerie", galerie: "galerie", pte: "porte", porte: "porte",
  ch: "chemin", chem: "chemin", chemin: "chemin", carr: "carrefour", carrefour: "carrefour",
  sentier: "sentier", sente: "sente", espl: "esplanade", esplanade: "esplanade",
  prom: "promenade", promenade: "promenade", terrasse: "terrasse", h: "hameau", hameau: "hameau",
  rondpoint: "rondpoint", voie: "voie", parvis: "parvis", passerelle: "passerelle",
  peristyle: "peristyle", chaussee: "chaussee", clos: "clos", residence: "residence",
  res: "residence", balcon: "balcon", arcades: "arcades", jardin: "jardin",
};

// Any French postcode, not only the Île-de-France ones: the index may hold
// other departments (zone "fr", common.js zoneData), and an unknown postcode
// only gives no commune hint (parseQuery).
const POSTCODE_RE = /\b\d{5}\b/;
const HOUSE_RE = /^(\d{1,4}) ?(?:bis|ter|quater|b|t)?\b/;
const ORDINAL_RE = /^(\d{1,2})(?:e|er|eme|ieme)$/;

/**
 * Normalize text for comparisons: lower case, no accents, punctuation and
 * apostrophes turned into spaces, "st"/"ste" expanded.
 * Same rules as parser/communes.py normalize_name (which normalizes the
 * guide labels at build time): keep both in sync.
 * @param {string} s
 * @returns {string} e.g. "L’Île-St-Denis" -> "l ile saint denis"
 */
export function norm(s) {
  return s
    .replace(/[’'`´]/g, " ")
    .replace(/œ/gi, "oe")
    .replace(/æ/gi, "ae")
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase()
    .replace(/rond[^a-z0-9]+point/g, "rondpoint")
    .replace(/[^a-z0-9]+/g, " ")
    .trim()
    .replace(/\bst\b/g, "saint")
    .replace(/\bste\b/g, "sainte");
}

/**
 * Split a street name into its type and its significant words.
 * @param {string[]} toks normalized words
 * @param {boolean} typeFirst look for the type at the start first (user
 *   input: "rue X") rather than at the end (index labels: "X rue")
 * @returns {{type: string|null, core: string[]}}
 */
export function streetParts(toks, typeFirst) {
  toks = toks.slice();
  let type = null;
  const order = typeFirst ? ["first", "last"] : ["last", "first"];
  for (const pos of order) {
    if (type || toks.length < 2) break;
    const t = pos === "first" ? toks[0] : toks[toks.length - 1];
    if (STREET_TYPES[t]) {
      type = STREET_TYPES[t];
      if (pos === "first") toks.shift();
      else toks.pop();
    }
  }
  return { type, core: toks.filter((t) => !STOPWORDS.has(t)) };
}

// Accented spelling of the canonical STREET_TYPES values, for display.
const TYPE_DISPLAY = { allee: "allée", cite: "cité", chaussee: "chaussée", peristyle: "péristyle", residence: "résidence", rondpoint: "rond-point" };

/**
 * An index label in reading order: the guides print the type last ("Collette
 * rue", "Vendôme pl.") to sort by name, the results show it first, spelled
 * out. Display only: the search keeps matching the index labels.
 * A label already starting with a lower-case type ("rue de la Porte") is
 * kept as is, and so is one without a type.
 * @param {string} label index label
 * @returns {string} e.g. "Collette rue" -> "rue Collette",
 *   "Vendôme pl." -> "place Vendôme", "Ferme impasse, rue" -> "impasse, rue Ferme",
 *   "Allée Bessie Smith Allée" -> "Allée Bessie Smith"
 */
export function streetLabel(label) {
  const words = label.split(" ");
  const types = [];
  while (words.length > 1) {
    const w = words[words.length - 1];
    const t = STREET_TYPES[norm(w)];
    // Several types are joined by commas: "Ferme impasse, rue".
    if (!t || (types.length && !w.endsWith(","))) break;
    types.unshift(TYPE_DISPLAY[t] ?? t);
    words.pop();
  }
  if (!types.length) return label;
  const first = STREET_TYPES[norm(words[0])];
  // "Allée Bessie Smith Allée": the type is already in front.
  if (first && types.length === 1 && (TYPE_DISPLAY[first] ?? first) === types[0]) return words.join(" ");
  if (first && words[0] === words[0].toLowerCase()) return label;
  return `${types.join(", ")} ${words.join(" ")}`;
}

/** Levenshtein distance, giving up (returning max+1) above `max`. */
function lev(a, b, max) {
  if (Math.abs(a.length - b.length) > max) return max + 1;
  let prev = Array.from({ length: b.length + 1 }, (_, j) => j);
  for (let i = 1; i <= a.length; i++) {
    const cur = [i];
    let rowMin = i;
    for (let j = 1; j <= b.length; j++) {
      cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      rowMin = Math.min(rowMin, cur[j]);
    }
    if (rowMin > max) return max + 1;
    prev = cur;
  }
  return prev[b.length];
}

/**
 * Similarity of a typed word with a label word, in [0, 1].
 * Prefixes are accepted for the last word (the user is still typing) and for
 * words of 4+ letters ("gener" for "general"); typos are accepted on longer
 * words only, so "rue" never matches "rus". Numbers must be exact.
 */
function wordScore(q, u, isLast) {
  if (q === u) return 1;
  if (/\d/.test(q) || /\d/.test(u)) return 0;
  if (u.startsWith(q) && (q.length >= 4 || (isLast && q.length >= 2))) return 0.9;
  if (q.length >= 4 && u.length >= 4) {
    const d = lev(q, u, 2);
    if (d === 1) return 0.8;
    if (d === 2 && q.length >= 7) return 0.6;
  }
  return 0;
}

/**
 * Score a street label against the street part of the query.
 * Every typed word must match a different label word (one miss allowed when
 * 3+ words are typed, to survive an undetected city name or a stray word).
 * @returns {number} 0 when not matching, else roughly in (0, 1.1]
 */
export function streetScore(q, key) {
  if (!q.core.length || !key.core.length) return 0;
  const used = new Set();
  let total = 0;
  let misses = 0;
  q.core.forEach((qw, i) => {
    let best = 0;
    let bestJ = -1;
    key.core.forEach((u, j) => {
      if (used.has(j)) return;
      const s = wordScore(qw, u, i === q.core.length - 1);
      if (s > best) [best, bestJ] = [s, j];
    });
    if (best) {
      used.add(bestJ);
      total += best;
    } else misses++;
  });
  if (misses > (q.core.length >= 3 ? 1 : 0)) return 0;
  // Coverage favors "Lecourbe rue" over "Lecourbe villa ..." style labels
  // with extra words the user did not type.
  const coverage = used.size / key.core.length;
  let score = (0.7 * total) / q.core.length + 0.3 * coverage - 0.2 * misses;
  if (q.type && key.type) score += q.type === key.type ? 0.1 : -0.1;
  return Math.max(score, 0);
}

/**
 * Whether a house number falls in the ranges of an index row.
 * @param {Array|null} ranges [[parity, first, last], ...] from the data file
 * @param {number|null} n house number
 * @param {boolean} anyParity ignore parity (fallback when no row matches
 *   strictly, since the Paris notation infers parity from the first number)
 * @returns {"yes"|"no"|"unknown"}
 */
export function numberStatus(ranges, n, anyParity = false) {
  if (ranges === null) return "unknown";
  if (ranges.length === 0) return "yes";
  if (n === null) return "unknown";
  const ok = ranges.some(
    ([p, a, b]) => (anyParity || p === null || n % 2 === p) && n >= a && (b === null || n <= b),
  );
  return ok ? "yes" : "no";
}

/**
 * Precompute normalized keys of streets and communes.
 * @param {object} data parsed web/data.jsonl
 * @returns {object} index used by `search`
 */
export function buildIndex(data) {
  const streets = data.streets.map((s, i) => {
    const [label, commune, qualifier, ranges, adult, child, page] = s;
    return {
      i, label, commune, qualifier, ranges, adult, child, page,
      key: streetParts(norm(label).split(" "), false),
    };
  });
  const communes = data.communes.map((c, i) => ({
    ...c,
    i,
    names: [c.name, ...c.alias].map((n) => norm(n).split(" ")),
  }));
  // Streets missing from the street indexes, with the index rows nearest
  // to them (parser/ban.py): `near` points at the rows themselves so the
  // results can show their sectors. Their BAN name starts with the type
  // ("Allée Yvette Guilbert"), hence typeFirst.
  const voies = (data.voies ?? []).map(([name, commune, id, near]) => ({
    name, commune, id,
    near: near.map(([row, m]) => ({ s: streets[row], m })),
    key: streetParts(norm(name).split(" "), true),
  }));
  const byPostcode = new Map();
  for (const c of communes) {
    for (const cp of c.cp) {
      if (!byPostcode.has(cp)) byPostcode.set(cp, []);
      byPostcode.get(cp).push(c.i);
    }
  }
  // Paris arrondissement number -> commune index ("Paris 15e" -> 15).
  const parisArr = new Map();
  for (const c of communes) {
    if (c.d === "75") parisArr.set(parseInt(c.insee.slice(3), 10), c.i);
  }
  // Structures for searchStructures: those of the sector blocks, then the
  // units (one structure each, code "U<j>"). `key` identifies a structure
  // printed in several blocks or lists (structureId), so a CMP
  // both in a sector block and in the intersector list is one result. The
  // heading of a unit list ("Accueil des urgences psychiatriques
  // pédiatriques") is searchable too, in `sub`: "urgences pediatriques"
  // finds them (see searchStructures for its weight).
  const structures = [];
  const add = (code, h, i, sub = "") => {
    const x = structure(h, i);
    structures.push({
      code, i, name: x.name, key: structureId(x),
      // GHU Paris aliases count as the name: "cmp amsterdam" finds the
      // 75G05-06 "CMP" of 7 rue de Bucarest.
      words: structureWords(`${x.name} ${x.site || ""} ${x.aliases.join(" ")}`),
      cmp: isCmp(x.name),
      sub: sub ? structureWords(sub) : null,
      addr: addressWords(x.addr),
    });
  };
  for (const [code, sector] of Object.entries(data.sectors)) sector.st.forEach((_, i) => add(code, sector, i));
  data.units.forEach((u, j) => add(unitCode(j), u, 0, u.sub || ""));
  return { data, streets, voies, communes, byPostcode, parisArr, structures, ...unitIndex(data) };
}

/**
 * Units to list on each sector card, by relation (see app.js sectorHtml):
 *   - `bySector`: sector code -> [{j, rel}], rel "s" when the unit serves
 *     the sector (intersector CMP of 95G01 and 95G02), "z" when the unit is
 *     only in its zone of proximity (non-sectorized structures of the zone);
 *   - `byDept`: department -> [j] of the units tied to no sector nor zone
 *     (emergency services of the whole department).
 * @param {object} data parsed data
 * @returns {{bySector: Map<string, Array<{j: number, rel: "s"|"z"}>>, byDept: Map<string, number[]>}}
 * @example unitIndex({units: [{d: "95", s: ["95G01"], z: ["95G01", "95I05"]}, {d: "95"}]})
 *   // {bySector: Map {"95G01" => [{j: 0, rel: "s"}], "95I05" => [{j: 0, rel: "z"}]},
 *   //  byDept: Map {"95" => [1]}}
 */
export function unitIndex(data) {
  const bySector = new Map();
  const byDept = new Map();
  const push = (m, k, v) => (m.has(k) ? m.get(k).push(v) : m.set(k, [v]));
  data.units.forEach((u, j) => {
    const s = u.s || [];
    const z = (u.z || []).filter((c) => !s.includes(c));
    for (const code of s) push(bySector, code, { j, rel: "s" });
    for (const code of z) push(bySector, code, { j, rel: "z" });
    if (!s.length && !z.length) push(byDept, u.d, j);
  });
  return { bySector, byDept };
}

/**
 * Find commune names written in the query tokens.
 * @returns {{communes: number[], start: number, end: number}|null} the
 *   latest exact occurrence (addresses end with the city), all communes
 *   sharing it, and its token span [start, end)
 */
function findCommuneName(idx, toks) {
  let best = null;
  for (const c of idx.communes) {
    for (const name of c.names) {
      for (let s = 0; s + name.length <= toks.length; s++) {
        if (!name.every((w, k) => toks[s + k] === w)) continue;
        // "rue de Montreuil", "Saint-Denis rue": a street named after a city.
        const before = toks[s - 1];
        const after = toks[s + name.length];
        if (before && (STOPWORDS.has(before) || STREET_TYPES[before])) continue;
        if (after && STREET_TYPES[after] && s + name.length === toks.length - 1) continue;
        const e = s + name.length;
        if (!best || e > best.end || (e === best.end && s < best.start)) {
          best = { communes: [c.i], start: s, end: e };
        } else if (e === best.end && s === best.start && !best.communes.includes(c.i)) {
          best.communes.push(c.i);
        }
      }
    }
  }
  return best || findCommuneStart(idx, toks);
}

/**
 * Fallback of findCommuneName: the query ends with the first words of a
 * commune name, as people shorten them ("evry" for Évry-Courcouronnes,
 * "pierrefitte" for Pierrefitte-sur-Seine, "saint ouen" for the 4 communes
 * whose name starts with it). The longest such ending wins.
 */
function findCommuneStart(idx, toks) {
  for (let s = 0; s < toks.length; s++) {
    const span = toks.slice(s);
    const before = toks[s - 1];
    if (before && (STOPWORDS.has(before) || STREET_TYPES[before])) continue;
    if (STOPWORDS.has(span[0]) || STREET_TYPES[span[0]] || /\d/.test(span[0])) continue;
    const found = idx.communes
      .filter((c) => c.names.some((name) => span.length < name.length && span.every((w, k) => name[k] === w)))
      .map((c) => c.i);
    if (found.length) return { communes: found, start: s, end: toks.length };
  }
  return null;
}

/**
 * Communes whose name starts with the typed words ("saint ou" -> Saint-Ouen-
 * sur-Seine, Saint-Ouen-l'Aumône...), for a city typed alone or partially.
 */
function communePrefixMatches(idx, toks) {
  if (!toks.length) return [];
  const out = [];
  for (const c of idx.communes) {
    const ok = c.names.some(
      (name) =>
        toks.length <= name.length &&
        toks.every((w, k) => (k === toks.length - 1 ? name[k].startsWith(w) : name[k] === w)),
    );
    if (ok) out.push(c.i);
  }
  return out;
}

/**
 * Read a query into its parts (see the file header).
 * @returns {{number: number|null, postcode: string|null, arr: number|null,
 *   paris: boolean, communes: number[], communeText: string|null,
 *   street: {type: string|null, core: string[]}, rest: string[]}}
 */
export function parseQuery(idx, raw, { communeNames = true } = {}) {
  let text = norm(raw);
  const out = { number: null, postcode: null, arr: null, paris: false, communes: [], communeText: null };
  const cp = text.match(POSTCODE_RE);
  if (cp) {
    out.postcode = cp[0];
    text = text.replace(cp[0], " ");
  }
  const house = text.trim().match(HOUSE_RE);
  if (house) {
    out.number = parseInt(house[1], 10);
    text = text.trim().slice(house[0].length);
  }
  let toks = text.split(" ").filter(Boolean);
  // Paris and its arrondissement: "paris 15", "paris 15e", "15e arrondissement".
  const p = toks.indexOf("paris");
  // "rue de Paris" (Montreuil, Saint-Denis...) is a street, not the city.
  const pb = toks[p - 1];
  if (p >= 0 && !(pb && (STOPWORDS.has(pb) || STREET_TYPES[pb]))) {
    out.paris = true;
    toks.splice(p, 1);
    const n = toks[p] && toks[p].match(/^(\d{1,2})(?:e|er|eme|ieme)?$/);
    if (n && +n[1] >= 1 && +n[1] <= 20) {
      out.arr = +n[1];
      toks.splice(p, 1);
    }
  }
  const ai = toks.findIndex((t, k) => ORDINAL_RE.test(t) && /^arr/.test(toks[k + 1] || (out.paris ? "arr" : "")));
  if (out.arr === null && ai >= 0 && +toks[ai].match(ORDINAL_RE)[1] <= 20) {
    out.arr = +toks[ai].match(ORDINAL_RE)[1];
    out.paris = true;
    toks.splice(ai, /^arr/.test(toks[ai + 1] || "") ? 2 : 1);
  }
  toks = toks.filter((t) => !/^arr(ondissement)?$/.test(t));
  const withCommune = toks;
  const found = communeNames ? findCommuneName(idx, toks) : null;
  if (found) {
    out.communes = found.communes;
    out.communeText = toks.slice(found.start, found.end).join(" ");
    toks = toks.slice(0, found.start).concat(toks.slice(found.end));
  }
  // Hints from the postcode and the arrondissement narrow the named commune
  // when they agree with it, and replace it when no commune was named.
  const hinted = [];
  if (out.postcode) hinted.push(...(idx.byPostcode.get(out.postcode) || []));
  if (out.arr !== null) hinted.push(idx.parisArr.get(out.arr));
  if (hinted.length) {
    const both = out.communes.filter((c) => hinted.includes(c));
    if (!out.communes.length) out.communes = [...new Set(hinted)];
    else if (both.length) out.communes = both;
    else if (found) {
      // The postcode contradicts the commune read in the text, so those
      // words end the street name: "rue Folie Méricourt 75011" is not the
      // commune of Méricourt (78), "rue Petits Champs 75001" not
      // Champs-sur-Marne.
      toks = withCommune;
      out.communes = [...new Set(hinted)];
      out.communeText = null;
    }
  }
  if (out.arr === null && out.communes.length === 1 && idx.communes[out.communes[0]].d === "75") {
    out.arr = parseInt(idx.communes[out.communes[0]].insee.slice(3), 10);
    out.paris = true;
  }
  // Number typed after the street ("rue Hoche 51"). Limited to 3 digits so
  // that "place du 8 mai 1945" keeps its year.
  if (out.number === null && toks.length > 1 && /^\d{1,3}$/.test(toks[toks.length - 1])) {
    out.number = parseInt(toks.pop(), 10);
  }
  out.rest = toks;
  out.street = streetParts(toks, true);
  return out;
}

/**
 * Search the index.
 * @param {object} idx from buildIndex
 * @param {string} raw user input
 * @returns {{q: object, communes: object[], suggestions: number[],
 *   fuzzy: boolean, groups: object[], more: number, approx: object[]}}
 *   communes: cards of named communes; suggestions: communes matching a
 *   partial name (or, when `fuzzy`, a misspelled one: "did you mean");
 *   groups: street results grouped by street (rows of a split street
 *   together), best first; approx: streets missing from the indexes, with
 *   approximate sectors (approxVoies).
 */
export function search(idx, raw, maxGroups = 12) {
  let q = parseQuery(idx, raw);
  let list = streetGroups(idx, q);
  if (q.communeText && q.street.core.length && !list.some((g) => g.inHint)) {
    // Nothing in the commune read at the end of the query: it may be the
    // end of the street name instead ("rue Folie Méricourt" typed without
    // postcode). The retry is kept only when its best street does contain
    // those words, so "3 avenue de la République Évry" (street not indexed,
    // the Évry card is the answer) is left alone. The rest of the typed
    // street must match that street too: in "1 rue truc st ouen" the retry
    // finds "Saint-Ouen av." of Paris (streetScore forgives one missing word
    // out of 3, here "truc"), but "truc" is not in it, so the street is just
    // not indexed and the Saint-Ouen-sur-Seine card (one sector for the
    // whole commune) is the answer.
    const q2 = parseQuery(idx, raw, { communeNames: false });
    const list2 = streetGroups(idx, q2);
    const words = q.communeText.split(" ").filter((w) => !STOPWORDS.has(w));
    const key2 = list2.length ? list2[0].rows[0].key : null;
    if (key2 && words.every((w) => key2.core.includes(w)) && streetScore(q.street, key2) > 0) {
      q = q2;
      list = list2;
    }
  }

  // Partial commune names: "saint ou" -> 4 communes. Also offered when a
  // commune was recognized from a short name ("saint ouen" is an alias of
  // Saint-Ouen-sur-Seine, but Saint-Ouen-l'Aumône exists too), and when the
  // words may be a street as well as a city ("saint ou" also matches the
  // Saint-Ouen streets of Paris). Not after a street type or a number.
  const typedCity =
    q.street.type || q.number !== null ? [] : q.street.core.length ? q.rest : q.communeText ? q.communeText.split(" ") : [];
  let suggestions = communePrefixMatches(idx, typedCity)
    .filter((c) => !q.communes.includes(c))
    .slice(0, 8);
  // No commune recognized: maybe a misspelled commune typed alone
  // ("bobgny", or "vincenes", which also finds the Paris "Vincennes rue").
  // Typo-corrected commune matches are then offered as "did you mean"; when
  // no street matched either, any commune containing the words is offered.
  let fuzzy = false;
  if (!q.communes.length && !suggestions.length && q.number === null && !q.street.type) {
    suggestions = communeCompletions(idx, q.rest.join(" "), 5)
      .filter((x) => x.communes.length === 1 && (x.fuzzy || !list.length))
      .map((x) => x.communes[0]);
    fuzzy = suggestions.length > 0;
  }
  return { ...result(idx, q, list, maxGroups), suggestions, fuzzy };
}

/**
 * Result object shared by `search` and `searchFields`: commune cards, the
 * first street groups and the approximate streets (approxVoies).
 * Commune cards are the named communes, unless their street was found (the
 * street rows then carry the answer) or approximated (the approximate card
 * gives the commune's issues and tier itself). When the street is in
 * neither, the card stays: it tells the sector of the commune or that it
 * depends on the street.
 */
function result(idx, q, list, maxGroups) {
  const approx = approxVoies(idx, q, list);
  const communes = q.communes
    .map((ci) => idx.communes[ci])
    .filter((c) => !(c.streets && q.street.core.length && list.some((g) => g.inHint)))
    .filter((c) => !approx.some((v) => v.commune === c.i))
    .slice(0, 8);
  return { q, communes, suggestions: [], fuzzy: false, groups: list.slice(0, maxGroups), more: Math.max(0, list.length - maxGroups), approx };
}

/**
 * Streets typed by the user that the street indexes lack but the Base
 * Adresse Nationale knows (idx.voies, see parser/ban.py): a street created
 * or renamed after the guide edition, e.g. "allée yvette guilbert 75017"
 * (absent from the 2021 Paris index), whose nearest indexed street is "Cardinet
 * rue" 81 m away, hence 75G20-21 / 75I09 as an approximate answer.
 *
 * An indexed street is always the better answer, so they are only looked
 * for when no street group of the typed commune matched; without any
 * commune typed ("allée yvette guilbert"), only when no street matched at
 * all, so a well-known street never comes with a guess.
 * @param {object} idx from buildIndex
 * @param {object} q parsed query
 * @param {object[]} list street groups (streetGroups)
 * @returns {object[]} at most 3 voies {name, commune, id, near, key, score},
 *   best first
 */
function approxVoies(idx, q, list) {
  if (!q.street.core.length || list.some((g) => g.inHint)) return [];
  // "paris" typed without arrondissement: the Paris voies only.
  const hint = new Set(q.communes.length || !q.paris ? q.communes : idx.parisArr.values());
  if (!hint.size && list.length) return [];
  return idx.voies
    .filter((v) => !hint.size || hint.has(v.commune))
    .map((v) => ({ ...v, score: streetScore(q.street, v.key) }))
    .filter((v) => v.score > 0)
    .sort((a, b) => b.score - a.score || a.name.localeCompare(b.name, "fr"))
    .slice(0, 3);
}

/** Whether every typed word starts a different word of the label (no typo
 * correction needed): "abbe gr" for "Abbé Groult rue" -> true, "abe groult"
 * -> false. Used to flag the autocorrected completions. */
function typedAsPrefixes(toks, words) {
  const used = new Set();
  return toks.every((t) => {
    const j = words.findIndex((w, k) => !used.has(k) && w.startsWith(t));
    if (j < 0) return false;
    used.add(j);
    return true;
  });
}

/** Pseudo commune of the advanced search covering the 20 arrondissements,
 * for a Paris street whose arrondissement is unknown. */
export const ALL_PARIS = "Paris (tous les arrondissements)";

/**
 * Completions of the commune field of the advanced search.
 *
 * Tiers, best first:
 *   1. a postcode or its beginning ("9310" -> Montreuil 93100), or the
 *      beginning of a commune name, word by word ("saint ou" -> Saint-Ouen-sur-Seine, Saint-Ouen-l'Aumône);
 *   2. words found anywhere in the name, with typos ("denis" -> Saint-Denis,
 *      "montreil" -> Montreuil), flagged `fuzzy` when a typo was corrected,
 *      so the UI can say "did you mean". Typo corrections are dropped when
 *      some names match as typed.
 * Typing "paris" also offers ALL_PARIS, mapping to the 20 arrondissements.
 *
 * @param {object} idx from buildIndex
 * @param {string} text what the user typed
 * @param {number} limit max completions
 * @returns {Array<{label: string, detail: string, communes: number[], fuzzy: boolean}>}
 * @example communeCompletions(idx, "montreil")[0]
 *   // {label: "Montreuil", detail: "93100", communes: [<i>], fuzzy: true}
 */
export function communeCompletions(idx, text, limit = 8) {
  const t = norm(text || "");
  if (!t) return [];
  const item = (c, fuzzy) => ({ label: c.name, detail: c.cp.join(", "), communes: [c.i], fuzzy });
  const out = [];
  if (/^\d{2,5}$/.test(t)) {
    for (const c of idx.communes) if (c.cp.some((cp) => cp.startsWith(t))) out.push(item(c, false));
    return out.slice(0, limit);
  }
  const toks = t.split(" ");
  if ("paris".startsWith(t) && t.length >= 2) {
    out.push({ label: ALL_PARIS, detail: "75001 à 75020", communes: [...idx.parisArr.values()], fuzzy: false });
  }
  const seen = new Set();
  for (const ci of communePrefixMatches(idx, toks)) {
    seen.add(ci);
    out.push(item(idx.communes[ci], false));
  }
  // Tier 2, scored like street names (any word order, prefixes, typos).
  const q = { type: null, core: toks.filter((w) => !STOPWORDS.has(w)) };
  const scored = [];
  for (const c of idx.communes) {
    if (seen.has(c.i)) continue;
    let best = 0;
    let exact = false;
    for (const name of c.names) {
      const sc = streetScore(q, { type: null, core: name.filter((w) => !STOPWORDS.has(w)) });
      if (sc > best) [best, exact] = [sc, typedAsPrefixes(q.core, name)];
    }
    if (best > 0) scored.push({ c, best, exact });
  }
  scored.sort((a, b) => b.best - a.best || a.c.name.localeCompare(b.c.name, "fr"));
  for (const x of scored) out.push(item(x.c, !x.exact));
  return dropFuzzyIfExact(out).slice(0, limit);
}

/** Typo corrections are offered only when nothing matches as typed:
 * "lecourb" lists "Lecourbe rue", not also "Bon Secours imp." (2 letters
 * away from "lecourb"). */
const dropFuzzyIfExact = (items) => (items.some((x) => !x.fuzzy) ? items.filter((x) => !x.fuzzy) : items);

/**
 * Completions of the street field of the advanced search, among the index
 * streets of the chosen communes (only Paris arrondissements, Saint-Denis
 * and Montreuil have a street index). Ranked by streetScore; `fuzzy` flags
 * the labels reached through a typo correction.
 *
 * @param {object} idx from buildIndex
 * @param {number[]} communes commune indices (from communeCompletions)
 * @param {string} text what the user typed ("abbe gr", "rue hoch")
 * @param {number} limit max completions
 * @returns {Array<{label: string, detail: string, fuzzy: boolean}>} detail:
 *   the communes of the street when several were chosen ("Paris 5e, Paris 15e")
 */
export function streetCompletions(idx, communes, text, limit = 8) {
  const q = streetParts(norm(text || "").split(" ").filter(Boolean), true);
  if (!q.core.length) return [];
  const wanted = new Set(communes);
  const byLabel = new Map();
  for (const s of idx.streets) {
    if (!wanted.has(s.commune)) continue;
    const score = streetScore(q, s.key);
    if (!score) continue;
    const x = byLabel.get(s.label) || { label: s.label, score, communes: new Set(), fuzzy: !typedAsPrefixes(q.core, s.key.core) };
    x.score = Math.max(x.score, score);
    x.communes.add(s.commune);
    byLabel.set(s.label, x);
  }
  return dropFuzzyIfExact([...byLabel.values()])
    .sort((a, b) => b.score - a.score || a.label.localeCompare(b.label, "fr"))
    .slice(0, limit)
    .map((x) => ({
      label: streetLabel(x.label),
      detail: wanted.size > 1 ? [...x.communes].sort((a, b) => a - b).map((ci) => idx.communes[ci].name).join(", ") : "",
      fuzzy: x.fuzzy,
    }));
}

/**
 * Search from the separate fields of the advanced search, skipping the
 * free-text parsing: builds the same parsed query as parseQuery would, then
 * shares the street matching and the result shape with `search`.
 *
 * @param {object} idx from buildIndex
 * @param {{communes: number[], street: string, number: string|number|null}} fields
 * @returns {object} same shape as `search`
 * @example searchFields(idx, {communes: [<Paris 15e>], street: "Abbé Groult rue", number: "40"})
 *   // groups[0]: label "Abbé Groult rue", best row 2-46, 75G16 / 75I07
 */
export function searchFields(idx, { communes, street, number }, maxGroups = 12) {
  const toks = norm(street || "").split(" ").filter(Boolean);
  const n = parseInt(String(number ?? "").trim(), 10);
  const paris = communes.some((c) => idx.communes[c].d === "75");
  const q = {
    number: Number.isNaN(n) ? null : n,
    postcode: null,
    arr: communes.length === 1 && paris ? parseInt(idx.communes[communes[0]].insee.slice(3), 10) : null,
    paris,
    communes: [...communes],
    communeText: null,
    rest: toks,
    // The field holds only the street, so the first word is its type
    // ("rue Hoche") as in parseQuery.
    street: streetParts(toks, true),
  };
  return result(idx, q, q.street.core.length ? streetGroups(idx, q) : [], maxGroups);
}

/**
 * Street results of a parsed query: index rows scored against the street
 * words, grouped by street and classified (see classifyRows), best first.
 * @param {object} idx from buildIndex
 * @param {object} q from parseQuery
 * @returns {object[]} groups {label, rows, score, inHint, best, others,
 *   otherArea, status}
 */
function streetGroups(idx, q) {
  const hint = new Set(q.communes);
  const parisHint = q.paris || q.communes.some((c) => idx.communes[c].d === "75");
  // A commune typed alone may also be a street name ("Saint-Denis" is a
  // commune and a street of Paris and Montreuil): search it as a street too.
  const streetQuery = q.street.core.length
    ? q.street
    : q.communeText
      ? streetParts(q.communeText.split(" "), true)
      : q.street;
  const alsoStreetName = !q.street.core.length && !!q.communeText;

  const scored = [];
  if (streetQuery.core.length) {
    for (const s of idx.streets) {
      const c = idx.communes[s.commune];
      const inHint = hint.has(s.commune);
      // Outside Paris a named commune restricts the search; in Paris the
      // arrondissement only ranks (guide typos, see the header).
      if (hint.size && !alsoStreetName && !inHint && !(parisHint && c.d === "75")) continue;
      const score = streetScore(streetQuery, s.key);
      if (score > 0) scored.push({ s, score, inHint: inHint && !alsoStreetName });
    }
  }

  // Group the rows of a street: a Paris street spread over arrondissements
  // or split by house numbers is one result with several rows.
  const groups = new Map();
  for (const r of scored) {
    const c = idx.communes[r.s.commune];
    const gk = (c.d === "75" ? "75" : r.s.commune) + "|" + r.s.label;
    if (!groups.has(gk)) groups.set(gk, { label: r.s.label, rows: [], score: 0, inHint: false });
    const g = groups.get(gk);
    g.rows.push(r.s);
    g.score = Math.max(g.score, r.score);
    g.inHint = g.inHint || r.inHint;
  }
  const list = [...groups.values()];
  for (const g of list) classifyRows(idx, g, q, hint);
  list.sort(
    (a, b) =>
      Number(b.inHint) - Number(a.inHint) ||
      b.score - a.score ||
      Number(b.status === "match") - Number(a.status === "match") ||
      a.label.localeCompare(b.label, "fr"),
  );
  return list;
}

/**
 * Split the rows of a street group into the best rows and the others, given
 * the house number and the commune/arrondissement hint.
 * Sets g.best (rows to show first), g.others, g.otherArea (a best row is
 * outside the typed commune/arrondissement) and g.status:
 *   "match"   a row fits the number (or the whole street is in one sector)
 *   "parity"  fits only when ignoring parity, to double check in the PDF
 *   "check"   the qualifier could not be parsed, to read in the PDF
 *   "choose"  no number typed and several sectors: the user must pick
 *   "outside" the number fits no listed range
 */
export function classifyRows(idx, g, q, hint) {
  // Rows of the hinted commune/arrondissement first, the other rows of the
  // street only when none fits (they may be a guide typo on the
  // arrondissement, like "Lecourbe rue 245-FIN, 200-FIN" printed in the 5e).
  const hinted = g.rows.filter((r) => hint.has(r.commune));
  const pool = hinted.length ? hinted : g.rows;
  let best = [];
  g.status = "match";
  if (q.number === null) {
    best = pool;
    if (new Set(pool.map((r) => r.adult + r.child)).size > 1) g.status = "choose";
  } else {
    const fit = (rows, anyParity) => rows.filter((r) => numberStatus(r.ranges, q.number, anyParity) === "yes");
    const tiers = [
      [pool, false, "match"],
      [g.rows, false, "match"],
      [pool, true, "parity"],
      [g.rows, true, "parity"],
    ];
    for (const [rows, anyParity, status] of tiers) {
      best = fit(rows, anyParity);
      if (best.length) {
        g.status = status;
        break;
      }
    }
    if (!best.length) {
      // Unparsed qualifiers: the user has to read them.
      best = pool.filter((r) => r.ranges === null);
      g.status = best.length ? "check" : "outside";
      if (!best.length) best = pool;
    }
  }
  g.best = best;
  g.others = g.rows.filter((r) => !best.includes(r));
  g.otherArea = hint.size > 0 && best.some((r) => !hint.has(r.commune));
}

/**
 * Distinct sector pairs of a commune with a street index, with the number of
 * index rows of each: what to show for "Paris 15e" typed without a street.
 * @returns {Array<{adult: string, child: string, n: number}>}
 */
export function communeSectorSummary(idx, communeIndex) {
  const counts = new Map();
  for (const s of idx.streets) {
    if (s.commune !== communeIndex) continue;
    const k = s.adult + "|" + s.child;
    counts.set(k, (counts.get(k) || 0) + 1);
  }
  return [...counts.entries()]
    .map(([k, n]) => ({ adult: k.split("|")[0], child: k.split("|")[1], n }))
    .sort((a, b) => b.n - a.n);
}

/*
 * Structure search: "cmp javel", "centre medico psychologique javel",
 * "hopital de jour", "75G16". Independent of the address search above: the
 * app shows both, structures first.
 */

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
function addressWords(addr) {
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
 * (CMP first) and the sector cards of app.js (CMP shown, the rest folded),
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
