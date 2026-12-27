"""Draw the journey timeline from journey.txt. Uses only the standard library."""

import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COLORS = ["#14b8a6", "#2dd4bf", "#38bdf8", "#7c5cff", "#a78bfa", "#5eead4"]
ROW, TOP, LINE_X = 78, 46, 210
LIMITS = (12, 38, 48)  # longest date, title and small text that fit in the picture
STYLE = """text{font-family:"Segoe UI",Ubuntu,Helvetica,Arial,sans-serif}
.d{font-size:22px;font-weight:700}.a{font-size:25px;font-weight:600;fill:#fff}.b{font-size:20px;fill:#b6c7d6}
.r{animation:in .7s ease-out backwards}@keyframes in{from{opacity:0;transform:translateX(24px)}}
@media(prefers-reduced-motion:reduce){.r{animation:none}}"""


def read_steps(text):
    steps = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = [part.strip() for part in line.split("|")]
        if len(parts) != 3 or not parts[0] or not parts[1]:
            sys.exit(f"journey.txt line {number}: write it as  date | title | small text")
        for part, limit in zip(parts, LIMITS):
            if len(part) > limit:
                sys.exit(f"journey.txt line {number}: '{part}' is too long (limit {limit} letters)")
        steps.append([escape(part) for part in parts])
    if not steps:
        sys.exit("journey.txt has no steps")
    return steps


def draw(steps):
    height, end = len(steps) * ROW + 36, TOP + (len(steps) - 1) * ROW
    rows = []
    for i, (date, title, detail) in enumerate(steps):
        y, color = TOP + i * ROW, COLORS[i % len(COLORS)]
        if i == len(steps) - 1:
            rows.append(f'<circle cx="{LINE_X}" cy="{y}" r="10" fill="none" stroke="{color}" stroke-width="2">'
                        '<animate attributeName="r" values="10;22" dur="1.8s" repeatCount="indefinite"/>'
                        '<animate attributeName="opacity" values=".9;0" dur="1.8s" repeatCount="indefinite"/></circle>')
        rows.append(f'<circle cx="{LINE_X}" cy="{y}" r="10" fill="{color}"/>'
                    f'<g class="r" style="animation-delay:{i * 0.5}s">'
                    f'<text x="176" y="{y + 8}" text-anchor="end" class="d" fill="{color}">{date}</text>'
                    f'<text x="246" y="{y + 2}" class="a">{title}</text>'
                    f'<text x="246" y="{y + 28}" class="b">{detail}</text></g>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 {height}" width="800" height="{height}">'
            '<title>My journey</title><defs><linearGradient id="g" x1="0" x2="1" y1="0" y2="1">'
            '<stop offset="0" stop-color="#0b1b33"/><stop offset=".55" stop-color="#12405a"/>'
            f'<stop offset="1" stop-color="#4b2fc4"/></linearGradient></defs><style>{STYLE}</style>'
            f'<rect width="800" height="{height}" rx="14" fill="url(#g)"/>'
            f'<path d="M{LINE_X} {TOP}V{end}" stroke="#fff" stroke-opacity=".18" stroke-width="4"/>'
            f'<circle cx="{LINE_X}" r="5" fill="#fff"><animate attributeName="cy" values="{TOP};{end}" dur="5s" '
            'repeatCount="indefinite"/><animate attributeName="opacity" values="0;1;1;0" dur="5s" '
            f'repeatCount="indefinite"/></circle>{"".join(rows)}</svg>\n')


if __name__ == "__main__":
    picture = draw(read_steps((ROOT / "journey.txt").read_text(encoding="utf-8-sig")))
    (ROOT / "assets" / "journey.svg").write_text(picture, encoding="utf-8")
