/*
 * Print selection of the search page (app.js): the structures ticked to go
 * on the print page (print.js), their bottom bar and the opening of the
 * print page. The cards that show the checkboxes are drawn by results.js.
 */

import { storageGet, storageSet } from "./page.js";

/* Structures picked for the print page, as common.js structureKey strings.
 * Kept across searches (a patient may need an adult and a child CMP, or two
 * addresses) and across reloads of the tab (sessionStorage, which is never
 * shared with other tabs and is dropped when the tab closes). Every storage
 * access goes through page.js storageGet/storageSet, which never throw:
 * with cookies blocked the page works, without remembering anything. */
const SEL_KEY = "psymap.selection";
function readSelection() {
  try {
    const keys = JSON.parse(storageGet("sessionStorage", SEL_KEY));
    return Array.isArray(keys) ? keys : [];
  } catch {
    return []; // corrupted value
  }
}
export const selected = new Set(readSelection());

/** Add or remove a structure from the print selection, everywhere it is shown. */
export function toggleSelected(key, on = !selected.has(key)) {
  if (on) selected.add(key);
  else selected.delete(key);
  storageSet("sessionStorage", SEL_KEY, JSON.stringify([...selected]));
  for (const li of document.querySelectorAll(`li[data-key="${CSS.escape(key)}"]`)) {
    li.classList.toggle("sel", on);
    li.querySelector("[data-pick]").checked = on;
  }
  renderSelBar();
}

/** Bottom bar with the size of the selection, shown when it is not empty. */
export function renderSelBar() {
  const bar = document.querySelector("#selbar");
  bar.hidden = selected.size === 0;
  // The bar is fixed over the page: keep room for it (style.css #selbar).
  document.body.classList.toggle("with-selbar", !bar.hidden);
  document.querySelector("#selcount").textContent = `${selected.size} structure${selected.size > 1 ? "s" : ""} sélectionnée${selected.size > 1 ? "s" : ""}`;
}

/** Open the print page (print.js) with these structures, in a new tab so the
 * search stays as it was. */
export function openPrint(keys) {
  window.open("print.html#s=" + encodeURIComponent(keys.join(",")), "_blank", "noopener");
}
