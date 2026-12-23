/* Crop the Domination stage panel (Used Formation) from an upload or paste. */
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
    return { canvas: c, ctx: ctx, scale: scale, srcW: w, srcH: h };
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
    return ratio >= 0.45 && ratio <= 1.28;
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

  function cropToBlob(img, box) {
    var maxW = 640;
    var scale = box.w > maxW ? maxW / box.w : 1;
    var c = document.createElement('canvas');
    c.width = Math.max(1, Math.round(box.w * scale));
    c.height = Math.max(1, Math.round(box.h * scale));
    var ctx = c.getContext('2d');
    ctx.drawImage(img, box.x, box.y, box.w, box.h, 0, 0, c.width, c.height);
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
  }

  function readPanel(file) {
    if (!file || !/^image\//.test(file.type || 'image/png')) return Promise.reject(new Error('image'));
    return loadImage(file).then(function (img) {
      var shot = canvasOf(img);
      var box = findPanel(shot);
      if (!box) throw new Error('panel_missing');
      return cropToBlob(img, box).then(function (out) {
        out.box = box;
        return out;
      });
    });
  }

  global.GgenDominationPanel = {
    readPanel: readPanel,
    findPanel: findPanel,
  };
})(window);
