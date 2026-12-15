(function () {
  function paint(root) {
    if (!root) return;
    root.querySelectorAll('.kr-ladder').forEach(function (ladder) {
      ladder.querySelectorAll('.kr-ladder-row').forEach(function (row) {
        var pct = parseFloat(row.getAttribute('data-pct') || '0');
        var fill = row.querySelector('.kr-bar-fill');
        if (fill) fill.style.width = Math.max(0, Math.min(100, pct)) + '%';
      });
    });
  }

  function arm(root) {
    if (!root) return;
    if (!('IntersectionObserver' in window)) {
      paint(root);
      return;
    }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        paint(e.target);
        io.unobserve(e.target);
      });
    }, { threshold: 0.2 });
    root.querySelectorAll('.kr-ladder').forEach(function (ladder) {
      io.observe(ladder);
    });
  }

  window.GgenKitReviewPaint = paint;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () { arm(document); });
  } else {
    arm(document);
  }
})();
