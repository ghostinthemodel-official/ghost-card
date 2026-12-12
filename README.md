# ghost-card

Render vertical stat cards (1080×1920 PNG) for short videos, from a JSON file.

I needed three number cards for a 60-second video and did not want to open a design tool for each one. This is the script that came out of it: a JSON file in, transparent PNG overlays out.

![example](example.png)

## What it does

For each card in your JSON file it writes two images:

- `NN_name_overlay.png`: transparent background, to place on top of a video clip in your editor.
- `NN_name_preview.png`: dark background, to check the result quickly.

That is all. No templates, no GUI, no network access.

## Install

```bash
pip install -r requirements.txt
playwright install chromium
```

Python 3.9+. The card is rendered by headless Chromium. The font is Inter if it is installed on your system, otherwise a generic sans-serif.

## Use

```bash
python ghost_card.py example.json -o out
```

`example.json`:

```json
{
  "source": "Source : USENIX Security 2025 · 16 modèles testés",
  "cards": [
    { "name": "open-source", "label": "PRÈS DE", "number": "22 %",
      "text": "des paquets proposés\npar les modèles open source\nn'existaient pas" }
  ]
}
```

| Field | Required | Notes |
|---|---|---|
| `cards[].number` | yes | The big number. It shrinks automatically if it is too wide. |
| `cards[].text` | yes | Description. `\n` makes a line break. |
| `cards[].label` | no | Small line above the number. |
| `cards[].name` | no | Used in the file name. Default: `card<N>`. |
| `cards[].source` | no | Overrides the top-level `source` for this card. |
| `source` | no | Source line shown on every card. |
| `theme` | no | Colors, see below. |

Optional theme (all keys optional; `accent` and `label` must be `#rrggbb`):

```json
"theme": { "accent": "#2ee6d6", "label": "#ffb03b", "text": "#ffffff",
           "muted": "#7d868f", "panel": "rgba(7,12,18,0.85)", "background": "#05070a" }
```

Use `--no-preview` to write only the overlays.

## Behavior worth knowing

- Text is HTML-escaped, so `<b>` in your JSON appears as text, not markup.
- A missing field or a bad color exits with code 1 and a one-line error.
- Very long descriptions are not shrunk: keep them to about three short lines.
- Only vertical 1080×1920 is supported. Changing the size means editing the constants and the CSS.

## How this was made

The code was written with the help of an AI (Claude) and reviewed and published by a human. It was tested by rendering the examples and checking the output by eye, plus the failure cases above. There is no automated test suite.

Part of [Ghost in the Model](https://www.youtube.com/@GhostInTheModelOfficial).

## License

MIT
