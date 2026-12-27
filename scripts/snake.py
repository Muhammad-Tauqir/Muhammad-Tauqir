"""Draw a snake that eats the contribution graph. Uses only the standard library."""

import json
import os
import urllib.request
from collections import deque
from pathlib import Path

USER = os.environ.get("PROFILE_USER", "Muhammad-Tauqir")
OUT = Path(__file__).resolve().parent.parent / "assets"
THEMES = {
    "light": {"empty": "#ebedf0", "levels": ["#99e9e0", "#2dc7b8", "#7c5cff", "#4b2fc4"],
              "snake": "#0f766e", "bar": "#7c5cff"},
    "dark": {"empty": "#161b22", "levels": ["#0f4f4a", "#14b8a6", "#7c5cff", "#b8a6ff"],
             "snake": "#5eead4", "bar": "#a78bfa"},
}
LEVEL_STARTS = (1, 5, 20, 100)  # contributions in a day needed for each colour
QUERY = """query($login: String!) { user(login: $login) { contributionsCollection {
  contributionCalendar { weeks { contributionDays { weekday contributionCount } } } } } }"""
CELL, SIZE, LENGTH, STEP = 16, 12, 5, 0.13  # pixels, pixels, segments, seconds per move


def load_grid() -> tuple[dict, int]:
    body = json.dumps({"query": QUERY, "variables": {"login": USER}}).encode()
    headers = {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": USER}
    request = urllib.request.Request("https://api.github.com/graphql", body, headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.load(response)
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    grid = {}
    for x, week in enumerate(weeks):
        for day in week["contributionDays"]:
            grid[x, day["weekday"]] = sum(day["contributionCount"] >= n for n in LEVEL_STARTS)
    return grid, len(weeks)


def find_path(start, goals, blocked, width):
    """Shortest way to the nearest goal without crossing the snake's own body."""
    queue, came = deque([start]), {start: None}
    while queue:
        spot = queue.popleft()
        if spot in goals:
            path = []
            while spot != start:
                path.append(spot)
                spot = came[spot]
            return path[::-1]
        x, y = spot
        for step in ((x + 1, y), (x, y + 1), (x, y - 1), (x - 1, y)):
            inside = -LENGTH <= step[0] <= width + LENGTH and -1 <= step[1] <= 7
            if inside and step not in came and step not in blocked:
                came[step] = spot
                queue.append(step)
    return []


def plan(grid, width):
    """Every position of the head, and the move at which each square is eaten."""
    route = [(x, -1) for x in range(-LENGTH, 0)]
    food, eaten = {spot for spot, level in grid.items() if level}, {}
    while food:
        path = find_path(route[-1], food, set(route[-LENGTH:-1]), width)
        if not path:
            break
        for spot in path:
            route.append(spot)
            if spot in food:
                food.discard(spot)
                eaten[spot] = len(route) - 1
    exit_path = find_path(route[-1], {(width + LENGTH, -1)}, set(route[-LENGTH:-1]), width)
    return route + exit_path, eaten


def corners(track):
    """Keep only the points where the direction changes. Straight moves are interpolated."""
    kept = [(0, track[0])]
    for i in range(1, len(track) - 1):
        (ax, ay), (bx, by), (cx, cy) = track[i - 1 : i + 2]
        if (bx - ax, by - ay) != (cx - bx, cy - by):
            kept.append((i, track[i]))
    return [*kept, (len(track) - 1, track[-1])]


def draw(theme, grid, width, route, eaten):
    colors, last = THEMES[theme], len(route) - 1
    seconds = last * STEP
    left, top, inset = 16, 24, (CELL - SIZE) / 2
    total_w, total_h = width * CELL + 2 * left, 7 * CELL + 52
    css, shapes = [], []
    for (x, y), level in sorted(grid.items()):
        fill, extra = (colors["levels"][level - 1] if level else colors["empty"]), ""
        if (x, y) in eaten:
            at = eaten[x, y] / last * 100
            css.append(f"@keyframes e{x}_{y}{{0%,{at:.2f}%{{fill:{fill}}}"
                       f"{at + 0.05:.2f}%,100%{{fill:{colors['empty']}}}}}")
            extra = f' style="animation:e{x}_{y} {seconds:.1f}s linear infinite"'
        shapes.append(f'<rect x="{left + x * CELL + inset:g}" y="{top + y * CELL + inset:g}" '
                      f'width="{SIZE}" height="{SIZE}" rx="3" fill="{fill}"{extra}/>')
    for part in reversed(range(LENGTH)):
        track = [(route[0][0] - part + i, -1) for i in range(part)] + route[: last + 1 - part]
        frames = "".join(f"{i / last * 100:.2f}%{{transform:translate({left + x * CELL}px,"
                         f"{top + y * CELL}px)}}" for i, (x, y) in corners(track))
        css.append(f"@keyframes s{part}{{{frames}}}")
        size = 14 - part * 1.4
        gap, eye = (CELL - size) / 2, ""
        if part == 0:
            eye = '<circle cx="6" cy="6" r="1.5" fill="#fff"/><circle cx="10" cy="6" r="1.5" fill="#fff"/>'
        shapes.append(f'<g style="transform:translate({left + (LENGTH - part) * CELL}px,{top - CELL}px);animation:s{part} {seconds:.1f}s linear infinite">'
                      f'<rect x="{gap:g}" y="{gap:g}" width="{size:g}" height="{size:g}" rx="4.5" '
                      f'fill="{colors["snake"]}"/>{eye}</g>')
    bar_y, bar_w = top + 7 * CELL + 12, width * CELL
    css.append("@keyframes bar{from{transform:scaleX(0)}to{transform:scaleX(1)}}"
               "@media(prefers-reduced-motion:reduce){*{animation:none!important}}")
    shapes.append(f'<rect x="{left}" y="{bar_y}" width="{bar_w}" height="5" rx="2.5" fill="{colors["empty"]}"/>'
                  f'<rect x="{left}" y="{bar_y}" width="{bar_w}" height="5" rx="2.5" fill="{colors["bar"]}" '
                  f'style="transform-origin:{left}px 0;animation:bar {seconds:.1f}s linear infinite"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_w} {total_h}" '
            f'width="{total_w}" height="{total_h}"><title>My GitHub contributions</title>'
            f'<style>{"".join(css)}</style>{"".join(shapes)}</svg>\n')


def main():
    grid, width = load_grid()
    route, eaten = plan(grid, width)
    OUT.mkdir(exist_ok=True)
    for theme in THEMES:
        (OUT / f"snake-{theme}.svg").write_text(draw(theme, grid, width, route, eaten), encoding="utf-8")
    print(f"{len(eaten)} active days, {len(route)} moves")


if __name__ == "__main__":
    main()
