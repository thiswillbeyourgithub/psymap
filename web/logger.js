/* Ring buffer of the console output, for the "Copier les journaux" button
   of the About dialog (app.js, formatted by common.js formatLogs).

   A CLASSIC script loaded first in the <head> of every page, so it records
   from the start: it wraps console.log/info/warn/error/debug (the original
   still runs) and also records uncaught errors and unhandled rejections.
   Only the last MAX entries are kept, each cut to MAX_LEN characters, in
   memory only: nothing is stored or sent. Shape of an entry:
     {t: "2026-12-14T10:00:00.000Z", level: "warn", text: "france.jsonl TypeError: ..."}

   Exposes window.psymapLogs (the ring of this page) and
   window.psymapMakeRing (the pure buffer, for the node tests, which import
   this file without a document and so get no console wrapping).
   Written by Claude Code (Opus 5.5). */
(function (g) {
  "use strict";
  var MAX = 300;
  var MAX_LEN = 2000;

  /** A buffer keeping the last `max` pushed items. */
  function makeRing(max) {
    var items = [];
    return {
      push: function (item) {
        items.push(item);
        if (items.length > max) items.splice(0, items.length - max);
      },
      entries: function () { return items.slice(); },
    };
  }
  g.psymapMakeRing = makeRing;
  if (!g.document) return;

  function show(v) {
    if (typeof v === "string") return v;
    if (v instanceof Error) return v.stack || String(v);
    try { return JSON.stringify(v); } catch (e) { return String(v); }
  }

  var ring = makeRing(MAX);
  function record(level, args) {
    try {
      var text = Array.prototype.map.call(args, show).join(" ");
      ring.push({ t: new Date().toISOString(), level: level, text: text.slice(0, MAX_LEN) });
    } catch (e) { /* never let logging break the page */ }
  }

  ["log", "info", "warn", "error", "debug"].forEach(function (level) {
    var orig = g.console[level];
    if (typeof orig !== "function") return;
    g.console[level] = function () {
      record(level, arguments);
      return orig.apply(g.console, arguments);
    };
  });
  g.addEventListener("error", function (event) {
    // Resource load failures have an element target and no message.
    if (event.target && event.target !== g && event.target.tagName) {
      record("error", ["failed to load " + (event.target.src || event.target.href)]);
    } else {
      record("error", ["uncaught " + (event.error || event.message) + " (" + event.filename + ":" + event.lineno + ")"]);
    }
  }, true);
  g.addEventListener("unhandledrejection", function (event) {
    record("error", ["unhandled rejection", event.reason]);
  });
  g.psymapLogs = ring;
})(globalThis);
