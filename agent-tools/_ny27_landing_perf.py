"""Profile the NY2027 landing: network, long tasks, animation cost."""
from playwright.sync_api import sync_playwright
import json

URL = "http://127.0.0.1:5000/newyear2027"


def profile(label, disable_anim=False, disable_filter=False, pause_video=False):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        page.add_init_script(
            """
            window.__long = [];
            try {
              new PerformanceObserver((list) => {
                for (const e of list.getEntries()) window.__long.push({dur: e.duration, start: e.startTime, name: e.name});
              }).observe({type: 'longtask', buffered: true});
            } catch (e) {}
            """
        )
        page.goto(URL, wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        if disable_anim or disable_filter or pause_video:
            page.add_style_tag(
                content=(
                    (".ny27-hero-unit{animation:none!important;will-change:auto!important}" if disable_anim else "")
                    + (".ny27-hero-unit{filter:none!important}" if disable_filter else "")
                )
            )
            if pause_video:
                page.evaluate("() => { const v = document.querySelector('.ny27-video'); if (v) v.pause(); }")
            page.wait_for_timeout(400)
        metrics = page.evaluate(
            """async () => {
              const nav = performance.getEntriesByType('navigation')[0];
              const resources = performance.getEntriesByType('resource').map(r => ({
                name: r.name.split('?')[0].replace(location.origin, ''),
                dur: Math.round(r.duration),
                size: r.transferSize || r.encodedBodySize || 0,
                type: r.initiatorType
              })).sort((a,b) => b.size - a.size).slice(0, 18);
              // sample frame gaps for 2s
              const gaps = [];
              let last = performance.now();
              await new Promise((resolve) => {
                const end = last + 2000;
                function tick(now) {
                  gaps.push(now - last);
                  last = now;
                  if (now < end) requestAnimationFrame(tick);
                  else resolve();
                }
                requestAnimationFrame(tick);
              });
              gaps.sort((a,b) => a-b);
              const avg = gaps.reduce((s,n) => s+n, 0) / gaps.length;
              const p95 = gaps[Math.floor(gaps.length * 0.95)];
              const worst = gaps[gaps.length - 1];
              const video = document.querySelector('.ny27-video');
              return {
                dcl: Math.round(nav.domContentLoadedEventEnd),
                load: Math.round(nav.loadEventEnd),
                frames: gaps.length,
                avgGap: Math.round(avg * 10) / 10,
                p95Gap: Math.round(p95 * 10) / 10,
                worstGap: Math.round(worst * 10) / 10,
                long: window.__long,
                video: video && {paused: video.paused, ready: video.readyState, w: video.videoWidth, h: video.videoHeight, src: (video.currentSrc || '').split('/').pop()},
                resources
              };
            }"""
        )
        print("===", label, "===")
        print(json.dumps(metrics, indent=2)[:4000])
        browser.close()


if __name__ == "__main__":
    profile("baseline")
    profile("no-anim", disable_anim=True)
    profile("no-filter", disable_filter=True)
    profile("no-anim-no-filter", disable_anim=True, disable_filter=True)
    profile("video-paused", pause_video=True)
