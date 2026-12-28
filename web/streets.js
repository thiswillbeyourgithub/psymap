/*
 * Street-name matching of the search engine (search.js): text
 * normalization, the split of a street name into type and core words, the
 * display label of an index label, the typo-tolerant word scoring and the
 * house-number ranges of an index row. Pure functions, no DOM, tested with
 * node (tests/test_search.mjs).
 */

// Words ignored in street names: the Paris index drops them ("Abbé Groult
// rue" for "rue de l'Abbé Groult") so users' "de la" must not count.
export const STOPWORDS = new Set(["de", "du", "des", "la", "le", "les", "l", "d", "a", "au", "aux", "et"]);

// Street type words and abbreviations of the indexes ("pl.", "imp.", "v.")
// mapped to one canonical form, so "bd" and "boulevard" compare equal.
export const STREET_TYPES = {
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
export function wordScore(q, u, isLast) {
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

/** Whether every typed word starts a different word of the label (no typo
 * correction needed): "abbe gr" for "Abbé Groult rue" -> true, "abe groult"
 * -> false. Used to flag the autocorrected completions. */
export function typedAsPrefixes(toks, words) {
  const used = new Set();
  return toks.every((t) => {
    const j = words.findIndex((w, k) => !used.has(k) && w.startsWith(t));
    if (j < 0) return false;
    used.add(j);
    return true;
  });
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
