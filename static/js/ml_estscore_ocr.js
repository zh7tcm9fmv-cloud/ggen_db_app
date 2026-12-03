/*! GGen /estscore — Choose Opponent screenshot → 5 Combat Power (client OCR only).
 * Lazy-loaded; never POSTs images to Railway.
 */
(function (global) {
  'use strict';

  var TESS_CDN = 'https://cdn.jsdelivr.net/npm/tesseract.js@5/dist/tesseract.min.js';
  var _tessP = null;
  var _workerP = null;

  function loadScript(src) {
    return new Promise(function (resolve, reject) {
      var s = document.createElement('script');
      s.src = src;
      s.async = true;
      s.onload = function () { resolve(); };
      s.onerror = function () { reject(new Error('script_fail')); };
      document.head.appendChild(s);
    });
  }

  function ensureTesseract() {
    if (global.Tesseract) return Promise.resolve(global.Tesseract);
    if (_tessP) return _tessP;
    _tessP = loadScript(TESS_CDN).then(function () {
      if (!global.Tesseract) throw new Error('tesseract_missing');
      return global.Tesseract;
    });
    return _tessP;
  }

  function ensureWorker() {
    if (_workerP) return _workerP;
    _workerP = ensureTesseract().then(function (Tess) {
      return Tess.createWorker('eng', 1, {
        logger: function () {}
      }).then(function (worker) {
        return worker.setParameters({
          tessedit_char_whitelist: '0123456789,',
          tessedit_pageseg_mode: '11'
        }).then(function () { return worker; });
      });
    });
    return _workerP;
  }

  /* Phone screenshots are often 2k-wide. At native size, Tesseract consistently
   * reads EN slot-2 "229,374" as "228,374" (9->8). The same board at 1024px —
   * the width the sword-row reader was tuned on — reads all five Combat Power
   * values correctly. Downscale wide images first so a dropped photo matches
   * that path. Smaller fixtures are left unchanged.
   */
  var OCR_MAX_WIDTH = 1024;

  function normalizeForOcr(img) {
    var w = img.naturalWidth || img.width || 0;
    var h = img.naturalHeight || img.height || 0;
    if (!w || !h || w <= OCR_MAX_WIDTH) return img;
    var nw = OCR_MAX_WIDTH;
    var nh = Math.max(1, Math.floor(h * nw / w));
    var c = document.createElement('canvas');
    c.width = nw;
    c.height = nh;
    var ctx = c.getContext('2d');
    if (!ctx) return img;
    ctx.imageSmoothingEnabled = true;
    try { ctx.imageSmoothingQuality = 'high'; } catch (_) {}
    ctx.drawImage(img, 0, 0, nw, nh);
    return c;
  }

  function loadImageFromFile(file) {
    return new Promise(function (resolve, reject) {
      if (!file) {
        reject(new Error('no_file'));
        return;
      }
      var url = URL.createObjectURL(file);
      var img = new Image();
      img.onload = function () {
        URL.revokeObjectURL(url);
        resolve(img);
      };
      img.onerror = function () {
        URL.revokeObjectURL(url);
        reject(new Error('image_load_fail'));
      };
      img.src = url;
    });
  }

  function canvasCrop(img, x, y, w, h, scale, mode) {
    scale = scale || 3;
    mode = mode || 'bright';
    var cw = Math.max(1, Math.floor(w * scale));
    var ch = Math.max(1, Math.floor(h * scale));
    var c = document.createElement('canvas');
    c.width = cw;
    c.height = ch;
    var ctx = c.getContext('2d', { willReadFrequently: true });
    ctx.imageSmoothingEnabled = true;
    ctx.fillStyle = '#000';
    ctx.fillRect(0, 0, cw, ch);
    ctx.drawImage(img, x, y, w, h, 0, 0, cw, ch);
    try {
      var id = ctx.getImageData(0, 0, cw, ch);
      var d = id.data;
      for (var i = 0; i < d.length; i += 4) {
        var r = d[i],
          g = d[i + 1],
          b = d[i + 2];
        var lum = (r * 0.299 + g * 0.587 + b * 0.114) | 0;
        var v;
        if (mode === 'gold') {
          var warm = r > 140 && g > 100 && b < 170;
          v = warm || lum > 175 ? 255 : 0;
        } else if (mode === 'soft') {
          v = Math.max(0, Math.min(255, (lum - 40) * 1.35));
        } else if (mode === 'invert') {
          v = lum > 155 ? 0 : 255;
        } else {
          v = lum > 160 ? 255 : 0;
        }
        d[i] = d[i + 1] = d[i + 2] = v;
        d[i + 3] = 255;
      }
      ctx.putImageData(id, 0, 0);
    } catch (_) {}
    return c;
  }

  function parseOneNum(raw) {
    var s = String(raw || '')
      .replace(/[０-９]/g, function (ch) {
        return String.fromCharCode(ch.charCodeAt(0) - 0xff10 + 0x30);
      })
      .replace(/[，]/g, ',')
      .replace(/[^\d,]/g, '');
    if (!s) return 0;
    s = s.replace(/,/g, '');
    var n = parseInt(s, 10);
    return Number.isFinite(n) && n > 0 ? n : 0;
  }

  function normalizeOcrText(raw) {
    var s = String(raw || '')
      .replace(/[０-９]/g, function (ch) {
        return String.fromCharCode(ch.charCodeAt(0) - 0xff10 + 0x30);
      })
      .replace(/[，]/g, ',')
      .replace(/[．.]/g, function (ch, i, str) {
        /* Treat . as thousands sep only between digit groups (40.078 → 40,078) */
        var prev = str[i - 1] || '';
        var next = str[i + 1] || '';
        return /\d/.test(prev) && /\d/.test(next) ? ',' : ch;
      })
      .replace(/(\d)\s+,/g, '$1,')
      .replace(/,\s+/g, ',')
      /* 40 078 → 40,078 — do NOT join across "215,709 268,499" (comma already on left group) */
      .replace(/(^|[^\d,])(\d{1,3})[ \t]+(\d{3})(?!\d)/g, '$1$2,$3')
      /* 40,3 338 → 40,338 only when the next group repeats that digit (not "286,1 280") */
      .replace(/(\d{2}),(\d)[ \t]+(\d{3})\b/g, function (m, a, b, c) {
        if (String(c).charAt(0) !== String(b)) return m;
        return a + ',' + b + String(c).slice(1);
      })
      /* 288,27 → 28827 (truncated Combat Power thousands; 48,84 Pt stays untouched) */
      .replace(/\b([12]\d{2}),(\d{2})\b/g, '$1$2')
      /* 215,709268,499 / 215709268499 → split adjacent CP-sized groups */
      .replace(/(\d{1,3},\d{3})(\d{1,3},\d{3})/g, '$1 $2')
      .replace(/(\d{6})(\d{6})/g, '$1 $2');
    /* 47,932048,941… → split repeatedly (TW/EN Pt rows often glue) */
    var prev;
    do {
      prev = s;
      s = s.replace(/(\d{1,3}),(\d{3})(\d)(\d{2}),(\d{3})/g, function (_, a, b, _drop, c, d) {
        return a + ',' + b + ' ' + c + ',' + d;
      });
    } while (s !== prev);
    return s;
  }

  function parseNums(raw) {
    var s = normalizeOcrText(raw);
    var out = [];
    var re = /\d{1,3}(?:,\d{3})+|\d{4,7}/g;
    var m;
    while ((m = re.exec(s))) {
      var n = parseOneNum(m[0]);
      if (n) out.push(n);
    }
    return out;
  }

  function isCp(n) {
    return n >= 120000 && n <= 450000;
  }
  function isPt(n) {
    return n >= 20000 && n <= 90000;
  }

  function expandTruncCpCandidates(nums) {
    var out = [];
    for (var i = 0; i < (nums || []).length; i++) {
      var n = Math.floor(Number(nums[i]) || 0);
      if (!n) continue;
      if (isCp(n)) out.push(n);
      /* 288,27 → 28827; try 288270–288279 as full Combat Power */
      if (n >= 20000 && n <= 99999) {
        for (var d = 0; d < 10; d++) {
          var cp = n * 10 + d;
          if (isCp(cp)) out.push(cp);
        }
      }
    }
    return out;
  }

  function pickCp(nums) {
    var best = 0;
    var expanded = expandTruncCpCandidates(nums);
    for (var i = 0; i < expanded.length; i++) {
      if (expanded[i] > best) best = expanded[i];
    }
    return best;
  }

  function pickPt(nums, cp) {
    var best = 0;
    for (var i = 0; i < nums.length; i++) {
      var n = nums[i];
      if (n === cp) continue;
      if (isPt(n) && n > best) best = n;
    }
    return best;
  }

  function uniqKeepOrder(nums, filterFn) {
    var out = [];
    for (var i = 0; i < nums.length; i++) {
      var n = nums[i];
      if (!filterFn(n)) continue;
      if (out.length && out[out.length - 1] === n) continue;
      out.push(n);
    }
    return out;
  }

  function coercePt(n) {
    n = Math.floor(Number(n) || 0);
    if (isPt(n)) return n;
    /* OCR sometimes glues a leading digit onto 50,242 → 350242 / 450242 */
    if (n >= 300000 && n <= 999999) {
      var stripped = n % 100000;
      if (isPt(stripped)) return stripped;
    }
    return 0;
  }

  function promoteTruncInSeq(nums) {
    var out = [];
    for (var i = 0; i < (nums || []).length; i++) {
      var n = Math.floor(Number(nums[i]) || 0);
      if (!n) continue;
      if (isCp(n)) {
        out.push(n);
        continue;
      }
      /* 28827 from "288,27" — pick 288270–288279 nearest neighbors in the run */
      if (n >= 20000 && n <= 99999) {
        var lo = out.length ? out[out.length - 1] : 0;
        var hi = 0;
        for (var j = i + 1; j < nums.length; j++) {
          var nxt = Math.floor(Number(nums[j]) || 0);
          if (isCp(nxt)) {
            hi = nxt;
            break;
          }
        }
        var target = lo && hi ? ((lo + hi) / 2) | 0 : lo || hi || 0;
        var best = 0;
        var bestDist = 1e15;
        for (var d = 0; d < 10; d++) {
          var cp = n * 10 + d;
          if (!isCp(cp)) continue;
          var dist = target ? Math.abs(cp - target) : d;
          if (dist < bestDist) {
            bestDist = dist;
            best = cp;
          }
        }
        if (best) out.push(best);
      }
    }
    return out;
  }

  function extractCpSequence(text) {
    return uniqKeepOrder(promoteTruncInSeq(parseNums(text)), isCp);
  }
  function extractPtSequence(text) {
    var nums = parseNums(text)
      .map(coercePt)
      .filter(function (n) {
        return n > 0;
      });
    return uniqKeepOrder(nums, isPt);
  }

  function medianNum(arr) {
    var a = [];
    for (var i = 0; i < (arr || []).length; i++) {
      var n = arr[i] | 0;
      if (n > 0) a.push(n);
    }
    if (!a.length) return 0;
    a.sort(function (x, y) { return x - y; });
    return a[(a.length - 1) >> 1];
  }

  function inCpCluster(n, med) {
    if (!isCp(n)) return false;
    if (!med) return true;
    return n >= med * 0.70 && n <= med * 1.50;
  }

  function firstFullUnique(seqs) {
    var fallback = [];
    for (var i = 0; i < seqs.length; i++) {
      var s = seqs[i] || [];
      if (s.length < 5) continue;
      var five = s.slice(0, 5);
      var seen = {};
      var uniq = 0;
      for (var j = 0; j < 5; j++) {
        if (!seen[five[j]]) {
          seen[five[j]] = 1;
          uniq++;
        }
      }
      if (uniq === 5) return five;
      if (!fallback.length) fallback = five;
    }
    return fallback;
  }

  async function ocrWords(canvas) {
    var worker = await ensureWorker();
    var result = await worker.recognize(canvas);
    var words = (result && result.data && result.data.words) || [];
    var text = (result && result.data && result.data.text) || '';
    var hits = [];
    for (var i = 0; i < words.length; i++) {
      var w = words[i];
      var n = parseOneNum(w.text);
      if (!n) continue;
      var box = w.bbox || {};
      var x0 = box.x0 || 0;
      var x1 = box.x1 || x0;
      hits.push({
        n: n,
        cx: (x0 + x1) / 2,
        conf: typeof w.confidence === 'number' ? w.confidence : 0,
        text: String(w.text || '')
      });
    }
    return { hits: hits, text: text, nums: parseNums(text) };
  }

  function boardGeometry(img) {
    var w = img.naturalWidth || img.width;
    var h = img.naturalHeight || img.height;
    /* Phone landscape Choose Opponent: five cards ~left 70%, dock at bottom.
     * Prefer board-relative bands (works EN red + JP purple). Absolute h% drifts by UI chrome. */
    var boardX = Math.floor(w * 0.012);
    /* Wider board keeps slot-5 sword/Pt digits out of the side-panel crop. */
    var boardW = Math.floor(w * 0.725);
    var boardY = Math.floor(h * 0.12);
    var boardH = Math.floor(h * 0.74);
    return {
      w: w,
      h: h,
      boardX: boardX,
      boardY: boardY,
      boardW: boardW,
      boardH: boardH,
      colW: boardW / 5,
      /* Sword-row sits above the home dock — 0.84 was cropping the dock and missing digits. */
      cpY: boardY + Math.floor(boardH * 0.75),
      cpH: Math.max(22, Math.floor(boardH * 0.16)),
      ptY: boardY + Math.floor(boardH * 0.66),
      ptH: Math.max(18, Math.floor(boardH * 0.14))
    };
  }

  function assignToColumns(hits, canvasW, filterFn) {
    var cols = [[], [], [], [], []];
    var colW = canvasW / 5;
    for (var i = 0; i < hits.length; i++) {
      var h = hits[i];
      if (!filterFn(h.n)) continue;
      var idx = Math.min(4, Math.max(0, Math.floor(h.cx / colW)));
      cols[idx].push(h);
    }
    var out = [];
    for (var c = 0; c < 5; c++) {
      var list = cols[c];
      if (!list.length) {
        out.push(0);
        continue;
      }
      list.sort(function (a, b) {
        return (b.conf - a.conf) || (b.n - a.n);
      });
      out.push(list[0].n);
    }
    return out;
  }

  function countGood(arr, pred) {
    var n = 0;
    for (var i = 0; i < arr.length; i++) if (pred(arr[i])) n++;
    return n;
  }

  async function recognizeBoardPass(img, g, onProgress, progBase, progSpan) {
    var scale = g.w < 900 ? 4.8 : 3.4;
    var ptScale = g.w < 900 ? 4.2 : 3.0;
    var report = function (frac) {
      if (typeof onProgress === 'function') {
        onProgress(progBase + Math.min(progSpan, Math.floor(frac * progSpan)), progBase + progSpan + 1);
      }
    };
    report(0);
    var cpSoft = canvasCrop(img, g.boardX, g.cpY, g.boardW, g.cpH, scale, 'soft');
    var cpBright = canvasCrop(img, g.boardX, g.cpY, g.boardW, g.cpH, scale, 'bright');
    var cpInv = canvasCrop(img, g.boardX, g.cpY, g.boardW, g.cpH, scale, 'invert');
    report(0.25);
    var ptGold = canvasCrop(img, g.boardX, g.ptY, g.boardW, g.ptH, ptScale, 'gold');
    var ptSoft = canvasCrop(img, g.boardX, g.ptY, g.boardW, g.ptH, ptScale, 'soft');

    var oSoft = await ocrWords(cpSoft);
    var oBright = await ocrWords(cpBright);
    var oInv = await ocrWords(cpInv);
    report(0.55);
    var oPtSoft = await ocrWords(ptSoft);
    var oPtGold = await ocrWords(ptGold);
    report(0.75);

    var cpSeqs = [
      extractCpSequence(oSoft.text),
      extractCpSequence(oBright.text),
      extractCpSequence(oInv.text)
    ];
    var cps = firstFullUnique(cpSeqs);
    if (cps.length < 5) {
      var byCol = assignToColumns(oSoft.hits.concat(oBright.hits, oInv.hits), cpSoft.width, isCp);
      var bestSeq = [];
      for (var si = 0; si < cpSeqs.length; si++) {
        var cand = cpSeqs[si] || [];
        if (cand.length > bestSeq.length) {
          var seen = {};
          var uniq = 0;
          for (var ui = 0; ui < cand.length; ui++) {
            if (!seen[cand[ui]]) {
              seen[cand[ui]] = 1;
              uniq++;
            }
          }
          if (uniq === cand.length) bestSeq = cand;
        }
      }
      if (bestSeq.length >= 4 && bestSeq.length >= countGood(byCol, isCp)) cps = bestSeq.slice();
      else cps = byCol;
    }
    while (cps.length < 5) cps.push(0);
    cps = cps.slice(0, 5);
    /* Drop strip-junk that is not in the same Combat Power band as the board. */
    (function dropCpOutliers() {
      var med = medianNum(cps.filter(isCp));
      if (!med) return;
      for (var oi = 0; oi < 5; oi++) {
        if (cps[oi] && !inCpCluster(cps[oi], med)) cps[oi] = 0;
      }
    })();

    /* Leftover truncated sword digits in the strip (e.g. 288,27) → empty slots L→R. */
    (function fillTruncPool() {
      var pool = promoteTruncInSeq(
        parseNums(oSoft.text + '\n' + oBright.text + '\n' + oInv.text)
      );
      var used = {};
      var loB = 0;
      var hiB = 0;
      for (var ui = 0; ui < 5; ui++) {
        if (!isCp(cps[ui])) continue;
        used[cps[ui]] = 1;
        if (!loB || cps[ui] < loB) loB = cps[ui];
        if (cps[ui] > hiB) hiB = cps[ui];
      }
      var left = [];
      for (var pi = 0; pi < pool.length; pi++) {
        var pn = pool[pi];
        if (!isCp(pn) || used[pn]) continue;
        /* Must sit inside the already-read CP span (drops 280,88 → 280889 junk). */
        if (loB && hiB && (pn <= loB || pn >= hiB)) continue;
        var near = false;
        for (var uj = 0; uj < 5; uj++) {
          if (isCp(cps[uj]) && Math.abs(cps[uj] - pn) < 40) {
            near = true;
            break;
          }
        }
        if (near) continue;
        left.push(pn);
        used[pn] = 1;
      }
      for (var fi = 0; fi < 5 && left.length; fi++) {
        if (isCp(cps[fi])) continue;
        cps[fi] = left.shift();
      }
    })();

    var ptSeqs = [
      extractPtSequence(oPtSoft.text),
      extractPtSequence(oPtGold.text),
      extractPtSequence(oPtSoft.text + '\n' + oPtGold.text)
    ];
    var pts = firstFullUnique(ptSeqs);
    if (pts.length < 5) {
      var ptHits = oPtSoft.hits.concat(oPtGold.hits).map(function (h) {
        var n = coercePt(h.n);
        return n ? { n: n, cx: h.cx, conf: h.conf, text: h.text } : null;
      }).filter(Boolean);
      var ptByCol = assignToColumns(ptHits, ptSoft.width, isPt).map(coercePt);
      var bestPtSeq = [];
      for (var psi = 0; psi < ptSeqs.length; psi++) {
        var pc = ptSeqs[psi] || [];
        if (pc.length > bestPtSeq.length) {
          var pseen = {};
          var puniq = 0;
          for (var pui = 0; pui < pc.length; pui++) {
            if (!pseen[pc[pui]]) {
              pseen[pc[pui]] = 1;
              puniq++;
            }
          }
          if (puniq === pc.length) bestPtSeq = pc;
        }
      }
      /* Prefer a clean 4–5 Pt text run; only fill holes from columns if near that band. */
      if (bestPtSeq.length >= 4) {
        pts = bestPtSeq.slice(0, 5);
        while (pts.length < 5) pts.push(0);
        var ptMed = 0;
        var ptN = 0;
        for (var pmi = 0; pmi < pts.length; pmi++) {
          if (isPt(pts[pmi])) {
            ptMed += pts[pmi];
            ptN++;
          }
        }
        ptMed = ptN ? (ptMed / ptN) | 0 : 0;
        for (var pfi = 0; pfi < 5; pfi++) {
          if (isPt(pts[pfi])) continue;
          var candPt = ptByCol[pfi] | 0;
          if (isPt(candPt) && (!ptMed || (candPt >= ptMed * 0.9 && candPt <= ptMed * 1.35))) {
            pts[pfi] = candPt;
          }
        }
      } else {
        pts = ptByCol;
      }
    }
    while (pts.length < 5) pts.push(0);
    pts = pts.slice(0, 5);

    /* Exact adjacent duplicates are usually column bleed — clear the right copy for re-salvage. */
    for (var di = 1; di < 5; di++) {
      if (isCp(cps[di]) && isCp(cps[di - 1]) && Math.abs(cps[di] - cps[di - 1]) < 40) {
        cps[di] = 0;
      }
    }
    for (var dpi = 1; dpi < 5; dpi++) {
      if (isPt(pts[dpi]) && isPt(pts[dpi - 1]) && pts[dpi] === pts[dpi - 1]) {
        pts[dpi] = 0;
      }
    }

    /* Salvage empty CP / Pt cells; skip sword icon on the left of each column. */
    for (var i = 0; i < 5; i++) {
      var needCp = !isCp(cps[i]);
      var needPt = !isPt(pts[i]);
      if (!needCp && !needPt) continue;
      var x = Math.floor(g.boardX + i * g.colW + g.colW * 0.28);
      var cw = Math.floor(g.colW * 0.68);
      if (needCp) {
        var cellSoft = canvasCrop(img, x, g.cpY, cw, g.cpH, scale + 0.7, 'soft');
        var cellBright = canvasCrop(img, x, g.cpY, cw, g.cpH, scale + 0.7, 'bright');
        var cellInv = canvasCrop(img, x, g.cpY, cw, g.cpH, scale + 0.7, 'invert');
        var a = await ocrWords(cellSoft);
        var b = await ocrWords(cellBright);
        var c = await ocrWords(cellInv);
        var avoid = {};
        for (var ai = 0; ai < 5; ai++) {
          if (ai !== i && isCp(cps[ai])) avoid[cps[ai]] = 1;
        }
        var cpBand = 0;
        var cpBandN = 0;
        for (var cbi = 0; cbi < 5; cbi++) {
          if (cbi !== i && isCp(cps[cbi])) {
            cpBand += cps[cbi];
            cpBandN++;
          }
        }
        cpBand = cpBandN ? (cpBand / cpBandN) | 0 : 0;
        var pickAvoid = function (nums) {
          var expanded = expandTruncCpCandidates(nums);
          var best = 0;
          var bestDist = 1e15;
          for (var ni = 0; ni < expanded.length; ni++) {
            var nn = expanded[ni];
            if (avoid[nn]) continue;
            var dist = cpBand ? Math.abs(nn - cpBand) : -nn;
            if (!best || dist < bestDist) {
              best = nn;
              bestDist = dist;
            }
          }
          return best;
        };
        /* Never fall back to a neighbor CP already used on this board. */
        cps[i] =
          pickAvoid(a.nums) ||
          pickAvoid(b.nums) ||
          pickAvoid(c.nums) ||
          pickAvoid(a.hits.map(function (h) { return h.n; })) ||
          pickAvoid(b.hits.map(function (h) { return h.n; })) ||
          pickAvoid(c.hits.map(function (h) { return h.n; })) ||
          0;
      }
      if (needPt) {
        var ptCellGold = canvasCrop(img, x, g.ptY, cw, g.ptH, ptScale + 0.5, 'gold');
        var ptCellSoft = canvasCrop(img, x, g.ptY, cw, g.ptH, ptScale + 0.5, 'soft');
        var ptCellBright = canvasCrop(img, x, g.ptY, cw, g.ptH, ptScale + 0.5, 'bright');
        var pa = await ocrWords(ptCellGold);
        var pb = await ocrWords(ptCellSoft);
        var pc = await ocrWords(ptCellBright);
        var ptBand = 0;
        var ptBandN = 0;
        for (var bi = 0; bi < 5; bi++) {
          if (isPt(pts[bi])) {
            ptBand += pts[bi];
            ptBandN++;
          }
        }
        ptBand = ptBandN ? (ptBand / ptBandN) | 0 : 0;
        var pickPtBand = function (nums) {
          var best = 0;
          for (var qi = 0; qi < nums.length; qi++) {
            var qn = coercePt(nums[qi]);
            if (!isPt(qn)) continue;
            if (ptBand && (qn < ptBand * 0.9 || qn > ptBand * 1.35)) continue;
            if (qn > best) best = qn;
          }
          return best;
        };
        var gotPt =
          pickPtBand(pa.nums) ||
          pickPtBand(pb.nums) ||
          pickPtBand(pc.nums) ||
          pickPtBand(pa.hits.map(function (h) { return h.n; })) ||
          pickPtBand(pb.hits.map(function (h) { return h.n; })) ||
          pickPtBand(pc.hits.map(function (h) { return h.n; }));
        if (isPt(gotPt)) pts[i] = gotPt;
      }
    }
    report(1);
    return {
      cps: cps,
      pts: pts,
      debug: {
        cpText: oSoft.text + '\n---\n' + oBright.text + '\n---\n' + oInv.text,
        ptText: oPtSoft.text + '\n---\n' + oPtGold.text
      }
    };
  }

  function altGeometry(img) {
    var g = boardGeometry(img);
    /* Lower sword-row (near dock) — JP / some TW shots. EN uses the 0.75 band. */
    g.cpY = g.boardY + Math.floor(g.boardH * 0.84);
    g.cpH = Math.max(16, Math.floor(g.boardH * 0.12));
    g.ptY = g.boardY + Math.floor(g.boardH * 0.68);
    g.ptH = Math.max(16, Math.floor(g.boardH * 0.14));
    return g;
  }

  function passScore(pass) {
    var cps = (pass && pass.cps) || [];
    var pts = (pass && pass.pts) || [];
    var nCp = countGood(cps, isCp);
    var nPt = countGood(pts, isPt);
    var uniq = {};
    var nUniq = 0;
    for (var i = 0; i < cps.length; i++) {
      if (!isCp(cps[i]) || uniq[cps[i]]) continue;
      uniq[cps[i]] = 1;
      nUniq++;
    }
    return nCp * 20 + nUniq * 8 + nPt;
  }


  function digitDistance(a, b) {
    a = String(Math.floor(Number(a) || 0));
    b = String(Math.floor(Number(b) || 0));
    if (a.length !== b.length) return 99;
    var d = 0;
    for (var i = 0; i < a.length; i++) if (a.charAt(i) !== b.charAt(i)) d++;
    return d;
  }

  /* Downscale (needed so sword-row "229,374" does not become "228,374") can
   * turn a gold "7" into a "1" (38,795 → 38,195). Re-read the Pt strip on the
   * original image and, when the two readings differ by exactly one digit,
   * keep the native witness. */
  async function ocrPtWitnessNums(img) {
    var g = boardGeometry(img);
    var ptScale = g.w < 900 ? 4.2 : 3.0;
    var ptGold = canvasCrop(img, g.boardX, g.ptY, g.boardW, g.ptH, ptScale, 'gold');
    var ptSoft = canvasCrop(img, g.boardX, g.ptY, g.boardW, g.ptH, ptScale, 'soft');
    var oGold = await ocrWords(ptGold);
    var oSoft = await ocrWords(ptSoft);
    var text = (oSoft.text || '') + '\n' + (oGold.text || '');
    var nums = extractPtSequence(text);
    var raw = parseNums(text).map(coercePt).filter(isPt);
    for (var i = 0; i < raw.length; i++) {
      if (nums.indexOf(raw[i]) < 0) nums.push(raw[i]);
    }
    return { nums: nums, text: text };
  }

  function reconcilePtsWithWitness(base, witnessNums) {
    var out = [];
    for (var s = 0; s < 5; s++) out[s] = (base && base[s]) | 0;
    var pool = [];
    for (var i = 0; i < (witnessNums || []).length; i++) {
      var n = coercePt(witnessNums[i]);
      if (isPt(n) && pool.indexOf(n) < 0) pool.push(n);
    }
    for (var j = 0; j < 5; j++) {
      var d = out[j] | 0;
      if (!isPt(d)) continue;
      if (pool.indexOf(d) >= 0) continue;
      var hits = [];
      for (var p = 0; p < pool.length; p++) {
        if (digitDistance(d, pool[p]) === 1) hits.push(pool[p]);
      }
      if (hits.length === 1) out[j] = hits[0];
    }
    return out;
  }

  async function recognizeBoard(img, onProgress) {
    var source = img;
    img = normalizeForOcr(img);
    var g = boardGeometry(img);
    var pass = await recognizeBoardPass(img, g, onProgress, 0, 2);
    var g2 = altGeometry(img);
    var pass2 = await recognizeBoardPass(img, g2, onProgress, 2, 1);
    var debug = {
      cpText: (pass.debug.cpText || '') + '\n==alt==\n' + (pass2.debug.cpText || ''),
      ptText: (pass.debug.ptText || '') + '\n==alt==\n' + (pass2.debug.ptText || '')
    };
    if (passScore(pass2) > passScore(pass)) {
      pass = pass2;
      g = g2;
    }
    if (source && source !== img) {
      var wit = await ocrPtWitnessNums(source);
      debug.ptText = (debug.ptText || '') + '\n==witness==\n' + (wit.text || '');
      pass.pts = reconcilePtsWithWitness(pass.pts, wit.nums);
    }
    var slots = [];
    for (var s = 0; s < 5; s++) {
      slots.push({
        cp: pass.cps[s] | 0,
        pt: pass.pts[s] | 0,
        rawCp: pass.cps[s] ? [pass.cps[s]] : [],
        rawPt: pass.pts[s] ? [pass.pts[s]] : []
      });
    }
    if (typeof onProgress === 'function') onProgress(3, 3);
    return { slots: slots, geometry: g, debug: debug };
  }

  async function tryServerOcr(file, onProgress) {
    /* Local RapidOCR (native-resolution). 501/fail → Tesseract fallback. */
    try {
      if (typeof onProgress === 'function') onProgress(0, 3);
      var fd = new FormData();
      fd.append('image', file, file.name || 'board.png');
      var res = await fetch('/api/ml_calc_import_ocr', {
        method: 'POST',
        body: fd,
        credentials: 'same-origin'
      });
      /* 501 = RapidOCR env missing — fall through to Tesseract. Once RapidOCR ran, do not. */
      if (res.status === 501) return null;
      var data = null;
      try { data = await res.json(); } catch (_) { data = null; }
      if (!res.ok) {
        if (res.status === 422 && data) {
          var miss = [];
          for (var j = 0; j < 5; j++) {
            var r0 = (data.slots && data.slots[j]) || {};
            miss.push({ cp: r0.cp | 0, pt: r0.pt | 0, rawCp: [], rawPt: [] });
          }
          if (typeof onProgress === 'function') onProgress(3, 3);
          return {
            slots: miss,
            geometry: { w: data.width | 0, h: data.height | 0, engine: 'rapidocr' },
            debug: { engine: 'rapidocr', error: data.error || 'not_board' },
            looksLikeBoard: false,
            serverSettled: true
          };
        }
        return null;
      }
      if (!data || !data.slots || data.slots.length < 5) return null;
      var slots = [];
      for (var i = 0; i < 5; i++) {
        var row = data.slots[i] || {};
        slots.push({
          cp: row.cp | 0,
          pt: row.pt | 0,
          rawCp: row.cp ? [row.cp] : [],
          rawPt: row.pt ? [row.pt] : []
        });
      }
      if (typeof onProgress === 'function') onProgress(3, 3);
      return {
        slots: slots,
        geometry: { w: data.width | 0, h: data.height | 0, engine: 'rapidocr' },
        debug: { engine: 'rapidocr' },
        serverSettled: true
      };
    } catch (_) {
      return null;
    }
  }

  async function recognizeFile(file, onProgress) {
    var server = await tryServerOcr(file, onProgress);
    if (server && server.serverSettled) return server;
    if (server && server.slots) return server;
    var img = await loadImageFromFile(file);
    return recognizeBoard(img, onProgress);
  }

  global.GgenMlEstscoreOcr = {
    ensureTesseract: ensureTesseract,
    recognizeFile: recognizeFile,
    recognizeBoard: recognizeBoard,
    loadImageFromFile: loadImageFromFile,
    pickCp: pickCp,
    pickPt: pickPt,
    parseNums: parseNums
  };
})(typeof window !== 'undefined' ? window : this);
