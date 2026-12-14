/* Debug mode: `?debug=1` (e.g. https://psymap.olicorne.org/?debug=1#q=...)
   loads the eruda on-screen console, handy on a phone.

   Without the flag this returns at once, so users never download a debug
   console; real failures still reach everyone through the red banners
   (error-banner.js). eruda is vendored same-origin (vendor/eruda/, see
   VERSION there) so no third-party script is pulled, and this loader is a
   file rather than an inline script so the CSP needs no 'unsafe-inline'
   for scripts. Sets window.psymapDebug = true, read by common.js
   (debugMode) so "Copier les journaux" includes the searched address only
   in this mode.

   A CLASSIC script in the <head> of every page. The eruda path is resolved
   against this file's own URL, so status/index.html (which loads
   ../debug.js) finds it too. Adapted from cim's web/debug.js.
   Written by Claude Code (Opus 5.5). */
(function (g) {
  "use strict";
  try {
    if (new URLSearchParams(g.location.search).get("debug") !== "1") return;
  } catch (e) { return; }
  g.psymapDebug = true;
  var here = (g.document.currentScript && g.document.currentScript.src) || g.location.href;
  var s = g.document.createElement("script");
  s.src = new URL("vendor/eruda/eruda.js", here).href;
  s.onload = function () {
    if (g.eruda) g.eruda.init();
  };
  g.document.head.appendChild(s);
})(globalThis);
