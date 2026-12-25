# -*- coding: utf-8 -*-
import json
import urllib.request

BASE = "http://127.0.0.1:5000"


def get(path):
    with urllib.request.urlopen(BASE + path, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def show(title, path):
    data = get(path)
    rows = data.get("rows") or []
    print(title, "total", data.get("total"), "sort", data.get("sort"))
    for row in rows[:8]:
        print(
            " ",
            row.get("name"),
            "R",
            row.get("Ranged"),
            "M",
            row.get("Melee"),
            "A",
            row.get("Awaken"),
            "peak",
            max(row.get("Ranged") or 0, row.get("Melee") or 0, row.get("Awaken") or 0),
        )


show("SORT Awaken, no peak filter", "/api/characters?lang=EN&sort=Awaken&dir=desc&page=1")
show("SORT Awaken + peak Ranged", "/api/characters?lang=EN&sort=Awaken&dir=desc&top_stat=Ranged&page=1")
show("SORT Ranged, no peak filter", "/api/characters?lang=EN&sort=Ranged&dir=desc&page=1")
show("peak Ranged, default sort", "/api/characters?lang=EN&top_stat=Ranged&page=1")
