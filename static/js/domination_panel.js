/* Crop a Domination Used Formation panel or a full Sortie screen from an upload or paste. */
(function (global) {
  'use strict';

  function loadImage(file) {
    return new Promise(function (resolve, reject) {
      var url = URL.createObjectURL(file);
      var img = new Image();
      img.onload = function () {
        URL.revokeObjectURL(url);
        resolve(img);
      };
      img.onerror = function () {
        URL.revokeObjectURL(url);
        reject(new Error('image'));
      };
      img.src = url;
    });
  }

  function lumAt(data, w, x, y) {
    var i = (y * w + x) * 4;
    return 0.2126 * data[i] + 0.7152 * data[i + 1] + 0.0722 * data[i + 2];
  }

  function canvasOf(img) {
    var w = img.naturalWidth || img.width;
    var h = img.naturalHeight || img.height;
    var scale = w > 1280 ? 1280 / w : 1;
    var c = document.createElement('canvas');
    c.width = Math.max(1, Math.round(w * scale));
    c.height = Math.max(1, Math.round(h * scale));
    var ctx = c.getContext('2d', { willReadFrequently: true });
    ctx.drawImage(img, 0, 0, c.width, c.height);
    return { canvas: c, ctx: ctx, scale: scale, srcW: w, srcH: h, image: img };
  }

  function verticalEdges(data, w, h) {
    var scores = new Float64Array(w);
    var y0 = Math.floor(h * 0.08);
    var y1 = Math.floor(h * 0.92);
    var x, y, s;
    for (x = 1; x < w - 1; x++) {
      s = 0;
      for (y = y0; y < y1; y++) s += Math.abs(lumAt(data, w, x + 1, y) - lumAt(data, w, x - 1, y));
      scores[x] = s;
    }
    return scores;
  }

  function horizontalEdges(data, w, h, x0, x1) {
    var scores = new Float64Array(h);
    var y, x, s;
    for (y = 1; y < h - 1; y++) {
      s = 0;
      for (x = x0; x < x1; x++) s += Math.abs(lumAt(data, w, x, y + 1) - lumAt(data, w, x, y - 1));
      scores[y] = s;
    }
    return scores;
  }

  function bestIn(scores, from, to) {
    var best = from;
    var x;
    for (x = from; x <= to; x++) {
      if (scores[x] > scores[best]) best = x;
    }
    return best;
  }

  function firstStrong(scores, from, to, frac) {
    var best = bestIn(scores, from, to);
    var need = scores[best] * (frac || 0.55);
    var x;
    for (x = from; x <= to; x++) {
      if (scores[x] >= need) return x;
    }
    return best;
  }

  function lastStrong(scores, from, to, frac) {
    var best = bestIn(scores, from, to);
    var need = scores[best] * (frac || 0.55);
    var x;
    for (x = to; x >= from; x--) {
      if (scores[x] >= need) return x;
    }
    return best;
  }

  function panelLike(w, h) {
    if (w < 160 || h < 180) return false;
    var ratio = w / h;
    return ratio >= 0.45 && ratio <= 1.45;
  }

  function amberAt(data, w, x, y) {
    var i = (y * w + x) * 4;
    var r = data[i];
    var g = data[i + 1];
    var b = data[i + 2];
    return r > 130 && g > 80 && b < 120 && r >= g - 10 && r > b + 35;
  }

  function borderXs(data, w, h, y) {
    var xs = [];
    var x = 1;
    while (x < w - 1) {
      if (amberAt(data, w, x, y)) {
        var ok = 0;
        var yy;
        for (yy = Math.max(0, y - 6); yy < Math.min(h, y + 7); yy++) {
          if (amberAt(data, w, x, yy)) ok += 1;
        }
        if (ok >= 6) {
          xs.push(x);
          x += 3;
          continue;
        }
      }
      x += 1;
    }
    var clusters = [];
    xs.forEach(function (cx) {
      if (!clusters.length || cx - clusters[clusters.length - 1][clusters[clusters.length - 1].length - 1] > 8) clusters.push([cx]);
      else clusters[clusters.length - 1].push(cx);
    });
    return clusters.map(function (c) {
      var sum = 0;
      c.forEach(function (v) { sum += v; });
      return Math.round(sum / c.length);
    });
  }

  function cardColumns(data, w, h) {
    var votes = {};
    [0.22, 0.26, 0.30, 0.34, 0.38, 0.42].forEach(function (yf) {
      var y = Math.min(h - 2, Math.max(1, Math.round(h * yf)));
      borderXs(data, w, h, y).forEach(function (x) {
        var key = String(Math.round(x / 6));
        if (!votes[key]) votes[key] = [];
        votes[key].push(x);
      });
    });
    var xs = Object.keys(votes).map(function (key) {
      var vals = votes[key];
      if (vals.length < 2) return null;
      var sum = 0;
      vals.forEach(function (v) { sum += v; });
      return sum / vals.length;
    }).filter(function (v) { return v != null; }).sort(function (a, b) { return a - b; });
    var best = [];
    var i, j, k;
    for (i = 0; i < xs.length; i++) {
      for (j = i + 1; j < xs.length; j++) {
        var gap = xs[j] - xs[i];
        if (gap < w * 0.08 || gap > w * 0.28) continue;
        var run = [xs[i], xs[j]];
        var expect = xs[j] + gap;
        for (k = j + 1; k < xs.length; k++) {
          if (Math.abs(xs[k] - expect) <= gap * 0.22) {
            run.push(xs[k]);
            expect = xs[k] + gap;
          } else if (xs[k] > expect + gap * 0.22) {
            break;
          }
        }
        if (run.length > best.length) best = run;
      }
    }
    return best;
  }

  function regionDarkFraction(data, w, x0, y0, x1, y1) {
    var dark = 0;
    var total = 0;
    var x, y;
    for (y = y0; y < y1; y += 2) {
      for (x = x0; x < x1; x += 2) {
        if (lumAt(data, w, x, y) < 48) dark += 1;
        total += 1;
      }
    }
    return dark / Math.max(1, total);
  }

  function amberColumnClusters(col, need) {
    var clusters = [];
    var x;
    for (x = 0; x < col.length; x++) {
      if (col[x] < need) continue;
      if (!clusters.length || x - clusters[clusters.length - 1][clusters[clusters.length - 1].length - 1] > 6) {
        clusters.push([x]);
      } else {
        clusters[clusters.length - 1].push(x);
      }
    }
    return clusters;
  }

  function yellowFrame(data, w, h) {
    var col = new Int32Array(w);
    var x, y, n, i, j, left, right, span, rowNeed, top, bot, score;
    for (y = 0; y < h; y++) {
      for (x = 0; x < w; x++) {
        if (amberAt(data, w, x, y)) col[x] += 1;
      }
    }
    var need = Math.max(36, Math.round(h * 0.42));
    var clusters = amberColumnClusters(col, need);
    if (clusters.length < 2) return null;
    var wide = (w / Math.max(1, h)) > 1.55;
    var minSpan = Math.round(w * 0.22);
    var maxSpan = wide ? Math.round(w * 0.58) : w;
    var best = null;
    var bestScore = -1;
    for (i = 0; i < clusters.length; i++) {
      left = clusters[i][0];
      if (wide && left < w * 0.35) continue;
      for (j = i + 1; j < clusters.length; j++) {
        right = clusters[j][clusters[j].length - 1];
        span = right - left;
        if (span < minSpan || span > maxSpan) continue;
        rowNeed = Math.max(24, Math.round(span * 0.45));
        top = -1;
        bot = -1;
        for (y = 0; y < h; y++) {
          n = 0;
          for (x = left; x <= right; x++) {
            if (amberAt(data, w, x, y)) n += 1;
          }
          if (n < rowNeed) continue;
          if (top < 0) top = y;
          bot = y;
        }
        if (top < 0 || bot - top < Math.round(h * 0.42)) continue;
        score = (bot - top) * span;
        if (wide) score += left;
        if (score > bestScore) {
          bestScore = score;
          best = { left: left, top: top, right: right, bot: bot };
        }
      }
    }
    return best;
  }

  function findSortieFrame(shot) {
    var w = shot.canvas.width;
    var h = shot.canvas.height;
    var data = shot.ctx.getImageData(0, 0, w, h).data;
    var frame = yellowFrame(data, w, h);
    if (!frame) return null;
    var dark = regionDarkFraction(
      data, w,
      Math.min(w - 1, frame.left + 4),
      Math.min(h - 1, frame.top + 4),
      Math.max(frame.left + 5, frame.right - 4),
      Math.max(frame.top + 5, frame.bot - 4)
    );
    if (dark >= 0.28) return null;
    var pad = 2;
    var x = Math.max(0, frame.left - pad);
    var y = Math.max(0, frame.top - pad);
    var right = Math.min(w - 1, frame.right + pad);
    var bot = Math.min(h - 1, frame.bot + pad);
    var cw = right - x + 1;
    var ch = bot - y + 1;
    if (!panelLike(cw, ch)) return null;
    var inv = 1 / shot.scale;
    return {
      x: Math.round(x * inv),
      y: Math.round(y * inv),
      w: Math.round(cw * inv),
      h: Math.round(ch * inv),
      already: false,
      sortie: true,
    };
  }

  function looksFramedSortie(canvas) {
    var w = canvas.width;
    var h = canvas.height;
    if (w < 160 || h < 180) return false;
    var ctx = canvas.getContext('2d', { willReadFrequently: true });
    var data = ctx.getImageData(0, 0, w, h).data;
    var frame = yellowFrame(data, w, h);
    if (!frame) return false;
    if (frame.left > 8 || frame.top > 8 || (w - 1 - frame.right) > 8 || (h - 1 - frame.bot) > 8) return false;
    return regionDarkFraction(data, w, frame.left + 4, frame.top + 4, frame.right - 4, frame.bot - 4) < 0.28;
  }

  function edgePeaks(data, w, h) {
    var y0 = Math.floor(h * 0.16);
    var y1 = Math.floor(h * 0.46);
    var scores = new Float64Array(w);
    var x, y, s;
    for (x = 2; x < w - 2; x++) {
      s = 0;
      for (y = y0; y < y1; y++) s += Math.abs(lumAt(data, w, x + 1, y) - lumAt(data, w, x - 1, y));
      scores[x] = s;
    }
    var thresh = (y1 - y0) * 36;
    var peaks = [];
    for (x = 2; x < w - 3; x++) {
      if (scores[x] < thresh) continue;
      if (scores[x] >= scores[x - 1] && scores[x] >= scores[x + 1]) {
        if (!peaks.length || x - peaks[peaks.length - 1] > 8) peaks.push(x);
        else if (scores[x] > scores[peaks[peaks.length - 1]]) peaks[peaks.length - 1] = x;
        else if (x - peaks[peaks.length - 1] > 4 && scores[x] >= scores[peaks[peaks.length - 1]] * 0.98) peaks.push(x);
      }
    }
    return peaks;
  }

  function cardPortrait(data, w, h, x, gap) {
    var x0 = Math.min(w - 2, x + 6);
    var x1 = Math.min(w - 1, x + Math.round(gap * 0.72));
    if (x1 <= x0 + 4) return false;
    var y0 = Math.floor(h * 0.20);
    var y1 = Math.floor(h * 0.42);
    var bright = 0;
    var total = 0;
    var sat = 0;
    var xx, yy, i, r, g, b;
    for (yy = y0; yy < y1; yy += 2) {
      for (xx = x0; xx < x1; xx += 2) {
        i = (yy * w + xx) * 4;
        r = data[i];
        g = data[i + 1];
        b = data[i + 2];
        if ((0.2126 * r + 0.7152 * g + 0.0722 * b) > 60) bright += 1;
        sat += Math.max(r, g, b) - Math.min(r, g, b);
        total += 1;
      }
    }
    return total > 0 && (bright / total) > 0.35 && (sat / total) > 18;
  }

  function edgeScorePack(data, w, h) {
    var y0 = Math.floor(h * 0.16);
    var y1 = Math.floor(h * 0.46);
    var scores = new Float64Array(w);
    var x, y, s;
    for (x = 2; x < w - 2; x++) {
      s = 0;
      for (y = y0; y < y1; y++) s += Math.abs(lumAt(data, w, x + 1, y) - lumAt(data, w, x - 1, y));
      scores[x] = s;
    }
    return { scores: scores, thresh: (y1 - y0) * 36 };
  }

  function snapEdge(scores, thresh, expect, tol) {
    var w = scores.length;
    var lo = Math.max(2, Math.round(expect - tol));
    var hi = Math.min(w - 3, Math.round(expect + tol));
    var best = -1;
    var bestS = thresh;
    var x;
    for (x = lo; x <= hi; x++) {
      if (scores[x] >= scores[x - 1] && scores[x] >= scores[x + 1] && scores[x] > bestS) {
        best = x;
        bestS = scores[x];
      }
    }
    return best;
  }

  function recoverSortieColumns(data, w, h) {
    var pack = edgeScorePack(data, w, h);
    var peaks = edgePeaks(data, w, h);
    var wide = (w / Math.max(1, h)) > 1.55;
    var gapLo = wide ? w * 0.072 : w * 0.16;
    var gapHi = wide ? w * 0.092 : w * 0.22;
    var best = null;
    var i, k, start, nxt, gap, tol, run, step, hit, portraits, extra, j;
    for (i = 0; i < peaks.length; i++) {
      start = peaks[i];
      if (wide && start < w * 0.42) continue;
      for (k = i + 1; k < peaks.length; k++) {
        nxt = peaks[k];
        gap = nxt - start;
        if (gap < gapLo || gap > gapHi) continue;
        run = [start, nxt];
        tol = Math.max(6, gap * 0.10);
        for (step = 2; step < 5; step++) {
          hit = snapEdge(pack.scores, pack.thresh * 0.72, start + step * gap, tol);
          if (hit < 0) break;
          run.push(hit);
        }
        if (run.length < 5) continue;
        gap = (run[4] - run[0]) / 4;
        if (run[4] + gap * 0.86 > w) continue;
        if (w - (run[4] + gap * 0.92) > Math.max(18, gap * 0.28)) continue;
        portraits = true;
        for (j = 0; j < 5; j++) {
          if (!cardPortrait(data, w, h, run[j], gap)) portraits = false;
        }
        if (!portraits) continue;
        extra = false;
        hit = snapEdge(pack.scores, pack.thresh * 0.72, run[4] + gap, tol);
        if (hit >= 0 && cardPortrait(data, w, h, hit, gap)) extra = true;
        hit = snapEdge(pack.scores, pack.thresh * 0.72, run[0] - gap, tol);
        if (hit >= 0 && cardPortrait(data, w, h, hit, gap)) extra = true;
        if (extra) continue;
        if (!best || run[0] < best[0]) best = run;
        break;
      }
    }
    return best;
  }

  function sortieCardColumns(data, w, h) {
    var peaks = edgePeaks(data, w, h);
    var wide = (w / Math.max(1, h)) > 1.55;
    var gapLo = wide ? w * 0.072 : w * 0.16;
    var gapHi = wide ? w * 0.092 : w * 0.22;
    var best = null;
    var i, j, start, run, gap, expect, nxt, portraits, extra;
    for (i = 0; i < peaks.length; i++) {
      start = peaks[i];
      if (wide && start < w * 0.42) continue;
      run = [start];
      gap = 0;
      for (j = i + 1; j < peaks.length; j++) {
        nxt = peaks[j];
        if (run.length === 1) {
          if (nxt - start < gapLo || nxt - start > gapHi) continue;
          run.push(nxt);
          gap = nxt - start;
          continue;
        }
        expect = run[run.length - 1] + gap;
        if (Math.abs(nxt - expect) <= gap * 0.08) run.push(nxt);
        else if (nxt > expect + gap * 0.08) break;
        if (run.length === 5) break;
      }
      if (run.length < 5) continue;
      gap = (run[4] - run[0]) / 4;
      portraits = true;
      for (j = 0; j < 5; j++) {
        if (!cardPortrait(data, w, h, run[j], gap)) portraits = false;
      }
      if (!portraits) continue;
      extra = false;
      for (j = 0; j < peaks.length; j++) {
        if (Math.abs(peaks[j] - (run[4] + gap)) <= gap * 0.08 && cardPortrait(data, w, h, peaks[j], gap)) extra = true;
        if (Math.abs(peaks[j] - (run[0] - gap)) <= gap * 0.08 && cardPortrait(data, w, h, peaks[j], gap)) extra = true;
      }
      if (extra) continue;
      if (!best || run[0] < best[0]) best = run;
    }
    return best || recoverSortieColumns(data, w, h);
  }

  function brightFrac(data, w, y, left, right) {
    var bright = 0;
    var x;
    for (x = left; x < right; x++) {
      if (lumAt(data, w, x, y) > 130) bright += 1;
    }
    return bright / Math.max(1, right - left);
  }

  function findSortieCards(shot) {
    var w = shot.canvas.width;
    var h = shot.canvas.height;
    if ((w / Math.max(1, h)) <= 1.55) return null;
    var data = shot.ctx.getImageData(0, 0, w, h).data;
    var cols = sortieCardColumns(data, w, h);
    if (!cols) return null;
    var gap = (cols[4] - cols[0]) / 4;
    var left = Math.max(0, Math.round(cols[0] - gap * 0.17));
    var right = Math.min(w, Math.round(cols[4] + gap * 1.02));
    var top = Math.floor(h * 0.12);
    var seenHeader = false;
    var darkRun = 0;
    var y, frac, x, blue, i, r, g, b;
    for (y = Math.floor(h * 0.04); y < Math.floor(h * 0.28); y++) {
      frac = brightFrac(data, w, y, left, right);
      if (frac > 0.12) seenHeader = true;
      if (seenHeader && frac < 0.03) darkRun += 1;
      else if (seenHeader && darkRun >= 8 && frac > 0.04) {
        top = Math.max(0, y - Math.max(4, Math.round(gap * 0.11)));
        break;
      } else if (frac >= 0.03) darkRun = 0;
    }
    var bot = Math.floor(h * 0.84);
    for (y = Math.floor(h * 0.70); y < h - 2; y++) {
      blue = 0;
      var x0 = left + Math.floor((right - left) * 0.62);
      for (x = x0; x < right; x++) {
        i = (y * w + x) * 4;
        r = data[i];
        g = data[i + 1];
        b = data[i + 2];
        if (b > 160 && b > r + 40 && b > g + 20) blue += 1;
      }
      if (blue > (right - left) * 0.16) {
        bot = Math.max(top + 160, y + 1);
        break;
      }
    }
    var cw = right - left;
    var ch = Math.min(h, bot) - top;
    if (!panelLike(cw, ch)) return null;
    var inv = 1 / shot.scale;
    return {
      x: Math.round(left * inv),
      y: Math.round(top * inv),
      w: Math.round(cw * inv),
      h: Math.round(ch * inv),
      already: false,
      sortie: true,
    };
  }

  function looksCardSortie(canvas) {
    var w = canvas.width;
    var h = canvas.height;
    if (!panelLike(w, h)) return false;
    var ctx = canvas.getContext('2d', { willReadFrequently: true });
    var data = ctx.getImageData(0, 0, w, h).data;
    var cols = sortieCardColumns(data, w, h);
    if (!cols) return false;
    var gap = (cols[4] - cols[0]) / 4;
    if (cols[0] < 2 || cols[4] + gap * 0.86 > w) return false;
    if (w - (cols[4] + gap * 0.92) > Math.max(18, gap * 0.28)) return false;
    var bright = 0;
    var total = 0;
    var x0 = Math.floor(w * 0.04);
    var x1 = Math.floor(w * 0.30);
    var y0 = Math.floor(h * 0.62);
    var y1 = Math.floor(h * 0.92);
    var x, y;
    for (y = y0; y < y1; y += 2) {
      for (x = x0; x < x1; x += 2) {
        if (lumAt(data, w, x, y) > 70) bright += 1;
        total += 1;
      }
    }
    return total > 0 && (bright / total) > 0.18;
  }

  function findSortie(shot) {
    var w = shot.canvas.width;
    var h = shot.canvas.height;
    var data = shot.ctx.getImageData(0, 0, w, h).data;
    var cols = cardColumns(data, w, h);
    if (cols.length < 5) return null;
    var gap = (cols[cols.length - 1] - cols[0]) / (cols.length - 1);
    var cardW = gap * 0.92;
    if (cols[0] < 4 || cols[cols.length - 1] + cardW > w - 2) return null;
    var left = Math.max(0, cols[0] - gap * 0.18);
    var right = Math.min(w, cols[cols.length - 1] + cardW + gap * 0.14);
    var cardTop = -1;
    var x = Math.max(0, Math.min(w - 1, Math.round(cols[0])));
    var y;
    for (y = 0; y < h; y++) {
      if (amberAt(data, w, x, y)) {
        cardTop = y;
        break;
      }
    }
    if (cardTop < 0) return null;
    var sx0 = w;
    var sy0 = h;
    var sx1 = -1;
    var sy1 = -1;
    var yy, xx;
    for (yy = Math.floor(h * 0.58); yy < h - 1; yy += 2) {
      for (xx = 0; xx < Math.floor(w * 0.62); xx += 2) {
        if (!amberAt(data, w, xx, yy)) continue;
        if (xx < sx0) sx0 = xx;
        if (yy < sy0) sy0 = yy;
        if (xx > sx1) sx1 = xx;
        if (yy > sy1) sy1 = yy;
      }
    }
    if (sx1 < 0 || sy1 >= h - 2 || sx0 <= 1) return null;
    var top = Math.max(0, cardTop - Math.round(h * 0.08));
    var botPad = Math.max(Math.round(h * 0.08), Math.round(cardW * 0.62));
    var bot = Math.min(h, sy1 + botPad);
    if (h - bot <= Math.max(8, Math.round(h * 0.06))) bot = h;
    if (bot - top < h * 0.42) return null;
    if (!panelLike(right - left, bot - top) && (right - left) / Math.max(1, bot - top) > 1.45) return null;
    var inv = 1 / shot.scale;
    return {
      x: Math.round(left * inv),
      y: Math.round(top * inv),
      w: Math.round((right - left) * inv),
      h: Math.round((bot - top) * inv),
      already: false,
      sortie: true,
    };
  }

  function regionPortraitDetail(data, w, h, x0, y0, x1, y1) {
    var bright = 0;
    var sat = 0;
    var edge = 0;
    var total = 0;
    var x, y, i, r, g, b, lum;
    x0 = Math.max(0, Math.min(w - 2, x0));
    x1 = Math.max(x0 + 2, Math.min(w, x1));
    y0 = Math.max(0, Math.min(h - 2, y0));
    y1 = Math.max(y0 + 2, Math.min(h, y1));
    for (y = y0; y < y1; y += 2) {
      for (x = x0; x < x1; x += 2) {
        i = (y * w + x) * 4;
        r = data[i];
        g = data[i + 1];
        b = data[i + 2];
        lum = 0.2126 * r + 0.7152 * g + 0.0722 * b;
        if (lum > 60) bright += 1;
        sat += Math.max(r, g, b) - Math.min(r, g, b);
        if (x + 2 < x1) edge += Math.abs(lum - lumAt(data, w, x + 2, y));
        total += 1;
      }
    }
    return total > 0 && (bright / total) > 0.35 && (sat / total) > 18 && (edge / total) > 4;
  }

  function looksSortieCrop(canvas) {
    var w = canvas.width;
    var h = canvas.height;
    var ratio = w / Math.max(1, h);
    var data, i, x0, x1;
    if (w < 160 || h < 180 || ratio < 0.7 || ratio > 1.45) return false;
    data = canvas.getContext('2d', { willReadFrequently: true }).getImageData(0, 0, w, h).data;
    for (i = 0; i < 5; i++) {
      x0 = Math.floor(w * (0.03 + i * 0.19));
      x1 = Math.floor(w * (0.03 + i * 0.19 + 0.16));
      if (!regionPortraitDetail(data, w, h, x0, Math.floor(h * 0.16), x1, Math.floor(h * 0.46))) return false;
    }
    return regionPortraitDetail(data, w, h, Math.floor(w * 0.04), Math.floor(h * 0.62), Math.floor(w * 0.28), Math.floor(h * 0.90));
  }

  function looksBrightFormation(canvas) {
    var w = canvas.width;
    var h = canvas.height;
    if (!panelLike(w, h)) return false;
    var ctx = canvas.getContext('2d', { willReadFrequently: true });
    var data = ctx.getImageData(0, 0, w, h).data;
    var bright = 0;
    var sat = 0;
    var total = 0;
    var x, y, i, r, g, b;
    for (y = Math.floor(h * 0.18); y < Math.floor(h * 0.48); y += 2) {
      for (x = Math.floor(w * 0.06); x < Math.floor(w * 0.94); x += 2) {
        i = (y * w + x) * 4;
        r = data[i];
        g = data[i + 1];
        b = data[i + 2];
        if ((0.2126 * r + 0.7152 * g + 0.0722 * b) > 60) bright += 1;
        sat += Math.max(r, g, b) - Math.min(r, g, b);
        total += 1;
      }
    }
    if (!total || (bright / total) < 0.35 || (sat / total) < 18) return false;
    bright = 0;
    total = 0;
    for (y = Math.floor(h * 0.62); y < Math.floor(h * 0.92); y += 2) {
      for (x = Math.floor(w * 0.04); x < Math.floor(w * 0.30); x += 2) {
        if (lumAt(data, w, x, y) > 70) bright += 1;
        total += 1;
      }
    }
    return total > 0 && (bright / total) > 0.18;
  }

  function looksCompleteSortie(canvas) {
    if (looksFramedSortie(canvas)) return true;
    if (looksCardSortie(canvas)) return true;
    var shot = {
      canvas: canvas,
      ctx: canvas.getContext('2d', { willReadFrequently: true }),
      scale: 1,
      srcW: canvas.width,
      srcH: canvas.height,
    };
    return !!findSortie(shot);
  }

  function findPanel(shot) {
    var w = shot.canvas.width;
    var h = shot.canvas.height;
    var data = shot.ctx.getImageData(0, 0, w, h).data;
    if (panelLike(w, h) && w / Math.max(1, shot.srcW) > 0.9 && (shot.srcW / shot.srcH) <= 1.35) {
      return { x: 0, y: 0, w: shot.srcW, h: shot.srcH, already: true };
    }
    var vedges = verticalEdges(data, w, h);
    var left = bestIn(vedges, Math.floor(w * 0.46), Math.floor(w * 0.74));
    var right = bestIn(vedges, Math.min(w - 3, left + Math.floor(w * 0.18)), w - 3);
    if (right - left < w * 0.18) return null;
    var hedges = horizontalEdges(data, w, h, left + 4, Math.max(left + 5, right - 4));
    var top = firstStrong(hedges, Math.floor(h * 0.075), Math.floor(h * 0.28), 0.5);
    var bot = lastStrong(hedges, Math.floor(h * 0.62), h - 3, 0.5);
    if (bot - top < h * 0.42) return null;
    var hudFloor = Math.floor(h * 0.085);
    var recoveredTitle = false;
    if (top > h * 0.13) {
      top = Math.max(hudFloor, top - Math.round((right - left) * 0.13));
      recoveredTitle = true;
    }
    var growX = Math.min(10, Math.max(4, Math.round((right - left) * 0.016)));
    var growTop = recoveredTitle ? 2 : Math.min(8, Math.max(5, Math.round((bot - top) * 0.016)));
    var growBot = Math.min(8, Math.max(4, Math.round((bot - top) * 0.012)));
    var x = Math.max(0, left - growX);
    var y = Math.max(0, top - growTop);
    var cw = Math.min(w - x, (right - left) + growX * 2);
    var ch = Math.min(h - y, (bot - top) + growTop + growBot);
    if (!panelLike(cw, ch)) return null;
    var inv = 1 / shot.scale;
    return {
      x: Math.round(x * inv),
      y: Math.round(y * inv),
      w: Math.round(cw * inv),
      h: Math.round(ch * inv),
      already: false,
    };
  }

  function blobOf(canvas, type, quality) {
    return new Promise(function (resolve) {
      canvas.toBlob(function (blob) { resolve(blob); }, type, quality);
    });
  }

  function usableBlob(blob, type) {
    return !!(blob && blob.size > 32 && String(blob.type || type).indexOf(type) === 0);
  }

  function darkFraction(data, w, h, y0, y1) {
    var dark = 0;
    var total = 0;
    var stepX = Math.max(1, Math.floor(w / 80));
    var stepY = Math.max(1, Math.floor((y1 - y0) / 48));
    var y, x;
    for (y = y0; y < y1; y += stepY) {
      for (x = 0; x < w; x += stepX) {
        if (lumAt(data, w, x, y) < 48) dark += 1;
        total += 1;
      }
    }
    return dark / Math.max(1, total);
  }

  function portraitRuns(data, w, h, y0, y1) {
    var runs = [];
    var start = -1;
    var minW = Math.max(18, Math.round(w * 0.03));
    var x, y, i, r, g, b, bright, sat, n, on;
    for (x = 0; x < w; x++) {
      bright = 0;
      sat = 0;
      n = 0;
      for (y = y0; y < y1; y += 2) {
        i = (y * w + x) * 4;
        r = data[i];
        g = data[i + 1];
        b = data[i + 2];
        if ((0.2126 * r + 0.7152 * g + 0.0722 * b) > 60) bright += 1;
        sat += Math.max(r, g, b) - Math.min(r, g, b);
        n += 1;
      }
      on = n > 0 && (bright / n) > 0.35 && (sat / n) > 18;
      if (on && start < 0) start = x;
      else if (!on && start >= 0) {
        if (x - start >= minW) runs.push([start, x - 1]);
        start = -1;
      }
    }
    if (start >= 0 && (w - start) >= minW) runs.push([start, w - 1]);
    return runs;
  }

  function hqCardRuns(data, w, h) {
    var runs = portraitRuns(data, w, h, Math.floor(h * 0.36), Math.floor(h * 0.58));
    var cards = [];
    var i, span;
    for (i = 0; i < runs.length; i++) {
      span = runs[i][1] - runs[i][0] + 1;
      if (span >= w * 0.045 && span <= w * 0.10) cards.push(runs[i]);
    }
    return cards;
  }

  function brightFracBox(data, w, x0, y0, x1, y1) {
    var bright = 0;
    var total = 0;
    var x, y;
    for (y = y0; y < y1; y += 2) {
      for (x = x0; x < x1; x += 2) {
        if (lumAt(data, w, x, y) > 60) bright += 1;
        total += 1;
      }
    }
    return total ? bright / total : 0;
  }

  function orangeFracBox(data, w, x0, y0, x1, y1) {
    var orange = 0;
    var total = 0;
    var x, y, i, r, g, b;
    for (y = y0; y < y1; y += 2) {
      for (x = x0; x < x1; x += 2) {
        i = (y * w + x) * 4;
        r = data[i];
        g = data[i + 1];
        b = data[i + 2];
        total += 1;
        if (r > 150 && g > 70 && g < 190 && b < 120 && r > g + 20 && r > b + 40) orange += 1;
      }
    }
    return total ? orange / total : 0;
  }

  function looksHqConfirm(canvas) {
    var w = canvas.width;
    var h = canvas.height;
    var ratio = w / Math.max(1, h);
    var data;
    if (w < 560 || h < 300 || ratio < 1.55 || ratio > 2.30) return false;
    data = canvas.getContext('2d', { willReadFrequently: true }).getImageData(0, 0, w, h).data;
    if (orangeFracBox(data, w, Math.floor(w * 0.74), Math.floor(h * 0.82), Math.floor(w * 0.98), Math.floor(h * 0.99)) < 0.18) return false;
    if (!regionPortraitDetail(data, w, h, Math.floor(w * 0.04), Math.floor(h * 0.20), Math.floor(w * 0.18), Math.floor(h * 0.42))) return false;
    if (!regionPortraitDetail(data, w, h, Math.floor(w * 0.22), Math.floor(h * 0.20), Math.floor(w * 0.38), Math.floor(h * 0.42))) return false;
    if (!regionPortraitDetail(data, w, h, Math.floor(w * 0.46), Math.floor(h * 0.22), Math.floor(w * 0.62), Math.floor(h * 0.38))) return false;
    return regionPortraitDetail(data, w, h, Math.floor(w * 0.52), Math.floor(h * 0.42), Math.floor(w * 0.70), Math.floor(h * 0.62));
  }

  function readConfirm(file) {
    var type = file && file.type ? String(file.type) : '';
    if (!file || (type && !/^image\//.test(type))) return Promise.reject(new Error('image'));
    return loadImage(file).then(function (img) {
      var shot = canvasOf(img);
      var maxW = 1024;
      var scale, c, ctx;
      if (!looksHqConfirm(shot.canvas)) throw new Error('panel_missing');
      scale = (img.naturalWidth || img.width) > maxW ? maxW / (img.naturalWidth || img.width) : 1;
      c = document.createElement('canvas');
      c.width = Math.max(1, Math.round((img.naturalWidth || img.width) * scale));
      c.height = Math.max(1, Math.round((img.naturalHeight || img.height) * scale));
      ctx = c.getContext('2d');
      ctx.drawImage(img, 0, 0, c.width, c.height);
      return blobOf(c, 'image/webp', 0.84).then(function (webp) {
        if (usableBlob(webp, 'image/webp') && webp.size <= 900000) {
          return { blob: webp, width: c.width, height: c.height, type: 'image/webp', confirm: true };
        }
        var qualities = [0.86, 0.76, 0.66];
        var i = 0;
        function next() {
          if (i >= qualities.length) throw new Error('encode');
          var q = qualities[i++];
          return blobOf(c, 'image/jpeg', q).then(function (jpg) {
            if (usableBlob(jpg, 'image/jpeg') && (jpg.size <= 900000 || i >= qualities.length)) {
              return { blob: jpg, width: c.width, height: c.height, type: 'image/jpeg', confirm: true };
            }
            return next();
          });
        }
        return next();
      });
    });
  }

  function looksHqSupporter(canvas) {
    var w = canvas.width;
    var h = canvas.height;
    var ratio = w / Math.max(1, h);
    var data;
    if (w < 160 || h < 180 || ratio < 0.85 || ratio > 1.45) return false;
    data = canvas.getContext('2d', { willReadFrequently: true }).getImageData(0, 0, w, h).data;
    if (!regionPortraitDetail(data, w, h, Math.floor(w * 0.04), Math.floor(h * 0.18), Math.floor(w * 0.28), Math.floor(h * 0.42))) return false;
    if (!regionPortraitDetail(data, w, h, Math.floor(w * 0.04), Math.floor(h * 0.42), Math.floor(w * 0.28), Math.floor(h * 0.66))) return false;
    if (!regionPortraitDetail(data, w, h, Math.floor(w * 0.04), Math.floor(h * 0.62), Math.floor(w * 0.30), Math.floor(h * 0.86))) return false;
    return brightFracBox(data, w, Math.floor(w * 0.55), Math.floor(h * 0.20), Math.floor(w * 0.95), Math.floor(h * 0.50)) < 0.52;
  }

  function looksHqReserve(canvas) {
    var w = canvas.width;
    var h = canvas.height;
    var ratio = w / Math.max(1, h);
    var data, cards;
    if (w < 280 || h < 160 || ratio < 1.7 || ratio > 2.65) return false;
    data = canvas.getContext('2d', { willReadFrequently: true }).getImageData(0, 0, w, h).data;
    cards = hqCardRuns(data, w, h);
    if (!(cards.length >= 8 && cards[0][0] < w * 0.12 && cards[cards.length - 1][1] > w * 0.85)) return false;
    return regionPortraitDetail(data, w, h, Math.floor(w * 0.18), Math.floor(h * 0.38), Math.floor(w * 0.32), Math.floor(h * 0.62));
  }

  function findHqReserve(shot) {
    var w = shot.canvas.width;
    var h = shot.canvas.height;
    var data, cards, left, right, top, bot;
    if ((w / Math.max(1, h)) <= 1.55) return null;
    data = shot.ctx.getImageData(0, 0, w, h).data;
    cards = hqCardRuns(data, w, h).filter(function (run) { return run[0] >= w * 0.10; });
    if (cards.length < 8 || cards[0][0] >= w * 0.32 || cards[cards.length - 1][1] <= w * 0.82) return null;
    left = Math.max(0, cards[0][0] - Math.max(6, Math.round(w * 0.008)));
    right = Math.min(w, Math.max(cards[cards.length - 1][1] + Math.max(12, Math.round(w * 0.016)), Math.round(w * 0.98)));
    top = Math.round(h * 0.09);
    bot = Math.round(h * 0.89);
    if (right - left < 280 || bot - top < 160) return null;
    return {
      x: Math.round(left / shot.scale),
      y: Math.round(top / shot.scale),
      w: Math.round((right - left) / shot.scale),
      h: Math.round((bot - top) / shot.scale),
      already: false,
      hq: 'reserve',
    };
  }

  function findHqSupporter(shot) {
    var w = shot.srcW;
    var h = shot.srcH;
    var box, canvas, ctx;
    if ((w / Math.max(1, h)) <= 1.55 || w < 640 || h < 280) return null;
    box = {
      x: Math.round(w * 0.496),
      y: Math.round(h * 0.091),
      w: Math.round(w * 0.984) - Math.round(w * 0.496),
      h: Math.round(h * 0.868) - Math.round(h * 0.091),
    };
    if (box.w < 160 || box.h < 180) return null;
    canvas = document.createElement('canvas');
    canvas.width = box.w;
    canvas.height = box.h;
    ctx = canvas.getContext('2d');
    ctx.drawImage(shot.canvas, Math.round(box.x * shot.scale), Math.round(box.y * shot.scale), Math.round(box.w * shot.scale), Math.round(box.h * shot.scale), 0, 0, box.w, box.h);
    if (!looksHqSupporter(canvas)) return null;
    box.already = false;
    box.hq = 'supporter';
    return box;
  }

  function looksUsedFormation(canvas) {
    var w = canvas.width;
    var h = canvas.height;
    if (w < 8 || h < 8) return false;
    var ctx = canvas.getContext('2d', { willReadFrequently: true });
    var data = ctx.getImageData(0, 0, w, h).data;
    var dark = darkFraction(data, w, h, 0, h);
    var low = darkFraction(data, w, h, Math.floor(h / 2), h);
    var mid = darkFraction(data, w, h, Math.floor(h * 0.22), Math.floor(h * 0.54));
    return dark >= 0.28 && low >= 0.32 && mid >= 0.22;
  }

  function cropToBlob(img, box) {
    return Promise.resolve().then(function () {
    var maxW = 640;
    var scale = box.w > maxW ? maxW / box.w : 1;
    var c = document.createElement('canvas');
    c.width = Math.max(1, Math.round(box.w * scale));
    c.height = Math.max(1, Math.round(box.h * scale));
    var ctx = c.getContext('2d');
    ctx.drawImage(img, box.x, box.y, box.w, box.h, 0, 0, c.width, c.height);
    if (!looksUsedFormation(c) && !looksCompleteSortie(c) && !looksSortieCrop(c) && !looksHqSupporter(c) && !looksHqReserve(c) && !((box.sortie || box.exact) && looksBrightFormation(c))) {
      throw new Error('panel_missing');
    }
    return blobOf(c, 'image/webp', 0.84).then(function (webp) {
      if (usableBlob(webp, 'image/webp') && webp.size <= 90000) {
        return { blob: webp, width: c.width, height: c.height, type: 'image/webp' };
      }
      var qualities = [0.86, 0.76, 0.66];
      var i = 0;
      function next() {
        if (i >= qualities.length) throw new Error('encode');
        var q = qualities[i++];
        return blobOf(c, 'image/jpeg', q).then(function (jpg) {
          if (usableBlob(jpg, 'image/jpeg') && (jpg.size <= 90000 || i >= qualities.length)) {
            return { blob: jpg, width: c.width, height: c.height, type: 'image/jpeg' };
          }
          return next();
        });
      }
      return next();
    });
    });
  }

  var SORTIE_FRAME_W = 1024;
  var SORTIE_FRAME_H = 471;
  var SORTIE_CROP = { x: 528, y: 62, w: 419, h: 327 };

  function sortieColumnsOnReferenceFrame(shot) {
    var srcW = shot.srcW;
    var srcH = shot.srcH;
    var source = shot.image || shot.canvas;
    if (!srcW || srcW <= 1280 || !source) return false;
    var scale = SORTIE_FRAME_W / srcW;
    var c = document.createElement('canvas');
    c.width = SORTIE_FRAME_W;
    c.height = Math.max(1, Math.round(srcH * scale));
    var ctx = c.getContext('2d', { willReadFrequently: true });
    ctx.drawImage(source, 0, 0, c.width, c.height);
    var data = ctx.getImageData(0, 0, c.width, c.height).data;
    return !!sortieCardColumns(data, c.width, c.height);
  }

  function looksLikeSortieScreen(shot) {
    var w = shot.canvas.width;
    var h = shot.canvas.height;
    if ((w / Math.max(1, h)) <= 1.55) return false;
    var data = shot.ctx.getImageData(0, 0, w, h).data;
    if (sortieCardColumns(data, w, h)) return true;
    return sortieColumnsOnReferenceFrame(shot);
  }

  function standardSortieBox(shot) {
    var w = shot.srcW;
    var h = shot.srcH;
    if (w < 640 || h < 280) return null;
    var aspect = w / Math.max(1, h);
    var target = SORTIE_FRAME_W / SORTIE_FRAME_H;
    if (Math.abs(aspect - target) > 0.02) return null;
    if (!looksLikeSortieScreen(shot)) return null;
    var box;
    if (w === SORTIE_FRAME_W && h === SORTIE_FRAME_H) {
      box = { x: SORTIE_CROP.x, y: SORTIE_CROP.y, w: SORTIE_CROP.w, h: SORTIE_CROP.h };
    } else {
      var sx = w / SORTIE_FRAME_W;
      var sy = h / SORTIE_FRAME_H;
      box = {
        x: Math.round(SORTIE_CROP.x * sx),
        y: Math.round(SORTIE_CROP.y * sy),
        w: Math.round(SORTIE_CROP.w * sx),
        h: Math.round(SORTIE_CROP.h * sy),
      };
    }
    if (box.x < 0 || box.y < 0 || box.x + box.w > w || box.y + box.h > h) return null;
    box.already = false;
    box.sortie = true;
    box.exact = true;
    return box;
  }

  function readPanel(file) {
    var type = file && file.type ? String(file.type) : '';
    if (!file || (type && !/^image\//.test(type))) return Promise.reject(new Error('image'));
    return loadImage(file).then(function (img) {
      var shot = canvasOf(img);
      var boxes = [];
      if (looksHqConfirm(shot.canvas)) throw new Error('panel_missing');
      var hqReserve = findHqReserve(shot);
      var exact = standardSortieBox(shot);
      if (hqReserve) boxes.push(hqReserve);
      if (exact) boxes.push(exact);
      [findSortieCards(shot), findSortie(shot), findPanel(shot)].forEach(function (box) {
        if (box) boxes.push(box);
      });
      var framed = findSortieFrame(shot);
      if (framed) boxes.push(framed);
      var hqSupp = findHqSupporter(shot);
      if (hqSupp) boxes.push(hqSupp);
      if (!boxes.length) throw new Error('panel_missing');
      function tryBox(i) {
        if (i >= boxes.length) throw new Error('panel_missing');
        return cropToBlob(img, boxes[i]).then(function (out) {
          out.box = boxes[i];
          return out;
        }).catch(function (err) {
          if (err && err.message === 'panel_missing') return tryBox(i + 1);
          throw err;
        });
      }
      return tryBox(0);
    });
  }

  global.GgenDominationPanel = {
    readPanel: readPanel,
    readConfirm: readConfirm,
    findPanel: findPanel,
  };
})(window);
