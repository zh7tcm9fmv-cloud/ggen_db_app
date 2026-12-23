/* Domination Formation List reader. Screenshots stay in the browser. */
(function (global) {
  'use strict';

  var TESS_CDN = 'https://cdn.jsdelivr.net/npm/tesseract.js@5/dist/tesseract.min.js';
  var _tessP = null;
  var _workerP = null;
  var _catalogP = null;
  var _indexP = null;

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

  function ensureWorker() {
    if (_workerP) return _workerP;
    _workerP = (_tessP || (_tessP = loadScript(TESS_CDN))).then(function () {
      if (!global.Tesseract) throw new Error('tesseract_missing');
      return global.Tesseract.createWorker('eng', 1, { logger: function () {} });
    }).then(function (worker) {
      return worker.setParameters({ tessedit_pageseg_mode: '7' }).then(function () { return worker; });
    });
    return _workerP;
  }

  function imgUrl(path) {
    if (typeof global.imgUrlPreferCdn === 'function') return global.imgUrlPreferCdn(path);
    if (typeof global.imgUrl === 'function') return global.imgUrl(path);
    return path || '';
  }

  function fetchPage(kind, lang, page) {
    var url = '/api/' + kind + '?lang=' + encodeURIComponent(lang) + '&page=' + page + '&per_page=100';
    return fetch(url).then(function (r) { return r.json(); }).then(function (data) {
      var rows = data[kind] || data.rows || data.items || [];
      if (!Array.isArray(rows)) rows = [];
      return { rows: rows, total: Number(data.total || 0), pages: Number(data.total_pages || 0) };
    });
  }

  function fetchAll(kind, lang) {
    return fetchPage(kind, lang, 1).then(function (first) {
      var rows = first.rows.slice();
      var pages = first.pages || Math.ceil((first.total || rows.length) / 100) || 1;
      var chain = Promise.resolve();
      for (var p = 2; p <= pages; p++) {
        (function (page) {
          chain = chain.then(function () {
            return fetchPage(kind, lang, page).then(function (next) {
              rows = rows.concat(next.rows);
            });
          });
        })(p);
      }
      return chain.then(function () { return rows; });
    });
  }

  function loadCatalog(lang) {
    if (_catalogP && _catalogP.lang === lang) return _catalogP.promise;
    var promise = Promise.all([
      fetchAll('units', lang),
      fetchAll('characters', lang),
      fetchAll('supporters', lang),
    ]).then(function (parts) {
      return { units: parts[0], characters: parts[1], supporters: parts[2] };
    });
    _catalogP = { lang: lang, promise: promise };
    return promise;
  }

  function loadImage(src) {
    return new Promise(function (resolve, reject) {
      var img = new Image();
      img.crossOrigin = 'anonymous';
      img.onload = function () { resolve(img); };
      img.onerror = function () { reject(new Error('img')); };
      img.src = src;
    });
  }

  function prepFrom(img, sx, sy, sw, sh) {
    var size = 32;
    var inset = 0.08;
    var c = document.createElement('canvas');
    c.width = size;
    c.height = size;
    var ctx = c.getContext('2d', { willReadFrequently: true });
    var dx = sw * inset;
    var dy = sh * inset;
    ctx.drawImage(img, sx + dx, sy + dy, Math.max(1, sw - dx * 2), Math.max(1, sh - dy * 2), 0, 0, size, size);
    var data = ctx.getImageData(0, 0, size, size).data;
    var vec = new Float32Array(size * size * 3);
    var sum = 0;
    var i;
    for (i = 0; i < size * size; i++) {
      vec[i * 3] = data[i * 4];
      vec[i * 3 + 1] = data[i * 4 + 1];
      vec[i * 3 + 2] = data[i * 4 + 2];
      sum += vec[i * 3] + vec[i * 3 + 1] + vec[i * 3 + 2];
    }
    var mean = sum / vec.length;
    var norm = 0;
    for (i = 0; i < vec.length; i++) {
      vec[i] -= mean;
      norm += vec[i] * vec[i];
    }
    norm = Math.sqrt(norm) || 1;
    for (i = 0; i < vec.length; i++) vec[i] /= norm;
    return vec;
  }

  function dot(a, b) {
    var s = 0;
    for (var i = 0; i < a.length; i++) s += a[i] * b[i];
    return s;
  }

  function buildIndex(rows) {
    var out = [];
    var i = 0;
    function next() {
      if (i >= rows.length) return Promise.resolve(out);
      var batch = [];
      for (var n = 0; n < 8 && i < rows.length; n++, i++) {
        (function (row) {
          var src = imgUrl(row.thum || row.thumb || '');
          if (!src) return;
          batch.push(loadImage(src).then(function (img) {
            out.push({ id: String(row.id), name: row.name || '', row: row, vec: prepFrom(img, 0, 0, img.naturalWidth || img.width, img.naturalHeight || img.height) });
          }).catch(function () {}));
        })(rows[i]);
      }
      return Promise.all(batch).then(next);
    }
    return next();
  }

  function ensureIndex(lang, onProgress) {
    if (_indexP && _indexP.lang === lang) return _indexP.promise;
    var promise = loadCatalog(lang).then(function (cat) {
      if (onProgress) onProgress(0, 3);
      return buildIndex(cat.units).then(function (units) {
        if (onProgress) onProgress(1, 3);
        return buildIndex(cat.characters).then(function (chars) {
          if (onProgress) onProgress(2, 3);
          return buildIndex(cat.supporters).then(function (supps) {
            if (onProgress) onProgress(3, 3);
            return { units: units, characters: chars, supporters: supps, catalog: cat };
          });
        });
      });
    });
    _indexP = { lang: lang, promise: promise };
    return promise;
  }

  function rankMatch(vec, index) {
    var best = -2;
    var second = -2;
    var hit = null;
    for (var i = 0; i < index.length; i++) {
      var sc = dot(vec, index[i].vec);
      if (sc > best) {
        second = best;
        best = sc;
        hit = index[i];
      } else if (sc > second) {
        second = sc;
      }
    }
    if (!hit) return null;
    return { id: hit.id, name: hit.name, row: hit.row, score: best, gap: best - second };
  }

  function readFile(file) {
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

  function canvasOf(img) {
    var w = img.naturalWidth || img.width;
    var h = img.naturalHeight || img.height;
    var scale = w > 1400 ? 1400 / w : 1;
    var c = document.createElement('canvas');
    c.width = Math.max(1, Math.round(w * scale));
    c.height = Math.max(1, Math.round(h * scale));
    var ctx = c.getContext('2d', { willReadFrequently: true });
    ctx.drawImage(img, 0, 0, c.width, c.height);
    return { canvas: c, ctx: ctx, scale: scale };
  }

  function goldBlobs(ctx, w, h) {
    var data = ctx.getImageData(0, 0, w, h).data;
    var mask = new Uint8Array(w * h);
    var x, y, i;
    for (y = 0; y < h; y++) {
      for (x = 0; x < w; x++) {
        i = (y * w + x) * 4;
        var r = data[i];
        var g = data[i + 1];
        var b = data[i + 2];
        if (r > 180 && g > 120 && g < 210 && b < 90 && r > g + 20) mask[y * w + x] = 1;
      }
    }
    var seen = new Uint8Array(w * h);
    var blobs = [];
    for (y = 1; y < h - 1; y++) {
      for (x = 1; x < w - 1; x++) {
        var start = y * w + x;
        if (!mask[start] || seen[start]) continue;
        var stack = [start];
        seen[start] = 1;
        var sx = 0, sy = 0, n = 0;
        while (stack.length) {
          var cur = stack.pop();
          var cx = cur % w;
          var cy = (cur / w) | 0;
          sx += cx;
          sy += cy;
          n++;
          for (var oy = -1; oy <= 1; oy++) {
            for (var ox = -1; ox <= 1; ox++) {
              if (!ox && !oy) continue;
              var nx = cx + ox;
              var ny = cy + oy;
              if (nx < 0 || ny < 0 || nx >= w || ny >= h) continue;
              var ni = ny * w + nx;
              if (!mask[ni] || seen[ni]) continue;
              seen[ni] = 1;
              stack.push(ni);
            }
          }
        }
        if (n >= 16 && n <= 220) blobs.push({ x: sx / n, y: sy / n, n: n });
      }
    }
    return blobs;
  }

  function triplets(blobs) {
    var sorted = blobs.slice().sort(function (a, b) { return a.y - b.y || a.x - b.x; });
    var used = {};
    var out = [];
    for (var i = 0; i < sorted.length; i++) {
      if (used[i]) continue;
      var row = [];
      for (var j = i; j < sorted.length; j++) {
        if (Math.abs(sorted[j].y - sorted[i].y) <= 5) row.push({ blob: sorted[j], idx: j });
      }
      row.sort(function (a, b) { return a.blob.x - b.blob.x; });
      for (var k = 0; k + 2 < row.length; k++) {
        var p1 = row[k + 1].blob.x - row[k].blob.x;
        var p2 = row[k + 2].blob.x - row[k + 1].blob.x;
        if (p1 >= 12 && p1 <= 36 && p2 >= 12 && p2 <= 36 && Math.abs(p1 - p2) <= 5) {
          out.push([row[k].blob, row[k + 1].blob, row[k + 2].blob]);
          used[row[k].idx] = 1;
          used[row[k + 1].idx] = 1;
          used[row[k + 2].idx] = 1;
          k += 2;
        }
      }
    }
    return out;
  }

  function cropCanvas(src, x, y, w, h) {
    var c = document.createElement('canvas');
    c.width = Math.max(1, Math.round(w));
    c.height = Math.max(1, Math.round(h));
    var ctx = c.getContext('2d');
    ctx.drawImage(src, x, y, w, h, 0, 0, c.width, c.height);
    return c;
  }

  function ocrCanvas(canvas) {
    return ensureWorker().then(function (worker) {
      return worker.recognize(canvas).then(function (res) {
        return String((res && res.data && res.data.text) || '');
      });
    }).catch(function () { return ''; });
  }

  function stageNumber(text) {
    var m = String(text || '').toUpperCase().match(/STAGE\s*([0-9]{1,2})/);
    if (m) return Number(m[1]);
    m = String(text || '').match(/([0-9]{1,2})\s*$/);
    return m ? Number(m[1]) : 0;
  }

  function countPips(ctx, x, y, w, h, kind) {
    var x0 = Math.max(0, Math.floor(x));
    var y0 = Math.max(0, Math.floor(y));
    var ww = Math.max(1, Math.floor(w));
    var hh = Math.max(1, Math.floor(h));
    if (x0 + ww > ctx.canvas.width) ww = ctx.canvas.width - x0;
    if (y0 + hh > ctx.canvas.height) hh = ctx.canvas.height - y0;
    if (ww < 2 || hh < 2) return 0;
    var data = ctx.getImageData(x0, y0, ww, hh).data;
    var cols = [];
    for (var px = 0; px < ww; px++) {
      var hit = 0;
      for (var py = 0; py < hh; py++) {
        var i = (py * ww + px) * 4;
        var r = data[i], g = data[i + 1], b = data[i + 2];
        if (kind === 'blue' && b > 140 && b > r + 30 && b > g + 10) hit++;
        if (kind === 'gold' && r > 180 && g > 130 && b < 100) hit++;
      }
      cols.push(hit >= 2 ? 1 : 0);
    }
    var groups = 0;
    var run = 0;
    for (var c = 0; c < cols.length; c++) {
      if (cols[c]) run++;
      else if (run) {
        if (run >= 2) groups++;
        run = 0;
      }
    }
    if (run >= 2) groups++;
    return groups > 3 ? 3 : groups;
  }

  function normName(s) {
    return String(s || '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
  }

  function matchSupporterName(text, supporters) {
    var raw = normName(text).replace(/\blevel\b/g, ' ').replace(/\blvl\b/g, ' ').replace(/\b\d+\b/g, ' ').replace(/\s+/g, ' ').trim();
    if (raw.length < 4) return null;
    var hits = [];
    (supporters || []).forEach(function (row) {
      var name = normName(row.name);
      if (!name) return;
      if (name.indexOf(raw) >= 0 || raw.indexOf(name) >= 0) hits.push(row);
      else {
        var token = raw.split(' ')[0];
        if (token.length >= 5 && name.indexOf(token) >= 0) hits.push(row);
      }
    });
    var ids = {};
    hits = hits.filter(function (row) {
      if (ids[row.id]) return false;
      ids[row.id] = 1;
      return true;
    });
    return hits.length === 1 ? hits[0] : null;
  }

  function slotVec(canvas, x, y, size) {
    if (x < 0 || y < 0 || x + size > canvas.width || y + size > canvas.height) return null;
    return prepFrom(canvas, x, y, size, size);
  }

  function searchMatch(canvas, x, y, size, index, minScore, minGap) {
    var coarseVec = slotVec(canvas, x, y, size);
    var coarse = coarseVec ? rankMatch(coarseVec, index) : null;
    if (coarse && coarse.score >= 0.72 && coarse.gap >= minGap) return coarse;
    var best = coarse;
    var radius = Math.max(2, Math.round(size * 0.12));
    for (var dy = -radius; dy <= radius; dy++) {
      for (var dx = -radius; dx <= radius; dx++) {
        if (!dx && !dy) continue;
        var vec = slotVec(canvas, x + dx, y + dy, size);
        if (!vec) continue;
        var hit = rankMatch(vec, index);
        if (hit && (!best || hit.score > best.score)) best = hit;
      }
    }
    if (!best || best.score < minScore || best.gap < minGap) return null;
    return best;
  }

  function readCard(shot, trip, index) {
    var pitch = ((trip[1].x - trip[0].x) + (trip[2].x - trip[1].x)) / 2;
    var mx = trip[0].x;
    var my = trip[0].y;
    var size = pitch * (34 / 20.6);
    var slotPitch = pitch * (39.25 / 20.6);
    var unit0 = mx - pitch * (268.9 / 20.6);
    var unitY = my + pitch * (30.6 / 20.6);
    var charY = my + pitch * (68.6 / 20.6);
    var canvas = shot.canvas;
    var ctx = shot.ctx;
    var title = cropCanvas(canvas, Math.max(0, unit0 - pitch), Math.max(0, my - pitch * 1.3), pitch * 12.5, pitch * 1.6);
    var units = [];
    var chars = [];
    var unitLbs = [];
    var s;
    for (s = 0; s < 5; s++) {
      var ux = unit0 + s * slotPitch;
      units.push(searchMatch(canvas, ux, unitY, size, index.units, 0.52, 0.08));
      var lb = countPips(ctx, ux, unitY + size * 0.82, size, size * 0.42, 'blue');
      unitLbs.push(lb >= 1 && lb <= 3 ? lb : 3);
      chars.push(searchMatch(canvas, ux, charY, size, index.characters, 0.68, 0.08));
    }
    var suppX = mx - pitch * (71.9 / 20.6);
    var suppY = my + pitch * (64.6 / 20.6);
    var suppW = pitch * (118 / 20.6);
    var suppH = pitch * (56 / 20.6);
    var nameBand = null;
    if (suppX >= 0 && suppY >= 0 && suppX + suppW <= canvas.width && suppY + suppH <= canvas.height) {
      nameBand = cropCanvas(canvas, suppX, suppY + suppH * 0.55, suppW, suppH * 0.45);
    }
    var suppLb = countPips(ctx, suppX, suppY + suppH, suppW, pitch * 0.7, 'gold');
    return ocrCanvas(title).then(function (titleText) {
      return (nameBand ? ocrCanvas(nameBand) : Promise.resolve('')).then(function (suppText) {
        var supp = matchSupporterName(suppText, index.catalog.supporters);
        return {
          stageNo: stageNumber(titleText),
          title: titleText,
          medals: 3,
          units: units,
          chars: chars,
          unitLbs: unitLbs,
          supporter: supp,
          supporterLb: suppLb >= 1 && suppLb <= 3 ? suppLb : 3,
          supporterText: suppText,
        };
      });
    });
  }

  function readFiles(files, opts) {
    opts = opts || {};
    var lang = opts.lang || 'EN';
    var list = Array.prototype.slice.call(files || []);
    return ensureIndex(lang, opts.onProgress).then(function (index) {
      var cards = [];
      var chain = Promise.resolve();
      list.forEach(function (file) {
        chain = chain.then(function () {
          return readFile(file).then(function (img) {
            var shot = canvasOf(img);
            var found = triplets(goldBlobs(shot.ctx, shot.canvas.width, shot.canvas.height));
            var inner = Promise.resolve();
            found.forEach(function (trip) {
              inner = inner.then(function () {
                return readCard(shot, trip, index).then(function (card) { cards.push(card); });
              });
            });
            return inner;
          });
        });
      });
      return chain.then(function () { return cards; });
    });
  }

  global.GgenDominationFormation = {
    readFiles: readFiles,
    ensureIndex: ensureIndex,
  };
})(window);
