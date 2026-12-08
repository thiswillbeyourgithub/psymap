/*
 * psymap print page: the structures picked on the search page (app.js), a
 * free text for the patient ("vous avez rendez-vous le ... dans ce CMP
 * sectorisé") and a button that opens the browser's print dialog.
 *
 * The structures come from the URL fragment, "#s=75G16:1,75I07:0,U12:0" (see
 * common.js structureKey and holder), and are read back from data.jsonl, so the page can
 * be reloaded or bookmarked. The free text stays in the page only: it may
 * contain the patient's name, so it is never stored nor put in the URL.
 */

import {
  esc, tel, pdfLink, cpoaHtml, structure, extrasHtml, parseKeys, holder, sectorKind, unitLabel,
  loadData, LOAD_ERROR, injectAnalytics, showVersion, SITE,
} from "./common.js";

const $ = (sel) => document.querySelector(sel);
let data = null;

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
    <button type="button" class="icon-btn noprint" data-remove="${esc(key)}" aria-label="Retirer" title="Retirer de la page">×</button>
    <h2>${esc(x.name)}</h2>
    ${x.site ? `<p class="site">Site : ${esc(x.site)}</p>` : ""}
    ${x.addr ? `<p class="addr">${esc(x.addr)}</p>` : ""}
    ${x.phones.length ? `<p class="phones">${x.phones.map(tel).join(" ")}</p>` : ""}
    ${extrasHtml(x) ? `<p class="extras">${extrasHtml(x)}</p>` : ""}
    <p class="small">${where}</p>
    <p class="noprint">${pdfLink(data, s.d, s.page, unit ? "Page du guide" : "Fiche secteur")}</p>
  </section>`;
}

function render() {
  const items = parseKeys(data, hashKeys());
  $("#title").textContent = items.length > 1 ? "Coordonnées de vos lieux de soins" : "Coordonnées de votre lieu de soins";
  $("#items").innerHTML = items.length
    ? items.map(itemHtml).join("")
    : `<p class="warn noprint">Aucune structure sélectionnée : retournez à la recherche et cliquez sur l'icône imprimante d'une structure.</p>`;
  $("#cpoa").innerHTML = $("#with-cpoa").checked ? cpoaHtml(data, "Urgences psychiatriques.") : "";
  const guides = [...new Set(items.map((it) => holder(data, it.code).d))].map((d) => `${data.guides[d].title} ${data.guides[d].edition}`);
  $("#foot").textContent = `Source : guide${guides.length > 1 ? "s" : ""} santé mentale du Psycom${guides.length ? ` (${guides.join(", ")})` : ""}. Imprimé le ${new Date().toLocaleDateString("fr-FR")} avec psymap (${SITE}).`;
}

/** Mirror the textarea into the div that is printed instead of it. */
const syncNote = () => {
  $("#note-print").textContent = $("#note").value;
};

$("#note").addEventListener("input", syncNote);
$("#with-cpoa").addEventListener("change", render);
$("#print").addEventListener("click", () => {
  syncNote();
  window.print();
});
// Removing a structure rewrites the fragment, which re-renders.
document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-remove]");
  if (!b) return;
  const keys = hashKeys().filter((k) => k !== b.dataset.remove);
  location.hash = "s=" + encodeURIComponent(keys.join(","));
});
window.addEventListener("hashchange", render);
// Ctrl+P works too, not only the button.
window.addEventListener("beforeprint", syncNote);

injectAnalytics();
showVersion();

loadData()
  .then((d) => {
    data = d;
    render();
    $("#note").focus();
  })
  .catch(() => {
    $("#items").innerHTML = `<p class="warn">${LOAD_ERROR}</p>`;
  });
