/*
 * The Île-de-France street list of the search: every street name of the
 * Base Adresse Nationale with its communes (streets-idf.jsonl, written by
 * parser/ban_streets.py). The street indexes of the guides only cover
 * Paris, Saint-Denis and Montreuil; this list says in which communes a
 * typed street is, so search.js can:
 *   - suggest them when a query names no commune and its street is in no
 *     index ("rue Albert-Dhalenne" -> "Rue Albert Dhalenne,
 *     Saint-Ouen-sur-Seine (93400)"), see streetSuggestions;
 *   - complete a street typed in the main search field
 *     (streetListCompletions, used by search.js mainCompletions).
 * Loaded by app.js on the first search of the zone "idf" (about 650 KB
 * compressed); everything runs locally, nothing is sent while typing.
 * Pure functions, no DOM, tested with node (tests/test_idf_streets.mjs).
 */

import { norm, streetParts, streetScore, typedAsPrefixes, wordScore } from "./streets.js";

/**
 * Parse streets-idf.jsonl against the communes of the data file.
 * @param {string} text the file: one JSON array per street name,
 *   ["Rue Albert Dhalenne", "93070", "93066 Pierrefitte-sur-Seine", ...],
 *   INSEE codes optionally followed by the place to type with the street
 *   (a former commune known as an alias, see parser/ban_streets.py)
 * @param {object[]} communes communes of the data file (data.communes),
 *   whose position is the commune index of the search index
 * @returns {{streets: object[], byCore: Map<string, object[]>, byWord: Map<string, number[]>, homonyms: Set<string>}}
 *   streets {name, key, places: [{commune, place}]}; byCore: the streets by
 *   significant words ("albert dhalenne"); byWord: the positions in
 *   `streets` of the streets having each word (candidates); homonyms:
 *   commune names shared by several communes, typed with their postcode
 *   (fillText)
 * @example parseStreetList('["Rue Albert Dhalenne","93070"]\n', communes).streets[0]
 *   // {name: "Rue Albert Dhalenne", key: {type: "rue", core: ["albert", "dhalenne"]},
 *   //  places: [{commune: <index of Saint-Ouen-sur-Seine>, place: null}]}
 */
export function parseStreetList(text, communes) {
  const byInsee = new Map();
  const names = new Map();
  communes.forEach((c, i) => {
    if (c.insee && !byInsee.has(c.insee)) byInsee.set(c.insee, i);
    names.set(c.name, (names.get(c.name) || 0) + 1);
  });
  const streets = [];
  const byCore = new Map();
  const byWord = new Map();
  const push = (m, k, v) => (m.has(k) ? m.get(k).push(v) : m.set(k, [v]));
  for (const line of text.split("\n")) {
    if (!line.trim()) continue;
    const [name, ...codes] = JSON.parse(line);
    const places = [];
    for (const code of codes) {
      const sp = code.indexOf(" ");
      const commune = byInsee.get(sp < 0 ? code : code.slice(0, sp));
      if (commune !== undefined) places.push({ commune, place: sp < 0 ? null : code.slice(sp + 1) });
    }
    if (!places.length) continue;
    const s = { name, key: streetParts(norm(name).split(" "), true), places };
    for (const w of new Set(s.key.core)) push(byWord, w, streets.length);
    streets.push(s);
    push(byCore, s.key.core.join(" "), s);
  }
  return { streets, byCore, byWord, homonyms: new Set([...names].filter(([, n]) => n > 1).map(([n]) => n)) };
}

/**
 * The streets that may match a typed street: streetScore needs every typed
 * word to match a word of the street, but one when 3+ words are typed, so
 * a matching street has a word matching the most selective typed word, or
 * one of the two most selective. Scoring the ~25,000 distinct words instead
 * of the ~63,000 streets makes a completion about 10 times faster, with the
 * same results.
 * @param {object} list from parseStreetList
 * @param {string[]} core typed significant words
 * @returns {object[]} streets of the list, unordered
 */
function candidates(list, core) {
  const hits = core.map((q, i) => {
    const ids = [];
    for (const [w, posting] of list.byWord) if (wordScore(q, w, i === core.length - 1) > 0) ids.push(...posting);
    return ids;
  });
  hits.sort((a, b) => a.length - b.length);
  const ids = new Set(core.length >= 3 ? [...hits[0], ...hits[1]] : hits[0]);
  return [...ids].map((i) => list.streets[i]);
}

/**
 * Streets of the list matching the street part of a query, best first.
 * Same significant words first ("rue Albert-Dhalenne" -> "Rue Albert
 * Dhalenne"), else the typo-tolerant word matching of the street indexes
 * (streets.js streetScore: "rue albert dalenne", "rue albert dh").
 * @param {object} list from parseStreetList
 * @param {{type: string|null, core: string[]}} street parsed street
 * @param {Set<number>|null} communes restrict to these commune indices
 * @param {boolean} exactFirst stop at the same-words streets when there are
 *   some (the "did you mean" of a full name), else rank them with the rest
 *   (completion of a name being typed)
 * @returns {Array<{s: object, places: object[], score: number, fuzzy: boolean}>}
 *   fuzzy: reached through a typo correction
 */
function matchStreets(list, street, communes, exactFirst) {
  if (!street.core.length) return [];
  const keep = (s) => (communes ? s.places.filter((p) => communes.has(p.commune)) : s.places);
  const exact = exactFirst ? (list.byCore.get(street.core.join(" ")) || []) : [];
  const pool = exact.some((s) => keep(s).length) ? exact : candidates(list, street.core);
  const out = [];
  for (const s of pool) {
    const places = keep(s);
    if (!places.length) continue;
    const score = streetScore(street, s.key);
    if (score > 0) out.push({ s, places, score, fuzzy: !typedAsPrefixes(street.core, s.key.core) });
  }
  return out.sort((a, b) => b.score - a.score || a.s.name.localeCompare(b.s.name, "fr"));
}

/** What to type for a street of a commune: the street, then the place (a
 * former commune) or the commune name, plus the postcode when the name is
 * shared ("Blandy 77115"), so the normal search lands on that commune. */
function fillText(list, communes, number, name, { commune, place }) {
  const c = communes[commune];
  const where = place ?? (list.homonyms.has(c.name) ? `${c.name} ${c.cp[0]}` : c.name);
  return `${number !== null ? `${number} ` : ""}${name} ${where}`;
}

/** "Saint-Ouen-sur-Seine (93400)", or the place and its commune for a
 * former commune ("Pierrefitte-sur-Seine (Saint-Denis)"). */
function placeText(communes, { commune, place }) {
  const c = communes[commune];
  return place ? `${place} (${c.name})` : `${c.name} (${c.cp.join(", ")})`;
}

/** The places of a street in alphabetical order of their placeText. */
const byPlace = (communes, places) => [...places].sort((a, b) => placeText(communes, a).localeCompare(placeText(communes, b), "fr"));

/**
 * "Did you mean" for a query naming no commune whose street is in no index:
 * the communes having the typed street, best street first, a street's
 * communes in alphabetical order.
 * @param {object} list from parseStreetList
 * @param {object[]} communes the communes of the search index (idx.communes)
 * @param {object} q parsed query (search.js parseQuery)
 * @param {number} limit max suggestions
 * @returns {Array<{label: string, fill: string}>} e.g. {label: "Rue Albert
 *   Dhalenne, Saint-Ouen-sur-Seine (93400)", fill: "Rue Albert Dhalenne
 *   Saint-Ouen-sur-Seine"}, the house number typed kept in `fill`
 */
export function streetSuggestions(list, communes, q, limit = 8) {
  const out = [];
  for (const m of matchStreets(list, q.street, null, true)) {
    const places = byPlace(communes, m.places);
    for (const p of places) {
      if (out.length >= limit) return out;
      out.push({ label: `${m.s.name}, ${placeText(communes, p)}`, fill: fillText(list, communes, q.number, m.s.name, p) });
    }
  }
  return out;
}

/**
 * Completions of a street typed in the main search field ("rue albert dh",
 * "12 av jean jaures montreuil"), one per street and commune, in the
 * communes of the query when it names some. A street of many communes
 * gives at most 3 of them when other streets match too, so "rue de la
 * rep" does not fill the list with one name.
 * @param {object} list from parseStreetList
 * @param {object[]} communes idx.communes
 * @param {object} q parsed query (search.js parseQuery)
 * @param {number} limit max completions
 * @returns {Array<{label: string, detail: string, fill: string, fuzzy: boolean}>}
 */
export function streetListCompletions(list, communes, q, limit = 8) {
  const matches = matchStreets(list, q.street, q.communes.length ? new Set(q.communes) : null, false);
  const perStreet = matches.length > 1 ? 3 : limit;
  const out = [];
  for (const m of matches) {
    const places = byPlace(communes, m.places);
    for (const p of places.slice(0, perStreet)) {
      if (out.length >= limit) return out;
      out.push({ label: m.s.name, detail: placeText(communes, p), fill: fillText(list, communes, q.number, m.s.name, p), fuzzy: m.fuzzy });
    }
  }
  return out;
}
