# -*- coding: utf-8 -*-
from playwright.sync_api import sync_playwright

SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-be822252-f3e1-4771-98cc-eda81cd12c9e.jpg"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto("http://127.0.0.1:5000/domination", wait_until="networkidle", timeout=60000)
    page.add_script_tag(url="http://127.0.0.1:5000/static/js/domination_formation.js")
    page.wait_for_function("() => window.GgenDominationFormation && window.GgenDominationFormation.inspectFile")
    result = page.evaluate(
        """async (b64) => {
          const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
          const file = new File([bin], 'formation.jpg', { type: 'image/jpeg' });
          const info = await window.GgenDominationFormation.inspectFile(file, 'EN');
          return {
            size: info.size,
            units: info.units,
            characters: info.characters,
            trips: info.trips.map(t => ({
              medal: t.medal,
              slots: t.slots.map(s => ({
                box: s.box,
                unit: s.unit && { name: s.unit.name, score: Math.round(s.unit.score * 1000) / 1000, gap: Math.round(s.unit.gap * 1000) / 1000 },
                character: s.character && { name: s.character.name, score: Math.round(s.character.score * 1000) / 1000, gap: Math.round(s.character.gap * 1000) / 1000 }
              }))
            }))
          };
        }""",
        __import__("base64").b64encode(open(SHOT, "rb").read()).decode("ascii"),
    )
    print("size", result["size"], "index", result["units"], result["characters"], "trips", len(result["trips"]))
    for ti, trip in enumerate(result["trips"]):
        print("TRIP", ti, trip["medal"])
        for si, slot in enumerate(trip["slots"]):
            print(" ", si, slot["box"], "U", slot["unit"], "C", slot["character"])
    browser.close()
