/*
 * Day / night theme, shared by every page of psymap (index.html, print.html).
 *
 * The palette is the purple one of olicorne.org (see style.css), which holds the
 * night tokens in `:root` and the day tokens in `:root[data-theme="light"]`.
 * This script only decides which one applies and wires the sun / moon button.
 *
 * Decision: the visitor's last click (stored in localStorage) wins; with no
 * stored choice the system preference (prefers-color-scheme) is followed.
 * The neurarium project ignores the system preference and always starts dark, but psymap
 * is mostly used on phones in clinics where a dark page in daylight is hard
 * to read, so following the phone setting is the better default here.
 *
 * It is a classic (non-module) script loaded synchronously in <head>, so the
 * attribute is set before the first paint: a module would run after it and
 * the page would flash in the wrong theme.
 */
(function () {
  var KEY = "psymap.theme";
  var root = document.documentElement;

  function stored() {
    // Storage can be disabled (private mode, strict settings): no choice.
    try {
      var v = localStorage.getItem(KEY);
      return v === "dark" || v === "light" ? v : null;
    } catch (e) {
      return null;
    }
  }

  function systemTheme() {
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }

  // <meta name="theme-color"> colors the browser bar, and the status bar of
  // the installed app (PWA). It follows the page background so the bar does
  // not stay purple over a dark page. The color is read from style.css
  // (--bg) rather than written here a second time: this script comes after
  // the stylesheet link, and the browser waits for that stylesheet before
  // running it, so the computed value is already there.
  var themeMeta = document.querySelector('meta[name="theme-color"]');

  function apply(theme) {
    root.setAttribute("data-theme", theme);
    var bg = getComputedStyle(root).getPropertyValue("--bg").trim();
    if (themeMeta && bg) themeMeta.setAttribute("content", bg);
  }

  apply(stored() || systemTheme());

  // Follow live system changes (automatic night mode) until the visitor
  // makes an explicit choice.
  if (window.matchMedia) {
    window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function () {
      if (!stored()) apply(systemTheme());
    });
  }

  // Any element with data-theme-toggle flips the theme (the button lives in
  // the page body, which does not exist yet when this script runs).
  document.addEventListener("click", function (e) {
    if (!e.target.closest || !e.target.closest("[data-theme-toggle]")) return;
    var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
    try {
      localStorage.setItem(KEY, next);
    } catch (err) {
      // Best effort: the choice still holds until the page is reloaded.
    }
    apply(next);
  });
})();
