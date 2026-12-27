/*
 * psymap print page: the structures picked on the search page (app.js), a
 * message for the patient ("vous avez rendez-vous le ... dans ce CMP
 * sectorisé") and a button that opens the browser's print dialog.
 *
 * The structures come from the URL fragment, "#s=75G16:1,75I07:0,U12:0" (see
 * common.js structureKey and holder), and are read back from data.jsonl, so the page can
 * be reloaded or bookmarked.
 *
 * The whole sheet (#doc) is contenteditable, so the clinician adapts any
 * line to the patient before printing. Edits stay in the page only: they
 * may contain the patient's name, so they are never stored nor put in the
 * URL (only the CPOA checkbox is remembered, see CPOA_KEY). To keep them, the sheet is rendered once (load, or a fragment edited
 * by hand); removing a structure or toggling the CPOA only touches its own
 * element, and "Rétablir le texte d'origine" renders it again.
 */

import {
  esc, tel, sourceLink, cpoaHtml, src, sourcesText, IDF_DEPTS, structure, extrasHtml, parseKeys, holder,
  sectorKind, unitLabel, loadData, SITE,
} from "./common.js";
import { LOAD_ERROR, showError, initPage, storageGet, storageSet } from "./page.js";

const $ = (sel) => document.querySelector(sel);
let data = null;

// The note proposed by its placeholder, inserted by the right arrow key in
// the empty note: the usual message in one key press.
const NOTE_TEXT = "Veuillez prendre rendez-vous dès que possible dans ce CMP, si possible en venant avec vos comptes rendus.";
// Whether the last sheet had the CPOA, so a clinician who never prints it
// does not untick it on every sheet. Only this choice is stored, never the
// text of the sheet.
const CPOA_KEY = "psymap.print-cpoa";

/** Put the caret at the end of an element of the editable sheet (#doc):
 * the note is not focusable by itself, only its editing host is. */
function caretAtEnd(el) {
  $("#doc").focus();
  const r = document.createRange();
  r.selectNodeContents(el);
  r.collapse(false);
  const sel = getSelection();
  sel.removeAllRanges();
  sel.addRange(r);
}

/** Keys of the URL fragment. */
const hashKeys = () => {
  const m = location.hash.match(/^#s=(.*)$/);
  return m ? decodeURIComponent(m[1]).split(",").filter(Boolean) : [];
};

/** One structure as printed: name, site, address, phones, fax, emails, note,
 * sector (or category of a unit), source. */
function itemHtml({ key, code, i }) {
  const s = holder(data, code);
  const x = structure(s, i);
  const unit = code.startsWith("U");
  const where = unit
    ? `${esc(unitLabel(s))}.`
    : `Secteur ${esc(code)} (${sectorKind(code) === "c" ? "enfants et adolescents" : "adultes"}).${s.att ? ` ${esc(s.att)}.` : ""}`;
  return `<section class="item">
    <button type="button" class="icon-btn noprint" contenteditable="false" data-remove="${esc(key)}" aria-label="Retirer" title="Retirer de la page">×</button>
    <h2>${esc(x.name)}</h2>
    ${x.site ? `<p class="site">Site : ${esc(x.site)}</p>` : ""}
    ${x.addr ? `<p class="addr">${esc(x.addr)}</p>` : ""}
    ${x.phones.length ? `<p class="phones">${x.phones.map(tel).join(" ")}</p>` : ""}
    ${extrasHtml(x) ? `<p class="extras">${extrasHtml(x)}</p>` : ""}
    <p class="small">${where}</p>
    <p class="noprint" contenteditable="false">${sourceLink(data, src(s), s.page, unit ? "Page du guide" : "Fiche secteur")}</p>
  </section>`;
}

/** CPOA block, on its own so toggling it keeps the edits elsewhere. */
const renderCpoa = () => {
  // The CPOA is Parisian: a sheet with a structure outside Île-de-France
  // also gets the "call the 15" line (zone "fr", see common.js cpoaHtml).
  const outside = parseKeys(data, hashKeys()).some((it) => !IDF_DEPTS.has(holder(data, it.code).d));
  $("#cpoa").innerHTML = $("#with-cpoa").checked ? cpoaHtml({ ...data, zone: outside ? "fr" : "idf" }, "Urgences psychiatriques.") : "";
};

/** The whole sheet from the fragment, dropping every edit. */
function render() {
  const items = parseKeys(data, hashKeys());
  $("#note").innerHTML = "";
  $("#title").textContent = items.length > 1 ? "Coordonnées de vos lieux de soins" : "Coordonnées de votre lieu de soins";
  $("#items").innerHTML = items.length
    ? items.map(itemHtml).join("")
    : `<p class="warn noprint" contenteditable="false">Aucune structure sélectionnée : retournez à la recherche et cliquez sur l'icône imprimante d'une structure.</p>`;
  renderCpoa();
  const sources = sourcesText(data, items.map((it) => src(holder(data, it.code))));
  $("#foot").textContent = `${sources ? `Source : ${sources}. ` : ""}Imprimé le ${new Date().toLocaleDateString("fr-FR")} avec psymap (${SITE}).`;
}

// An emptied note may keep a stray <br>: clear it so its placeholder (CSS
// #note:empty) comes back and it takes no room on paper. Input events fire
// on the editing host (#doc), not on the note itself.
$("#doc").addEventListener("input", () => {
  const n = $("#note");
  if (!n.textContent.trim() && n.innerHTML) n.innerHTML = "";
});
$("#doc").addEventListener("keydown", (e) => {
  const n = $("#note");
  if (e.key !== "ArrowRight" || n.textContent.trim() || !n.contains(getSelection().anchorNode)) return;
  e.preventDefault();
  n.textContent = NOTE_TEXT;
  caretAtEnd(n);
});
$("#with-cpoa").checked = storageGet("localStorage", CPOA_KEY) !== "0";
$("#with-cpoa").addEventListener("change", () => {
  storageSet("localStorage", CPOA_KEY, $("#with-cpoa").checked ? null : "0");
  renderCpoa();
});
$("#print").addEventListener("click", () => window.print());
$("#reset").addEventListener("click", render);
// Removing a structure drops its block only, so the other edits stay, and
// updates the fragment with replaceState, which fires no hashchange (a
// reload then shows the remaining structures).
document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-remove]");
  if (!b) return;
  const keys = hashKeys().filter((k) => k !== b.dataset.remove);
  history.replaceState(null, "", "#s=" + encodeURIComponent(keys.join(",")));
  b.closest(".item").remove();
});
// A fragment edited by hand: another set of structures, rendered anew.
window.addEventListener("hashchange", render);

// A reload would lose the edits of this page (never stored), say so.
initPage({ updateNote: "Recharger efface les modifications faites sur cette page." });

loadData()
  .then((d) => {
    data = d;
    render();
    caretAtEnd($("#note"));
  })
  .catch((err) => {
    console.error(err);
    showError(LOAD_ERROR);
  });
