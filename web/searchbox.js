/*
 * Pure helpers of the search box of the search page (app.js): the debounce
 * of the typing, the recent searches list and the keyboard navigation of the
 * results. No DOM, so the node tests (tests/test_common.mjs) cover them.
 */

/**
 * Debounce whose delay follows the measured cost of `fn`, so typing stays
 * fluid on slow phones.
 *
 * A fixed short delay (120 ms) is fine on a desktop where a search takes
 * ~20-90 ms, but on a phone 5-10 times slower a search started between two
 * keystrokes blocks the page for most of a second and the keyboard lags.
 * Here the delay is `factor` times the smoothed duration of the previous
 * runs, clamped to [min, max]: about 120 ms on a desktop, up to `max` on a
 * slow phone, so the search waits for a pause in the typing.
 * @param {() => void} fn work to run (search and render)
 * @param {object} [opts]
 * @param {number} [opts.min=120] shortest delay, ms
 * @param {number} [opts.max=700] longest delay, ms
 * @param {number} [opts.factor=2] delay per ms of work
 * @param {() => number} [opts.now] clock, injectable for tests
 * @returns {{(): void, flush: () => void, cancel: () => void, delay: () => number}}
 *   call it on each keystroke; `flush()` runs a pending call now (Enter key,
 *   arrows of an autocomplete list that must see up-to-date items);
 *   `cancel()` drops it (a pick that already rendered); `delay()` is the
 *   current delay
 * @example
 *   const typed = adaptiveDebounce(render);
 *   input.addEventListener("input", typed);
 */
export function adaptiveDebounce(fn, { min = 120, max = 700, factor = 2, now = () => performance.now() } = {}) {
  let timer = null;
  let cost = null; // smoothed duration of fn, ms; null before the first run
  const delay = () => Math.min(max, Math.max(min, factor * (cost ?? 0)));
  const run = () => {
    timer = null;
    const t = now();
    fn();
    const took = now() - t;
    // Moving average: one slow run (garbage collection) does not double the
    // delay for good, a lasting slowness does within a few runs.
    cost = cost === null ? took : 0.6 * cost + 0.4 * took;
  };
  const d = () => {
    clearTimeout(timer);
    timer = setTimeout(run, delay());
  };
  d.flush = () => {
    if (timer === null) return;
    clearTimeout(timer);
    run();
  };
  d.cancel = () => {
    clearTimeout(timer);
    timer = null;
  };
  d.delay = delay;
  return d;
}

/*
 * Recent searches of the main search box, so a doctor can get back to the
 * address of a patient seen earlier in the day without typing it again.
 *
 * They hold patient addresses, so they are kept as little as possible: in
 * localStorage of this browser only (never sent), at most RECENT_MAX entries,
 * each dropped RECENT_TTL_MS after it was last searched, and the search page
 * has a button to forget them all. localStorage rather than sessionStorage
 * because the point is to survive closing the tab (a consultation the next
 * morning); the expiry is applied by pruneRecent each time the list is read
 * or written, as localStorage itself never expires.
 *
 * The functions below are pure (list in, list out, injectable clock) so they
 * can be tested in node; app.js does the reading and writing.
 * Shape of the stored list, newest first:
 *   [{ q: "12 rue Lecourbe 75015", t: 1765200000000 }, { q: "Étampes", t: ... }]
 */
export const RECENT_KEY = "psymap.recent";
export const RECENT_MAX = 5;
export const RECENT_TTL_MS = 72 * 3600 * 1000;

/**
 * Keep the valid, unexpired entries of a recent searches list, newest first,
 * at most RECENT_MAX.
 * @param {unknown} list parsed localStorage value (anything: an old or
 *   hand-edited value must not break the page)
 * @param {number} now current time, ms since epoch
 * @returns {Array<{q: string, t: number}>}
 */
export function pruneRecent(list, now) {
  if (!Array.isArray(list)) return [];
  return list
    .filter((e) => e && typeof e.q === "string" && e.q.trim() && Number.isFinite(e.t) && now - e.t < RECENT_TTL_MS && e.t <= now)
    .sort((a, b) => b.t - a.t)
    .slice(0, RECENT_MAX);
}

/**
 * Put a query at the top of a recent searches list.
 *
 * An entry that the new query extends or shortens is replaced instead of
 * kept, because the list is fed while typing (after a pause, see app.js):
 * "12 rue lec" then "12 rue lecourbe 75015" leaves only the latter, and
 * searching an entry again just moves it to the top. Comparison ignores
 * case and surrounding spaces.
 * @param {unknown} list current list (pruned here)
 * @param {string} q query as typed
 * @param {number} now current time, ms since epoch
 * @returns {Array<{q: string, t: number}>} the new list
 * @example
 *   addRecent([{ q: "12 rue lec", t: 1 }], "12 rue Lecourbe", 2)
 *   // -> [{ q: "12 rue Lecourbe", t: 2 }]
 */
export function addRecent(list, q, now) {
  const key = (s) => s.trim().toLowerCase();
  const k = key(q);
  const kept = pruneRecent(list, now);
  if (!k) return kept;
  const others = kept.filter((e) => !k.startsWith(key(e.q)) && !key(e.q).startsWith(k));
  return pruneRecent([{ q: q.trim(), t: now }, ...others], now);
}

/**
 * Keyboard navigation of the search results (app.js). A position is a result
 * card `g` (a commune, a street, a sector) and either the card itself
 * (`u` = -1) or its structure `u`. Up and down move within the current
 * level, stopping at both ends; right enters the structures of the card,
 * left goes back to the cards. With a single card there is no card level:
 * Tab lands on its first structure and left stays there.
 * @param {{g: number, u: number} | null} pos current position, null when the
 *   key comes from the search field
 * @param {string} key "Tab", "ArrowUp", "ArrowDown", "ArrowLeft" or "ArrowRight"
 * @param {number[]} sizes number of structures of each card
 * @returns {{g: number, u: number} | null} new position, null when the key
 *   does nothing here (left to the browser)
 * @example
 *   navMove(null, "Tab", [2, 3]);                 // {g: 0, u: -1}, the first card
 *   navMove({ g: 0, u: -1 }, "ArrowDown", [2, 3]); // {g: 1, u: -1}
 *   navMove({ g: 1, u: -1 }, "ArrowRight", [2, 3]); // {g: 1, u: 0}
 *   navMove(null, "Tab", [3]);                    // {g: 0, u: 0}, one card: its first structure
 */
export function navMove(pos, key, sizes) {
  if (!sizes.length) return null;
  const single = sizes.length === 1;
  if (!pos) return key === "Tab" ? { g: 0, u: single && sizes[0] ? 0 : -1 } : null;
  const { g, u } = pos;
  const clamp = (k, n) => Math.min(Math.max(k, 0), n - 1);
  const step = { ArrowDown: 1, ArrowUp: -1 }[key];
  if (step) return u < 0 ? { g: clamp(g + step, sizes.length), u } : { g, u: clamp(u + step, sizes[g]) };
  if (key === "ArrowRight" && u < 0 && sizes[g]) return { g, u: 0 };
  if (key === "ArrowLeft" && u >= 0 && !single) return { g, u: -1 };
  return null;
}
