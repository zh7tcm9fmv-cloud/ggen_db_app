#!/usr/bin/env python3
import json
import os

NEEDLES = {
    "EN": ["Loading", "Please wait", "Now Loading"],
    "JA": ["読み込み", "読込", "しばらく"],
    "TW": ["載入", "讀取", "請稍候"],
    "HK": ["載入", "讀取", "請稍候"],
}


def rows_of(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("data", "rows", "list"):
            if isinstance(data.get(key), list):
                return data[key]
        return [v for v in data.values() if isinstance(v, dict)]
    return []


def main():
    for loc, needles in NEEDLES.items():
        root = os.path.join("data", loc, "lang")
        print("==", loc)
        found = 0
        if not os.path.isdir(root):
            print(" missing")
            continue
        for name in sorted(os.listdir(root)):
            if not name.endswith(".json"):
                continue
            path = os.path.join(root, name)
            try:
                data = json.load(open(path, encoding="utf-8"))
            except Exception:
                continue
            for row in rows_of(data):
                if not isinstance(row, dict):
                    continue
                val = str(row.get("value") or row.get("Value") or "")
                if not val or len(val) > 28:
                    continue
                if any(n in val for n in needles):
                    print(name, row.get("id") or row.get("Id"), val)
                    found += 1
                    if found >= 8:
                        break
            if found >= 8:
                break
        if not found:
            print(" none")


if __name__ == "__main__":
    main()
