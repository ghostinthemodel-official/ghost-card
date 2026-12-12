#!/usr/bin/env python3
"""ghost-card: render vertical (1080x1920) stat cards as PNG, from a JSON file.

Each card is written twice:
  <name>_overlay.png  transparent background, to drop on top of a video clip
  <name>_preview.png  dark background, to check the result quickly
"""
import argparse
import html
import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

WIDTH, HEIGHT = 1080, 1920

DEFAULT_THEME = {
    "accent": "#2ee6d6",   # big number and card border
    "label": "#ffb03b",    # small line above the number
    "text": "#ffffff",     # description
    "muted": "#7d868f",    # source line
    "panel": "rgba(7,12,18,0.85)",
    "background": "#05070a",
}

TEMPLATE = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html,body{{margin:0;width:{w}px;height:{h}px;background:{bg};
 font-family:'Inter','Helvetica Neue',Arial,sans-serif;}}
body{{position:relative;overflow:hidden}}
.glow{{position:absolute;inset:0;background:
 radial-gradient(circle at 20% 30%,{accent}24,transparent 40%),
 radial-gradient(circle at 80% 70%,{label}1f,transparent 45%);}}
.card{{position:absolute;left:70px;right:70px;top:520px;padding:70px 50px 56px;
 background:{panel};border:3px solid {accent};border-radius:36px;
 text-align:center;box-shadow:0 0 60px {accent}26;}}
.label{{color:{label};font-size:36px;font-weight:600;letter-spacing:3px}}
.num{{color:{accent};font-size:230px;font-weight:800;line-height:1.05;
 margin:20px 0 26px;letter-spacing:-4px;white-space:nowrap}}
.txt{{color:{text};font-size:46px;font-weight:600;line-height:1.3}}
.src{{color:{muted};font-size:28px;margin-top:40px}}
</style></head><body>{glow}<div class="card">
<div class="label">{label_text}</div><div class="num">{number}</div>
<div class="txt">{text_html}</div>{source_html}</div></body></html>"""


def esc(value: str) -> str:
    """Escape user text, then turn newlines into <br>."""
    return html.escape(str(value)).replace("\n", "<br>")


def slug(value: str, fallback: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "-", value).strip("-").lower()
    return cleaned or fallback


def load_spec(path: Path) -> dict:
    spec = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(spec, list):
        spec = {"cards": spec}
    if not spec.get("cards"):
        raise ValueError("the JSON file must contain a non-empty 'cards' list")
    for i, card in enumerate(spec["cards"], 1):
        for key in ("number", "text"):
            if not card.get(key):
                raise ValueError(f"card {i}: missing '{key}'")
        theme = {**DEFAULT_THEME, **spec.get("theme", {})}
        for key, val in theme.items():
            if key in ("accent", "label") and not re.fullmatch(r"#[0-9a-fA-F]{6}", val):
                raise ValueError(f"theme.{key} must be a #rrggbb color, got {val!r}")
    return spec


def render(spec: dict, out_dir: Path, previews: bool = True) -> list:
    theme = {**DEFAULT_THEME, **spec.get("theme", {})}
    default_source = spec.get("source", "")
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT})
        for i, card in enumerate(spec["cards"], 1):
            name = slug(card.get("name", ""), f"card{i}")
            source = card.get("source", default_source)
            modes = ("overlay", "preview") if previews else ("overlay",)
            for mode in modes:
                overlay = mode == "overlay"
                page.set_content(TEMPLATE.format(
                    w=WIDTH, h=HEIGHT,
                    bg="transparent" if overlay else theme["background"],
                    glow="" if overlay else '<div class="glow"></div>',
                    accent=theme["accent"], label=theme["label"],
                    text=theme["text"], muted=theme["muted"], panel=theme["panel"],
                    label_text=esc(card.get("label", "")),
                    number=esc(card["number"]),
                    text_html=esc(card["text"]),
                    source_html=f'<div class="src">{esc(source)}</div>' if source else "",
                ))
                # shrink the number until it fits inside the card
                page.evaluate("""() => {
                    const n = document.querySelector('.num');
                    const c = document.querySelector('.card');
                    const room = c.clientWidth - 100;
                    let size = 230;
                    while (n.scrollWidth > room && size > 60) {
                        size -= 6;
                        n.style.fontSize = size + 'px';
                    }
                }""")
                target = out_dir / f"{i:02d}_{name}_{mode}.png"
                page.screenshot(path=str(target), omit_background=overlay)
                written.append(target)
        browser.close()
    return written


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("spec", type=Path, help="JSON file describing the cards")
    ap.add_argument("-o", "--out", type=Path, default=Path("out"), help="output folder")
    ap.add_argument("--no-preview", action="store_true", help="only write transparent overlays")
    args = ap.parse_args(argv)
    try:
        spec = load_spec(args.spec)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    for path in render(spec, args.out, previews=not args.no_preview):
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
