/* KeraBench metrics — the browser copy of kerallm-train/benchmarks/kerabench/metrics.py.
 * Same definitions, same edge cases, so a score taken here matches a score taken there.
 * Every metric is exercised by selfTest() on page load; the Bench panel shows the result.
 */
(function (global) {
  'use strict';

  var ML_START = 0x0d00, ML_END = 0x0d7f, EPS = 1e-6;

  function isLetter(ch) {
    return /[\p{L}]/u.test(ch);
  }
  function isMalayalamLetter(ch) {
    var cp = ch.codePointAt(0);
    return cp >= ML_START && cp <= ML_END && isLetter(ch);
  }
  function normalise(text) {
    return String(text || '')
      .normalize('NFC')
      .toLowerCase()
      .replace(/[^\p{L}\p{N}\s]/gu, ' ')
      .replace(/\s+/g, ' ')
      .trim();
  }
  function tokens(text) { return normalise(text).split(' ').filter(Boolean); }

  function exactMatch(pred, ref) {
    return normalise(pred) === normalise(ref) ? 1 : 0;
  }

  function tokenF1(pred, ref) {
    var p = tokens(pred), r = tokens(ref);
    if (!p.length || !r.length) return 0;
    var counts = {};
    r.forEach(function (t) { counts[t] = (counts[t] || 0) + 1; });
    var overlap = 0;
    p.forEach(function (t) { if (counts[t]) { overlap++; counts[t]--; } });
    if (!overlap) return 0;
    var precision = overlap / p.length, recall = overlap / r.length;
    return (2 * precision * recall) / (precision + recall);
  }

  function charNgrams(text, n) {
    var out = {};
    if (text.length < n) return out;
    for (var i = 0; i <= text.length - n; i++) {
      var g = text.slice(i, i + n);
      out[g] = (out[g] || 0) + 1;
    }
    return out;
  }

  function chrf(pred, ref, beta, maxN) {
    beta = beta || 2; maxN = maxN || 6;
    var p = normalise(pred).replace(/ /g, '');
    var r = normalise(ref).replace(/ /g, '');
    if (!p || !r) return 0;
    var scores = [];
    for (var n = 1; n <= maxN; n++) {
      var pg = charNgrams(p, n), rg = charNgrams(r, n);
      var pTotal = 0, rTotal = 0, overlap = 0;
      for (var g in pg) { pTotal += pg[g]; if (rg[g]) overlap += Math.min(pg[g], rg[g]); }
      for (var g2 in rg) rTotal += rg[g2];
      if (!pTotal || !rTotal) continue;
      var precision = overlap / (pTotal + EPS);
      var recall = overlap / (rTotal + EPS);
      if (precision + recall === 0) { scores.push(0); continue; }
      var b2 = beta * beta;
      scores.push(((1 + b2) * precision * recall) / (b2 * precision + recall));
    }
    return scores.length ? scores.reduce(function (a, b) { return a + b; }, 0) / scores.length : 0;
  }

  function bleu(pred, ref, maxN, smooth) {
    maxN = maxN || 4; smooth = smooth === undefined ? 0.1 : smooth;
    var p = tokens(pred), r = tokens(ref);
    if (!p.length || !r.length) return 0;
    var logSum = 0;
    for (var n = 1; n <= maxN; n++) {
      var pg = {}, rg = {}, pTotal = 0, overlap = 0;
      for (var i = 0; i <= p.length - n; i++) {
        var g = p.slice(i, i + n).join(' ');
        pg[g] = (pg[g] || 0) + 1; pTotal++;
      }
      for (var j = 0; j <= r.length - n; j++) {
        var g2 = r.slice(j, j + n).join(' ');
        rg[g2] = (rg[g2] || 0) + 1;
      }
      if (!pTotal) return 0;
      for (var k in pg) if (rg[k]) overlap += Math.min(pg[k], rg[k]);
      logSum += Math.log((overlap + smooth) / (pTotal + smooth));
    }
    var brevity = p.length >= r.length ? 1 : Math.exp(1 - r.length / p.length);
    return brevity * Math.exp(logSum / maxN);
  }

  function scriptPurity(text) {
    var letters = Array.from(String(text || '')).filter(isLetter);
    if (!letters.length) return 0;
    return letters.filter(isMalayalamLetter).length / letters.length;
  }

  function accuracy(pred, ref) {
    function head(s) {
      s = String(s || '').trim();
      var m = s.match(/^[\(\[]?([A-Da-d1-4])[\)\].:]?/);
      return m ? m[1].toUpperCase() : normalise(s).slice(0, 40);
    }
    return head(pred) === head(ref) ? 1 : 0;
  }

  var METRICS = {
    exact_match: exactMatch,
    token_f1: tokenF1,
    chrf: chrf,
    bleu: bleu,
    script_purity: scriptPurity,
    accuracy: accuracy
  };

  function score(pred, ref, metric) {
    var fn = METRICS[metric];
    if (!fn) throw new Error('unknown metric: ' + metric);
    return Math.round(fn(pred, ref) * 10000) / 10000;
  }

  function close(a, b, tol) { return Math.abs(a - b) <= (tol || 1e-6); }

  function selfTest() {
    var out = [];
    function check(name, ok) { out.push({ name: name, ok: !!ok }); }

    check('exact match identical', exactMatch('ഓണം', 'ഓണം') === 1);
    check('exact match differs', exactMatch('ഓണം', 'ദീപാവലി') === 0);
    check('token F1 identical', close(tokenF1('കേരളത്തിൽ മഴ പെയ്യുന്നു', 'കേരളത്തിൽ മഴ പെയ്യുന്നു'), 1));
    check('token F1 partial', (function () { var v = tokenF1('കേരളത്തിൽ മഴ', 'കേരളത്തിൽ മഴ പെയ്യുന്നു'); return v > 0 && v < 1; })());
    check('chrF identical', close(chrf('കേരളത്തിൽ മഴ', 'കേരളത്തിൽ മഴ'), 1));
    check('chrF partial', (function () { var v = chrf('കേരളത്തിൽ മഴ', 'കേരളത്തിൽ മഴ പെയ്യുന്നു'); return v > 0.3 && v < 1; })());
    check('bleu identical', close(bleu('മഴ പെയ്യുന്നു', 'മഴ പെയ്യുന്നു'), 1));
    check('bleu disjoint low', bleu('ആന വരുന്നു', 'പുലി പോകുന്നു') < 0.2);
    check('script purity Malayalam', close(scriptPurity('ഓണം'), 1));
    check('script purity Latin', scriptPurity('Onam') === 0);
    check('accuracy letter', accuracy('B', 'B) 42') === 1);
    check('accuracy wrong letter', accuracy('A', 'B) 42') === 0);
    return out;
  }

  global.KeraMetrics = {
    METRICS: METRICS, score: score, selfTest: selfTest,
    chrf: chrf, bleu: bleu, tokenF1: tokenF1, exactMatch: exactMatch,
    accuracy: accuracy, scriptPurity: scriptPurity, normalise: normalise
  };
})(window);
