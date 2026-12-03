import os, subprocess, shutil, pathlib, time
root = pathlib.Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app")
os.chdir(root)
work_dir = root / "temp" / "op_detail_layout" / "stage"
work_dir.mkdir(parents=True, exist_ok=True)

files = [
    pathlib.Path("static/css/app_shell.css"),
    pathlib.Path("static/css/app_shell_bundle.min.css"),
]

css = (root / files[0]).read_text(encoding="utf-8")
marker = "/* ==========================================================================\n   Option-part detail (/op): hug content"
# tolerate CRLF
if marker not in css:
    marker_crlf = marker.replace("\n", "\r\n")
    if marker_crlf in css:
        marker = marker_crlf
    else:
        # try looser
        loose = "Option-part detail (/op): hug content"
        i = css.find(loose)
        raise SystemExit(f"marker not found, loose idx={i}, file_len={len(css)}, crlf={'\\r\\n' in css[:200]}")

idx = css.find(marker)
# walk back to start of comment (and a preceding blank line)
block_start = css.rfind("/* ===", 0, idx + 10)
if block_start < 0:
    block_start = idx
if block_start >= 1 and css[block_start-1] == "\n":
    block_start -= 1
    if block_start >= 1 and css[block_start-1] == "\r":
        block_start -= 1
css_block = css[block_start:]
if not css_block.startswith("\n") and not css_block.startswith("\r\n"):
    css_block = "\n" + css_block
if not css_block.endswith("\n"):
    css_block += "\n"
# normalize block to LF
css_block = css_block.replace("\r\n", "\n")
(work_dir / "css_block.css").write_text(css_block, encoding="utf-8")
print("css block chars", len(css_block), "lines", css_block.count("\n"))
if "tb-ao-bar" in css_block or "browse-combine" in css_block:
    raise SystemExit("css block is contaminated with unrelated WIP")

# Prefer the already-minified block if present and matching; else minify now
min_path = root / "temp" / "op_detail_layout" / "_option_part_aspect.min.css"
if min_path.exists() and "option-part-detail{height:auto" in min_path.read_text(encoding="utf-8"):
    bundle_block = min_path.read_text(encoding="utf-8").replace("\r\n", "\n")
else:
    raise SystemExit("minified block missing")
if not bundle_block.startswith("\n"):
    bundle_block = "\n" + bundle_block
if not bundle_block.endswith("\n"):
    bundle_block += "\n"
if "tb-ao-bar" in bundle_block:
    raise SystemExit("bundle block contaminated")
(work_dir / "bundle_block.css").write_text(bundle_block, encoding="utf-8")
print("bundle block chars", len(bundle_block))

# Snapshot current working copies NOW
for f in files:
    shutil.copy2(root / f, work_dir / (f.name + ".working"))
    print("snap working", f, (work_dir / (f.name + ".working")).stat().st_size)

for f, block, already in (
    (files[0], css_block, "Option-part detail (/op): hug content"),
    (files[1], bundle_block, "option-part-detail{height:auto"),
):
    head = subprocess.check_output(["git", "show", f"HEAD:{f.as_posix()}"], cwd=root)
    text = head.decode("utf-8").replace("\r\n", "\n")
    if already in text:
        raise SystemExit(f"HEAD already has our block? {f}")
    if not text.endswith("\n"):
        text += "\n"
    if text.endswith("\n") and block.startswith("\n"):
        staged = text + block[1:]
    else:
        staged = text + block
    (work_dir / (f.name + ".staged")).write_bytes(staged.encode("utf-8"))
    (root / f).write_bytes(staged.encode("utf-8"))
    print("wrote staged", f, "len", len(staged.encode("utf-8")))

r = subprocess.run(["git", "add", "--", str(files[0]).replace("\\", "/"), str(files[1]).replace("\\", "/")], cwd=root, capture_output=True, text=True)
print("git add rc", r.returncode, r.stdout, r.stderr)
if r.returncode != 0:
    # restore anyway
    for f in files:
        shutil.copy2(work_dir / (f.name + ".working"), root / f)
    raise SystemExit("git add failed")

# Restore working copies immediately
for f in files:
    shutil.copy2(work_dir / (f.name + ".working"), root / f)
    print("restored working", f)

cached_stat = subprocess.check_output(["git", "diff", "--cached", "--stat"], cwd=root, text=True)
print("----- staged stat -----")
print(cached_stat)
cached_css = subprocess.check_output(["git", "diff", "--cached", "--", "static/css/app_shell.css"], cwd=root, text=True, errors="replace")
bad = [ln for ln in cached_css.splitlines() if ln.startswith("+") and not ln.startswith("+++") and (
    "browse-combine" in ln or "tb-ao-bar" in ln or "tb-ao-" in ln or "is-removing" in ln
)]
print("unexpected staged WIP lines:", len(bad))
for ln in bad[:10]:
    print(" BAD", ln[:160])
added = sum(1 for ln in cached_css.splitlines() if ln.startswith("+") and not ln.startswith("+++"))
print("staged css added lines:", added)
status = subprocess.check_output(["git", "status", "-sb"], cwd=root, text=True)
print("----- status -----")
print(status)
if bad:
    subprocess.run(["git", "reset", "HEAD", "--", "static/css/app_shell.css", "static/css/app_shell_bundle.min.css"], cwd=root)
    raise SystemExit("staged contamination; reset index")
print("STAGE_OK")
