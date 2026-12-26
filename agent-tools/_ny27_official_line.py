import urllib.request

html = urllib.request.urlopen("http://127.0.0.1:5000/newyear2027", timeout=20).read().decode("utf-8", "replace")
i = html.find("ny27-official")
print(html[i:i + 260].replace("\n", " "))
print("live gone", "Live 12.22" not in html)
health = urllib.request.urlopen("http://127.0.0.1:5000/health", timeout=10).read().decode("utf-8", "replace")
print("ready", '"booting":false' in health)
