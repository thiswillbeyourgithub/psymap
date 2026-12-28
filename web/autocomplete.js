/*
 * Autocomplete lists of the search page (app.js): the main search field
 * (search.js mainCompletions: communes and Île-de-France streets) and the
 * advanced search fields (commune, then street: communeCompletions and
 * streetCompletions).
 */

import { esc } from "./common.js";
import { adaptiveDebounce } from "./searchbox.js";

/**
 * Minimal accessible autocomplete (combobox pattern) for an input and its
 * <ul role="listbox">: arrows move, Enter picks (the first item when none is
 * highlighted, the fastest path when the right answer is on top), Escape or
 * leaving the field closes. Typo-corrected items (fuzzy) come after a
 * "Vouliez-vous dire" heading.
 * @param {HTMLInputElement} inp
 * @param {HTMLUListElement} list
 * @param {(text: string) => Array<{label: string, detail: string, fill?: string, fuzzy: boolean}>} complete
 * @param {(item: object) => void} onPick called after the input got
 *   item.fill, or item.label when it has no fill
 * @param {object} [opts]
 * @param {boolean} [opts.openOnFocus] list the completions on focus, not
 *   only while typing
 * @param {boolean} [opts.enterPicksFirst] Enter with nothing highlighted
 *   picks the first item; when false it is left to the page (the main
 *   field searches what is typed, the list is only a help)
 * @returns {{refresh: () => void}} refresh: list again the completions of
 *   the focused input, after a change of what `complete` knows
 */
export function autocomplete(inp, list, complete, onPick, { openOnFocus = true, enterPicksFirst = true } = {}) {
  let items = [];
  let active = -1;
  const options = () => list.querySelectorAll("[data-k]");
  const close = () => {
    list.hidden = true;
    inp.setAttribute("aria-expanded", "false");
    inp.removeAttribute("aria-activedescendant");
    active = -1;
  };
  const open = () => {
    items = inp.disabled ? [] : complete(inp.value);
    active = -1;
    if (!items.length) return close();
    const firstFuzzy = items.findIndex((x) => x.fuzzy);
    list.innerHTML = items
      .map(
        (x, k) =>
          (k === firstFuzzy ? `<li class="dym" role="presentation">Vouliez-vous dire :</li>` : "") +
          `<li role="option" id="${list.id}-${k}" data-k="${k}">${esc(x.label)}${x.detail ? ` <span class="ad">${esc(x.detail)}</span>` : ""}</li>`,
      )
      .join("");
    list.hidden = false;
    inp.setAttribute("aria-expanded", "true");
  };
  const highlight = (k) => {
    active = k;
    options().forEach((li, j) => li.setAttribute("aria-selected", String(j === k)));
    inp.setAttribute("aria-activedescendant", `${list.id}-${k}`);
    options()[k].scrollIntoView({ block: "nearest" });
  };
  // Completions while typing are debounced like the main search; focus and
  // arrows open the list at once.
  const typedOpen = adaptiveDebounce(open);
  const choose = (k) => {
    typedOpen.cancel();
    const x = items[k];
    inp.value = x.fill ?? x.label;
    close();
    onPick(x);
  };
  inp.addEventListener("input", typedOpen);
  if (openOnFocus) inp.addEventListener("focus", open);
  inp.addEventListener("blur", () => {
    typedOpen.cancel();
    close();
  });
  inp.addEventListener("keydown", (e) => {
    // Arrows and Enter act on the list of what is typed now.
    if (["ArrowDown", "ArrowUp", "Enter"].includes(e.key)) typedOpen.flush();
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      if (list.hidden) open();
      if (!items.length) return;
      e.preventDefault();
      highlight((active + (e.key === "ArrowDown" ? 1 : -1) + items.length) % items.length);
    } else if (e.key === "Enter" && !list.hidden && (active >= 0 || enterPicksFirst)) {
      e.preventDefault();
      choose(Math.max(active, 0));
    } else if (e.key === "Enter" || e.key === "Escape") {
      // Escape closes an open list without emptying the field (the default
      // of a type="search" input).
      if (e.key === "Escape" && !list.hidden) e.preventDefault();
      typedOpen.cancel();
      close();
    }
  });
  // pointerdown (not click) with preventDefault keeps the focus in the
  // input: otherwise its blur would close the list before the tap lands.
  list.addEventListener("pointerdown", (e) => {
    const li = e.target.closest("[data-k]");
    if (!li) return;
    e.preventDefault();
    choose(+li.dataset.k);
  });
  return { refresh: () => document.activeElement === inp && open() };
}
