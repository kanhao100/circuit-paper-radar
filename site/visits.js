/* Visit counting with GoatCounter (https://www.goatcounter.com). This sends the request itself instead of loading
   GoatCounter's count.js, because that script also sends the whole query string of the address, and on the list page
   the query string holds the reader's search words. Only what is listed in send() leaves the browser.
   To stop counting, empty ENDPOINT. */
"use strict";
(() => {
  const ENDPOINT = "https://paper-radar.goatcounter.com/count";
  const HOST = "kanhao100.github.io";          // only the public site counts: not local previews, not forks
  if (!ENDPOINT || location.hostname !== HOST || window.top !== window || navigator.webdriver) return;

  // the address of a page without anything after "?" or "#"
  const bare = url => { try { const u = new URL(url); return /^https?:$/.test(u.protocol) ? u.origin + u.pathname : ""; } catch (e) { return ""; } };

  function send(fields) {
    const q = new URLSearchParams(Object.assign(fields, { rnd: Math.random().toString(36).slice(2, 7) }));
    // no cookies, and no Referer header (it could carry the address of this page)
    fetch(`${ENDPOINT}?${q}`, { mode: "no-cors", credentials: "omit", referrerPolicy: "no-referrer", keepalive: true, cache: "no-store" })
      .catch(() => { /* blocked or offline: the page works the same */ });
  }

  // one page view: the path and the page the reader came from, both without query strings
  const view = () => {
    const f = { p: location.pathname };
    const from = bare(document.referrer);
    if (from) f.r = from;
    send(f);
  };
  if (document.visibilityState === "visible") view();
  else {
    const later = () => {
      if (document.visibilityState !== "visible") return;
      document.removeEventListener("visibilitychange", later);
      view();
    };
    document.addEventListener("visibilitychange", later);
  }
})();
