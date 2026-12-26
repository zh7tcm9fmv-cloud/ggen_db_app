"""Diagnose why Used Formation stage shots fail client/server matchers."""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import domination_mode as dm

ASSETS = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets"
)
SHOTS = [
    "image-0b77b043-b6c6-40c0-bb83-c8be1274e0cc.jpg",  # Expert 4 used, yellow
    "image-77e985e3-b7c5-4af9-863a-831121351c91.jpg",  # Expert 3 used, no yellow
    "image-4ddaad3b-5fe7-4fe4-ab87-610213b38303.jpg",  # Normal boss supporters
    "image-6eb59009-b0b0-4f3b-a353-6a983d31744d.jpg",  # Normal boss squad
    "image-a37625f0-907a-402a-95b4-5bff8fdd7445.jpg",  # Expert 11 sortie
]


def server_bits(path: Path):
    raw = path.read_bytes()
    im = Image.open(path).convert("RGB")
    yellow = dm._yellow_sortie_crop(im)
    standard = dm._standard_sortie_crop(im)
    frame = dm._yellow_frame(im)
    out, err = dm._normalize_panel_bytes(raw)
    print(
        path.name,
        im.size,
        "frame",
        frame,
        "yellow_crop",
        None if yellow is None else yellow.size,
        "standard",
        None if standard is None else standard.size,
        "norm",
        "OK" if out else err,
    )
    # If we manually crop the right panel roughly, does used-formation accept?
    w, h = im.size
    guess = im.crop((int(w * 0.57), int(h * 0.12), int(w * 0.98), int(h * 0.96)))
    print(
        "  guess crop",
        guess.size,
        "used",
        dm._panel_looks_used_formation(guess),
        "complete",
        dm._panel_looks_complete_sortie(guess),
        "bright",
        dm._panel_looks_bright_formation(guess),
        "dark",
        round(dm._panel_dark_fraction(guess, 0, guess.size[1]), 3),
    )


for name in SHOTS:
    server_bits(ASSETS / name)
