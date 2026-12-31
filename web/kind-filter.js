/*
 * Structure-type filter of the search page (the "Réglages avancés" panel,
 * app.js): which kinds of structures the results list. A kind is the code
 * of common.js structure().kind ("cmp", "hosp", "hdj"...), whose labels are
 * meta.stkinds of the data (parser/structure_names.py STRUCTURE_KINDS);
 * a structure whose name says no kind has kind "" ("non catégorisée").
 *
 * A filter is { off: Set of unticked kinds, none: whether the structures
 * without a kind are shown }. Only the unticked kinds are stored, so a kind
 * added to the data later is shown until unticked, and a stored kind that
 * no longer exists is ignored. Kept across visits in localStorage under a
 * versioned key, as JSON, e.g. {"off":["addicto","hdj"],"none":false}; the
 * key is removed when everything is shown (the default).
 *
 * Also the kind words of the search field ("cmp g14", kindWords), which
 * override the saved filter for that query (queryKindFilter).
 *
 * Pure functions, tested in tests/test_common.mjs; results.js applies the
 * filter to the sector cards and the structure search results.
 */

import { storageGet, storageSet } from "./page.js";
import { norm } from "./streets.js";

export const KINDS_KEY = "psymap.kinds.v1";

/** Everything shown: the default, and what "Tout afficher" restores. */
export const allKinds = () => ({ off: new Set(), none: true });

/**
 * Filter from its stored JSON; anything unreadable gives the default.
 * @param {string|null} text
 * @returns {{off: Set<string>, none: boolean}}
 */
export function parseKindFilter(text) {
  let v = null;
  try {
    v = JSON.parse(text);
  } catch {
    return allKinds();
  }
  if (!v || typeof v !== "object") return allKinds();
  return {
    off: new Set(Array.isArray(v.off) ? v.off.filter((k) => typeof k === "string" && k) : []),
    none: v.none !== false,
  };
}

/**
 * Stored JSON of a filter, null for the default (storageSet then removes the key).
 * @param {{off: Set<string>, none: boolean}} f
 * @returns {string|null}
 */
export function serializeKindFilter(f) {
  if (!f.off.size && f.none) return null;
  return JSON.stringify({ off: [...f.off].sort(), none: f.none });
}

/** The saved filter (`g`: object holding localStorage, for the tests). */
export const loadKindFilter = (g = globalThis) => parseKindFilter(storageGet("localStorage", KINDS_KEY, g));
/** Save a filter; see loadKindFilter. */
export const saveKindFilter = (f, g = globalThis) => storageSet("localStorage", KINDS_KEY, serializeKindFilter(f), g);

/**
 * Whether a filter shows a structure of this kind ("" for none).
 * @param {{off: Set<string>, none: boolean}} f
 * @param {string} kind
 */
export const kindShown = (f, kind) => (kind ? !f.off.has(kind) : f.none);

/**
 * Split structures (anything with a `kind`) into those a filter shows and
 * the number it hides.
 * @template {{kind: string}} T
 * @param {{off: Set<string>, none: boolean}} f
 * @param {T[]} list
 * @returns {{shown: T[], hidden: number}}
 */
export function applyKindFilter(f, list) {
  const shown = list.filter((x) => kindShown(f, x.kind));
  return { shown, hidden: list.length - shown.length };
}

/**
 * Kinds of the data a filter hides, in the order of meta.stkinds (stored
 * kinds unknown to the data are left out).
 * @param {{off: Set<string>}} f
 * @param {Object<string, string>} stkinds meta.stkinds, code -> label
 * @returns {string[]} codes
 */
export const hiddenKinds = (f, stkinds) => Object.keys(stkinds).filter((k) => f.off.has(k));

/**
 * What a filter hides, as a list for the results, or "" when it hides
 * nothing, e.g. "Addictologie, Hôpital de jour, non catégorisées"; past
 * three kinds only their number ("5 types, non catégorisées").
 * @param {{off: Set<string>, none: boolean}} f
 * @param {Object<string, string>} stkinds meta.stkinds
 * @returns {string}
 */
export function kindFilterSummary(f, stkinds) {
  const off = hiddenKinds(f, stkinds);
  const parts = off.length > 3 ? [`${off.length} types`] : off.map((k) => stkinds[k]);
  if (!f.none) parts.push("non catégorisées");
  return parts.join(", ");
}

/*
 * Kind words of the search field ("cmp g14", "hdj 13g01"): structure-search.js
 * reads them as the kinds wanted. Each kind of meta.stkinds is named by its
 * code ("hdj") and its label ("hopital de jour"), both normalized
 * (streets.js norm), and by the extra words below: spellings and acronyms
 * the label does not contain. Only the kinds of the data are used, so an
 * alias of a kind the data lacks is ignored. Ambiguous words stay out
 * ("hc", "jour"); "hospitalisation" alone is full-time hospitalization,
 * "hospitalisation de jour" day hospital (the longest phrase wins).
 */
export const KIND_ALIASES = {
  hosp: ["hospitalisation", "hospit"],
  urgence: ["urgences", "crise"],
  addicto: ["addiction", "addictions"],
  hdj: ["hj", "hospitalisation de jour"],
  cattp: ["cattg"],
  rehab: ["rehabilitation", "postcure"],
  jeunes: ["ado", "ados", "adolescent", "adolescents"],
  medsoc: ["medico social"],
  consult: ["consultation"],
};

/**
 * Phrases naming a kind, longest first (in words), for kindPhrases.
 * @param {Object<string, string>} stkinds meta.stkinds
 * @returns {Array<{words: string[], kind: string}>}
 * @example kindWords({hdj: "Hôpital de jour"})
 *   // [{words: ["hopital", "de", "jour"], kind: "hdj"}, {words: ["hospitalisation", "de", "jour"], kind: "hdj"}, {words: ["hdj"], kind: "hdj"}, {words: ["hj"], kind: "hdj"}]
 */
export function kindWords(stkinds) {
  const list = Object.entries(stkinds).flatMap(([kind, label]) =>
    [...new Set([kind, label, ...(KIND_ALIASES[kind] || [])].map(norm))].map((p) => ({ words: p.split(" "), kind })),
  );
  return list.sort((a, b) => b.words.length - a.words.length);
}

/**
 * Take the kind words out of normalized words, longest phrase first:
 * ["cmp", "javel"] -> {kinds: ["cmp"], rest: ["javel"]}.
 * @param {string[]} words normalized words of the query
 * @param {Array<{words: string[], kind: string}>} phrases from kindWords
 * @returns {{kinds: string[], rest: string[]}} kinds without repeats, in
 *   the order typed, and the other words
 */
export function kindPhrases(words, phrases) {
  const kinds = [];
  const rest = [];
  for (let i = 0; i < words.length; ) {
    const p = phrases.find((x) => x.words.every((w, j) => words[i + j] === w));
    if (p) {
      if (!kinds.includes(p.kind)) kinds.push(p.kind);
      i += p.words.length;
    } else rest.push(words[i++]);
  }
  return { kinds, rest };
}

/**
 * Filter in effect for one query. Kinds named in the query override the
 * saved filter for that query: with a sector code ("cmp g14") only those
 * kinds are shown, uncategorised structures hidden; in a name search
 * ("cmp javel") nothing is hidden, the words already choose the
 * structures. Without kind words, the saved filter.
 * @param {{off: Set<string>, none: boolean}} saved
 * @param {string[]} kinds kinds named in the query
 * @param {boolean} bySector whether the query named sectors
 * @param {Object<string, string>} stkinds meta.stkinds
 * @returns {{off: Set<string>, none: boolean}}
 */
export function queryKindFilter(saved, kinds, bySector, stkinds) {
  if (!kinds.length) return saved;
  if (!bySector) return allKinds();
  return { off: new Set(Object.keys(stkinds).filter((k) => !kinds.includes(k))), none: false };
}
