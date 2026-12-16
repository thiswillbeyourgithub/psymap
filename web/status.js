/*
 * psymap status page (status/index.html): the roadmap of the data. Gauges of
 * the totals (departments, communes, sectors with a CMP), then for each
 * department its reliability tier (computed at build time by
 * parser/coverage.py and stored in the "coverage" meta field), then every
 * discrepancy found between or inside the sources (parser/issues.py), then
 * the official communes no source has.
 *
 * Nothing here knows the rules: tiers, their legends and the headings of the
 * issue kinds all come from the data files, so this page cannot drift from
 * the build. It loads france.jsonl too (about 6 MB, cached by the browser):
 * the status of every department needs all of them.
 *
 * Written with Claude Code.
 */

import { esc, issueText, tierBadge, loadData, mergeData, LOAD_ERROR, showError, initPage } from "./common.js";

/**
 * One gauge: a label, "n / total (pct %)" and a bar filled to n / total.
 * The bar is a plain div (not <meter>, whose look differs per browser and
 * barely takes CSS); role="meter" and its aria values give screen readers
 * the same numbers.
 * @param {string} label what is counted, e.g. "Communes couvertes"
 * @param {number} n how many have it, e.g. 34749
 * @param {number} total how many there are, e.g. 34788
 * @param {string} about one line on what "having it" means
 * @returns {string} HTML
 */
function gaugeHtml(label, n, total, about) {
  // Floor, not round: 34749 / 34788 must not read "100 %" while 39
  // communes are missing.
  const pct = total ? Math.floor((100 * n) / total) : 0;
  const fmt = (x) => x.toLocaleString("fr-FR");
  return `<div class="gauge">
    <div class="gauge-head"><span>${esc(label)}</span><b>${fmt(n)} / ${fmt(total)} (${pct} %)</b></div>
    <div class="gauge-bar" role="meter" aria-label="${esc(label)}" aria-valuemin="0" aria-valuemax="${total}" aria-valuenow="${n}"><span style="width: ${pct}%"></span></div>
    <p class="small">${esc(about)}</p>
  </div>`;
}

/**
 * The gauges at the top of the page: totals over every department of
 * data.coverage (parser/coverage.py dept_coverage), e.g. for the full data
 * 96 departments, 34788 official communes, 1115 sectors.
 * @param {[string, object][]} depts entries of data.coverage
 * @returns {string} HTML
 */
function gaugesHtml(depts) {
  const sum = (f) => depts.reduce((s, [, c]) => s + f(c), 0);
  const count = (f) => depts.filter(([, c]) => f(c)).length;
  const communes = sum((c) => c.communes);
  return `<div class="gauges">
    ${gaugeHtml("Départements couverts", count((c) => c.tier !== "absent"), depts.length, "Au moins une source donne le secteur de leurs communes.")}
    ${gaugeHtml("Départements vérifiés", count((c) => c.tier === "ok"), depts.length, "Source officielle récente, CMP de chaque secteur.")}
    ${gaugeHtml("Communes couvertes", sum((c) => c.communes - c.missing.length), communes, "Communes officielles dont une source donne le secteur.")}
    ${gaugeHtml("Communes dans un département vérifié", sum((c) => (c.tier === "ok" ? c.communes : 0)), communes, "Le résultat de la recherche y est le plus sûr.")}
    ${gaugeHtml("Secteurs avec CMP", sum((c) => c.cmp), sum((c) => c.sectors), "Ailleurs, seul l'établissement désigné est connu.")}
  </div>`;
}

/**
 * Summary of the tiers: how many departments each, as list items with their
 * legend.
 * @param {object} data merged data
 * @param {[string, object][]} depts entries of data.coverage
 * @returns {string} HTML
 */
function tiersHtml(data, depts) {
  const items = Object.entries(data.tiers ?? {}).map(([tier, [, about]]) => {
    const n = depts.filter(([, c]) => c.tier === tier).length;
    return `<li>${tierBadge(data, tier)} <b>${n}</b> département(s) : ${esc(about)}</li>`;
  });
  return `<ul>${items.join("")}</ul>`;
}

/**
 * Table of the departments, best tier first (data.tiers is ordered from
 * best to worst, parser/coverage.py TIERS) so the reliable departments are
 * read first, then by code; each row carries the anchor "#d-<code>" that the
 * commune cards link to (tierHtml).
 * @param {object} data merged data
 * @param {[string, object][]} depts entries of data.coverage
 * @returns {string} HTML
 */
function deptTableHtml(data, depts) {
  const order = Object.keys(data.tiers ?? {});
  const issues = {};
  for (const i of data.issues) issues[i.d] = (issues[i.d] ?? 0) + 1;
  const sorted = [...depts].sort(([a, x], [b, y]) => order.indexOf(x.tier) - order.indexOf(y.tier) || a.localeCompare(b));
  const rows = sorted.map(
    ([d, c]) => `<tr id="d-${esc(d)}">
      <td>${esc(d)}</td><td>${esc(c.name)}</td><td>${tierBadge(data, c.tier)}</td><td>${esc(c.why)}</td>
      <td class="num">${c.communes - c.missing.length} / ${c.communes}</td>
      <td class="num">${c.cmp} / ${c.sectors}</td>
      <td class="num">${issues[d] ? `<a href="#issues-${esc(d)}">${issues[d]}</a>` : "0"}</td>
    </tr>`,
  );
  return `<div class="scroll"><table>
    <thead><tr><th>Dépt</th><th>Nom</th><th>Fiabilité</th><th>Pourquoi</th><th>Communes couvertes</th><th>Secteurs avec CMP</th><th>Incohérences</th></tr></thead>
    <tbody>${rows.join("")}</tbody></table></div>`;
}

/**
 * The issues, grouped by kind (headings of data.kinds) then department,
 * each with its sources.
 * @param {object} data merged data
 * @returns {string} HTML
 */
function issuesSectionHtml(data) {
  if (!data.issues.length) return "<p>Aucune incohérence trouvée.</p>";
  const names = new Map(data.communes.map((c) => [c.insee, c.name]));
  const seen = new Set();
  const groups = Object.entries(data.kinds ?? {}).map(([kind, label]) => {
    const list = data.issues.filter((i) => i.kind === kind);
    if (!list.length) return "";
    const items = list.map((i) => {
      // The first issue of a department carries the anchor of its count in
      // the table.
      const id = seen.has(i.d) ? "" : ` id="issues-${esc(i.d)}"`;
      seen.add(i.d);
      const where = [...(i.insee ?? []).map((n) => names.get(n) ?? n), ...(i.codes ?? [])].join(", ");
      return `<li${id}><b>${esc(data.coverage?.[i.d]?.name ?? i.d)} (${esc(i.d)})</b>, ${esc(where)} : ${issueText(data, i)}</li>`;
    });
    return `<details open><summary>${esc(label)} (${list.length})</summary><ul>${items.join("")}</ul></details>`;
  });
  return groups.join("");
}

/**
 * The official communes absent from every source, by department.
 * @param {[string, object][]} depts entries of data.coverage
 * @returns {string} HTML
 */
function missingHtml(depts) {
  const rows = depts.filter(([, c]) => c.missing.length);
  if (!rows.length) return "<p>Toutes les communes officielles sont dans une source.</p>";
  const items = rows.map(([d, c]) => `<li><b>${esc(c.name)} (${esc(d)})</b> : ${c.missing.map(([insee, name]) => `${esc(name)} (${esc(insee)})`).join(", ")}</li>`);
  const n = rows.reduce((sum, [, c]) => sum + c.missing.length, 0);
  return `<p>${n} commune(s) de la liste officielle (geo.api.gouv.fr) qu'aucune source ne cite : l'application dit que la commune est absente des sources.</p><ul>${items.join("")}</ul>`;
}

/**
 * The whole status page.
 * @param {object} data data.jsonl merged with france.jsonl
 * @returns {string} HTML
 */
export function statusHtml(data) {
  const depts = Object.entries(data.coverage ?? {});
  return `<p class="small">Données construites le ${esc(data.generated)}.</p>
    <h2>En chiffres</h2>${gaugesHtml(depts)}
    <h2>Fiabilité par département</h2>${tiersHtml(data, depts)}
    <p class="small">Les départements et régions d'outre-mer ne sont couverts par aucune source (la carte ANAP ne couvre que la métropole).</p>
    ${deptTableHtml(data, depts)}
    <h2>Incohérences des sources</h2>
    <p>Chacune est aussi affichée avec les résultats de la recherche, sur la fiche de la commune ou du secteur concerné.</p>
    ${issuesSectionHtml(data)}
    <h2>Communes absentes des sources</h2>${missingHtml(depts)}`;
}

// Browser only: the node tests import statusHtml without a document.
if (globalThis.document) {
  initPage({ serviceWorker: false });
  const out = document.getElementById("status");
  Promise.all([loadData("../data.jsonl"), loadData("../france.jsonl")]).then(
    ([base, extra]) => {
      out.innerHTML = statusHtml(mergeData(base, extra));
      // The anchor (#d-92 from a commune card) exists only now.
      if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
    },
    (err) => {
      console.error(err);
      out.innerHTML = "";
      showError(LOAD_ERROR);
    },
  );
}
