import gzip
import json
import urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"


def load(url):
    req = urllib.request.Request(url, headers={"Accept-Encoding": "gzip", "User-Agent": UA, "Referer": url})
    raw = urllib.request.urlopen(req, timeout=40).read()
    body = gzip.decompress(raw)
    return json.loads(body), len(raw), len(body)


def summarize(label, data, gz, dec):
    print(label, "gzip", gz, "decoded", dec, "top", sorted(data.keys()))
    units = data.get("units") or {}
    print("  units keys", sorted(units.keys())[:12] if isinstance(units, dict) else type(units))
    if isinstance(units, dict):
        sp = units.get("sp")
        if isinstance(sp, dict):
            print("  units.sp boards", len(sp), "sample", next(iter(sp)))
            board = sp[next(iter(sp))]
            if isinstance(board, list) and board:
                print("  row keys", sorted(board[0].keys()))
            elif isinstance(board, dict):
                print("  board keys", sorted(board.keys())[:12])


def main():
    live, gz, dec = load("https://ggendb.up.railway.app/api/sp_investment?lang=EN")
    local, lgz, ldec = load("http://127.0.0.1:5000/api/sp_investment?lang=EN")
    summarize("live", live, gz, dec)
    summarize("local", local, lgz, ldec)


if __name__ == "__main__":
    main()
