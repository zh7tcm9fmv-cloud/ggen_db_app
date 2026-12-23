import urllib.request
js = urllib.request.urlopen("http://127.0.0.1:5000/static/js/domination.js").read().decode("utf-8", "replace")
print("has_current_button", 'data-dom-import="current"' in js)
print("has_team_builder_label", "tab_team_builder" in js and "current" in js)
print("has_code_load", 'data-dom-import="code"' in js)
