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
 * Pure functions, tested in tests/test_common.mjs; results.js applies the
 * filter to the sector cards and the structure search results.
 */

import { storageGet, storageSet } from "./page.js";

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
