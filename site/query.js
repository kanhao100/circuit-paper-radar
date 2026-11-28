/* Search query language of the list page (also documented for AI agents in llms.txt).
   Plain words: every word must appear somewhere in title, authors, venue, tags as named on the site in Chinese (and the
   abstract when that is switched on); TAG= AREA= TIER= also take the English names.
   Advanced: Web of Science field tags (TS= TI= AB= AU= SO= PY= DO=), Scopus functions (TITLE-ABS-KEY() TITLE() ABS()
   AUTHOR() SRCTITLE() PUBYEAR >), this site's AREA= TAG= TIER=, AND / OR / NOT, NEAR/n, parentheses, "phrases",
   wildcards * ? $. Precedence as in Web of Science: NEAR, then NOT, then AND, then OR.
   Matching: text is lowercased and punctuation becomes spaces (so compute-in-memory = "compute in memory");
   a plain word matches inside words (accel finds accelerator); Latin words of 1-3 letters match whole words, plural s
   allowed (AI, NPU/NPUs, GPU/GPUs); Chinese always matches inside text. Operators AND/OR/NOT in any case, NEAR only in
   capitals or as near/n. Full-width （）＝：from Chinese input methods are accepted. */
"use strict";
const Query = (() => {
  const FIELDS = {
    TS: "ts", TOPIC: "ts", "TITLE-ABS-KEY": "ts", "TITLE-ABS": "tiab", TIAB: "tiab", ALL: "all",
    TI: "ti", TITLE: "ti", AB: "ab", ABS: "ab", ABSTRACT: "ab",
    AU: "au", AUTHOR: "au", AUTH: "au", SO: "so", SRCTITLE: "so", SOURCE: "so", VENUE: "so",
    PY: "py", PUBYEAR: "py", YEAR: "py", DO: "do", DOI: "do",
    AREA: "area", TAG: "tag", KEY: "tag", TIER: "tier",
  };
  const AB_FIELDS = new Set(["ab", "tiab", "ts"]);
  const norm = s => String(s ?? "").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim();
  const normQ = s => String(s ?? "").toLowerCase().replace(/[^\p{L}\p{N}*?$]+/gu, " ").trim();
  class QueryError extends Error {}
  const fail = (key, v) => { throw new QueryError(typeof t === "function" ? t(key, v) : key); };

  function tokenize(q) {
    q = q.replace(/（/g, "(").replace(/）/g, ")").replace(/＝/g, "=").replace(/：/g, ":").replace(/[‘’＂]/g, '"');
    const toks = [];
    let i = 0;
    while (i < q.length) {
      const c = q[i], rest = q.slice(i);
      if (/\s/.test(c)) { i++; continue; }
      if (c === "(" || c === ")") { toks.push({ type: c, val: c }); i++; continue; }
      if (c === '"' || c === "“" || c === "”") {
        const close = q.slice(i + 1).search(/["“”]/);
        if (close < 0) fail("引号没有配对");
        toks.push({ type: "phrase", val: q.slice(i + 1, i + 1 + close) });
        i += close + 2; continue;
      }
      // PY=2020-2024, PY=2023, PUBYEAR > 2022, PUBYEAR AFT 2022 …
      let m = rest.match(/^(PUBYEAR|PY|YEAR)\s*(>=|<=|>|<|=|:|AFT\b|BEF\b|IS\b)\s*(\d{4})(?:\s*-\s*(\d{4}))?(?![\w-])/i);
      if (m) {
        const op = m[2].toUpperCase(), y = +m[3];
        let lo = y, hi = m[4] ? +m[4] : y;
        if (op === ">" || op === "AFT") { lo = y + 1; hi = Infinity; }
        else if (op === ">=") { lo = y; hi = Infinity; }
        else if (op === "<" || op === "BEF") { lo = -Infinity; hi = y - 1; }
        else if (op === "<=") { lo = -Infinity; hi = y; }
        toks.push({ type: "year", lo, hi });
        i += m[0].length; continue;
      }
      // field tags: TS=  TI:  and Scopus style TITLE-ABS-KEY(
      m = rest.match(/^([A-Za-z][A-Za-z-]*)\s*[=:]/) || rest.match(/^([A-Za-z][A-Za-z-]*)(?=\s*\()/);
      if (m && FIELDS[m[1].toUpperCase()]) { toks.push({ type: "field", val: FIELDS[m[1].toUpperCase()] }); i += m[0].length; continue; }
      const w = rest.match(/^[^\s()"“”]+/)[0], W = w.toUpperCase();
      if (W === "AND" || W === "SAME" || W === "&&") toks.push({ type: "and" });
      else if (W === "OR" || W === "||") toks.push({ type: "or" });
      else if (W === "NOT") toks.push({ type: "not" });
      else if (w === "NEAR" || /^(NEAR|W|PRE)\/\d+$/.test(W)) toks.push({ type: "near", n: W.includes("/") ? +W.split("/")[1] : 15 });
      else if (w.length > 1 && w[0] === "-") { toks.push({ type: "not" }); toks.push({ type: "word", val: w.slice(1) }); }
      else toks.push({ type: "word", val: w });
      i += w.length;
    }
    return toks;
  }

  function wildRe(q, whole) {
    const body = q.replace(/\*/g, "\\S*").replace(/\?/g, "\\S").replace(/\$/g, "\\S?");
    return whole ? new RegExp("^" + body + "$") : new RegExp("(?:^| )" + body + "(?= |$)");
  }
  function makeTest(kind, q) {
    if (kind === "wild") { const re = wildRe(q, false); return s => re.test(s); }
    if (kind === "phrase") return s => (" " + s).includes(" " + q);
    if (q.length <= 3 && /^[a-z0-9]+$/.test(q)) { const re = new RegExp("(?:^| )" + q + "s?(?= |$)"); return s => re.test(s); }   // AI, NPU(s), GPU(s)
    return s => s.includes(q);
  }
  function term(f, tk) {
    if (f === "py") {
      const m = String(tk.val).match(/^(\d{4})(?:-(\d{4}))?$/);
      if (!m) fail("年份写法不对，例如 PY=2020-2024");
      return { op: "year", lo: +m[1], hi: +(m[2] || m[1]) };
    }
    const q = normQ(tk.val);
    if (!q) return { op: "true" };
    const kind = tk.type === "phrase" ? "phrase" : /[*?$]/.test(q) ? "wild" : "word";
    return { op: "term", f, kind, q, test: makeTest(kind, q) };
  }

  function parse(q) {
    const toks = tokenize(q);
    let p = 0;
    const peek = () => toks[p], next = () => toks[p++];
    const starts = tk => tk && ["word", "phrase", "(", "field", "year"].includes(tk.type);
    function orE(f) { let n = andE(f); while (peek() && peek().type === "or") { next(); n = { op: "or", a: n, b: andE(f) }; } return n; }
    function andE(f) {
      let n = notE(f);
      for (;;) {
        const tk = peek();
        if (tk && tk.type === "and") { next(); n = { op: "and", a: n, b: notE(f) }; }
        else if (starts(tk)) n = { op: "and", a: n, b: notE(f) };       // words side by side: AND
        else return n;
      }
    }
    function notE(f) {
      let n = nearE(f);
      while (peek() && peek().type === "not") { next(); n = { op: "and", a: n, b: { op: "not", a: nearE(f) } }; }
      return n;
    }
    function nearE(f) {
      let n = unary(f);
      while (peek() && peek().type === "near") {
        const k = next().n, b = unary(f);
        if (n.op !== "term" || b.op !== "term") fail("NEAR 两边只能各是一个词");
        n = { op: "near", n: k, a: n, b };
      }
      return n;
    }
    function unary(f) {
      if (peek() && peek().type === "not") { next(); return { op: "not", a: unary(f) }; }
      return primary(f);
    }
    function primary(f) {
      const tk = next();
      if (!tk) fail("检索式不完整，后面缺少检索词");
      if (tk.type === "(") {
        const n = orE(f);
        if (!peek() || peek().type !== ")") fail("括号没有配对");
        next(); return n;
      }
      if (tk.type === "field") return primary(tk.val);
      if (tk.type === "year") return { op: "year", lo: tk.lo, hi: tk.hi };
      if (tk.type === "word" || tk.type === "phrase") return term(f, tk);
      if (tk.type === ")") fail("括号没有配对");
      fail("AND、OR、NOT、NEAR 前后都要有检索词");
    }
    if (!toks.length) return { op: "true" };
    const n = orE("all");
    if (p < toks.length) fail(toks[p].type === ")" ? "括号没有配对" : "AND、OR、NOT、NEAR 前后都要有检索词");
    return n;
  }

  /* get(rec, field) returns the normalized text of a field ("py": the year as a number, "so_short": the venue short
     name, "tier_code": S/A/B/C/D/E/O). shorts: Set of normalized venue short names, so SO=TC means TC, not TCAD. */
  function compile(q, get, shorts) {
    const ast = parse(q);
    let needsAb = false, advanced = /[=:()"“”*?$]|\b(AND|OR|NOT|NEAR)\b/i.test(q);
    (function walk(n) { if (n.op === "term" && AB_FIELDS.has(n.f)) needsAb = true; if (n.a) walk(n.a); if (n.b) walk(n.b); })(ast);
    function ev(n) {
      switch (n.op) {
        case "true": return () => true;
        case "and": { const A = ev(n.a), B = ev(n.b); return r => A(r) && B(r); }
        case "or": { const A = ev(n.a), B = ev(n.b); return r => A(r) || B(r); }
        case "not": { const A = ev(n.a); return r => !A(r); }
        case "year": return r => { const y = get(r, "py"); return y >= n.lo && y <= n.hi; };
        case "term": {
          const f = n.f, tst = n.test;
          if (f === "so" && n.kind !== "wild" && shorts && shorts.has(n.q)) return r => get(r, "so_short") === n.q;
          if (f === "tier" && /^[sabcdeo]$/.test(n.q)) return r => get(r, "tier_code") === n.q;
          return r => tst(get(r, f));
        }
        case "near": {
          // each side may be several words (a phrase, or compute-in-memory); NEAR/n = at most n words between them
          const f = n.a.f, gap = n.n;
          const one = w => /[*?$]/.test(w) ? (re => x => re.test(x))(wildRe(w, true)) : w.length <= 3 && /^[a-z0-9]+$/.test(w) ? x => x === w || x === w + "s" : x => x.includes(w);
          const seq = x => { const parts = x.q.split(" ").map(one); return ws => { const at = []; for (let i = 0; i + parts.length <= ws.length; i++) if (parts.every((m, k) => m(ws[i + k]))) at.push(i); return { at, len: parts.length }; }; };
          const A = seq(n.a), B = seq(n.b);
          // quick check first: the literal part of every word must occur somewhere, else skip the word-by-word pass
          const lit = [n.a, n.b].flatMap(x => x.q.split(" ")).map(w => w.split(/[*?$]/)[0]).filter(Boolean);
          return r => {
            const s = get(r, f);
            if (!lit.every(x => s.includes(x))) return false;
            const ws = s.split(" "), a = A(ws), b = B(ws);
            return a.at.some(i => b.at.some(j => j >= i + a.len ? j - (i + a.len) <= gap : i >= j + b.len ? i - (j + b.len) <= gap : false));
          };
        }
      }
      return () => true;
    }
    // the positive terms (not under NOT) of text fields, as regexes on the original text: `mark` (all of them, global)
    // highlights titles and abstracts, `terms` (one per term) scores relevance. Same rules as the search: words of
    // 1-3 Latin letters whole (plural s allowed), longer words also inside words, wildcards inside one word.
    const MARK_FIELDS = new Set(["all", "ts", "ti", "tiab", "ab"]);
    const parts = [];
    (function walk(n, neg) {
      if (!n) return;
      if (n.op === "not") { walk(n.a, !neg); return; }
      if (n.op === "term") { if (!neg && MARK_FIELDS.has(n.f)) parts.push(n); return; }
      walk(n.a, neg); walk(n.b, neg);
    })(ast, false);
    const L = "[\\p{L}\\p{N}]";
    const word = w => {
      const body = w.replace(/\*/g, L + "*").replace(/\?/g, L).replace(/\$/g, L + "?");
      if (/[*?$]/.test(w)) return `(?<!${L})${body}(?!${L})`;
      if (w.length <= 3 && /^[a-z0-9]+$/.test(w)) return `(?<!${L})${body}s?(?!${L})`;
      return body;
    };
    const src = n => n.q.split(" ").filter(Boolean).map(word).join("[^\\p{L}\\p{N}]+");
    const srcs = parts.map(src).filter(Boolean);
    const mark = srcs.length ? new RegExp(srcs.join("|"), "giu") : null;
    const terms = srcs.map(x => new RegExp(x, "iu"));
    return { test: ev(ast), needsAb, advanced, mark, terms };
  }
  return { norm, compile, QueryError };
})();
