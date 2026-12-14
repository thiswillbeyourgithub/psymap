/* Red, dismissible error banners stacked at the top of the page.

   A failure is shown to the user as an explicit red banner (the real message
   and, for an uncaught error, the file it came from), never only in the
   console nobody opens. Several errors stack as separate banners; an
   identical one bumps a "(×N)" counter instead of piling up, and a cap keeps
   a storm of distinct errors from burying the page. Each banner has a × to
   dismiss it. The text is set with textContent, so a message is plain text
   (no HTML).

   A CLASSIC script loaded in the <head> of every page, before the modules,
   so it also catches a module that fails to load. Covers uncaught errors,
   unhandled promise rejections and failed <script>/<link> loads. An element
   marked data-optional (site-config.js, the umami tracker, often blocked by
   an ad blocker) is left alone: the page works without it.

   Exposes window.showErrorBanner(message) so app code can surface a caught
   error the same way (common.js showError wraps it), and
   window.showBanner(message, {kind: "info", action: {label, run}}) for a
   neutral notice with a button, e.g. the "new version" offer of common.js
   watchForUpdates.

   Adapted from catatogif's site/js/error-banner.js (itself from
   justelesdocs), French only. Written by Claude Code (Opus 5.5). */
(function (g) {
  "use strict";
  var MAX_BANNERS = 6;
  // message -> { count, countEl }: a repeat bumps the counter, a dismiss frees it.
  var active = new Map();
  var container = null;

  function stack() {
    var doc = g.document;
    if (container) return container;
    if (!doc.body) return null;
    container = doc.createElement("div");
    container.id = "banners";
    doc.body.insertBefore(container, doc.body.firstChild);
    return container;
  }

  function showErrorBanner(message) {
    showBanner(message, {});
  }

  function showBanner(message, opts) {
    if (!message) return;
    message = String(message);
    var doc = g.document;
    var root = stack();
    if (!root) {
      // An error before <body> was parsed: show it as soon as the body exists.
      doc.addEventListener("DOMContentLoaded", function () { showBanner(message, opts); });
      return;
    }
    var existing = active.get(message);
    if (existing) {
      existing.count += 1;
      existing.countEl.textContent = " (×" + existing.count + ")";
      return;
    }
    if (active.size >= MAX_BANNERS) return;

    var banner = doc.createElement("div");
    var info = opts && opts.kind === "info";
    banner.className = info ? "error-banner info-banner" : "error-banner";
    banner.setAttribute("role", info ? "status" : "alert");
    var text = doc.createElement("span");
    text.textContent = message;
    var countEl = doc.createElement("span");
    var close = doc.createElement("button");
    close.type = "button";
    close.className = "banner-close";
    close.setAttribute("aria-label", "Fermer");
    close.textContent = "×";
    close.addEventListener("click", function () {
      root.removeChild(banner);
      active.delete(message);
    });
    banner.appendChild(text);
    banner.appendChild(countEl);
    if (opts && opts.action) {
      var act = doc.createElement("button");
      act.type = "button";
      act.className = "banner-action";
      act.textContent = opts.action.label;
      act.addEventListener("click", opts.action.run);
      banner.appendChild(act);
    }
    banner.appendChild(close);
    root.appendChild(banner);
    active.set(message, { count: 1, countEl: countEl });
  }

  // Uncaught script errors, plus failed <script>/<link> loads (capture phase,
  // since resource errors do not bubble).
  g.addEventListener("error", function (event) {
    var el = event.target;
    if (el && el !== g && el.tagName) {
      if (el.dataset && el.dataset.optional) return;
      if (el.tagName === "SCRIPT" || el.tagName === "LINK") {
        showErrorBanner("Impossible de charger " + (el.src || el.href) + ". Rechargez la page.");
      }
      return;
    }
    // "Script error." without a file is an opaque cross-origin error: nothing to show.
    if (!event.filename && event.message === "Script error.") return;
    var where = event.filename
      ? " (" + event.filename.split("/").pop() + ":" + (event.lineno || 0) + ")"
      : "";
    showErrorBanner("Erreur : " + (event.message || event.error) + where);
  }, true);

  // Promise rejections nothing caught (a failed fetch that was not awaited, say).
  g.addEventListener("unhandledrejection", function (event) {
    var reason = event.reason;
    showErrorBanner("Erreur : " + ((reason && (reason.message || String(reason))) || reason));
  });

  g.showErrorBanner = showErrorBanner;
  g.showBanner = showBanner;
})(globalThis);
