import urllib.request
print(urllib.request.urlopen("http://127.0.0.1:5000/health", timeout=8).read()[:180])
