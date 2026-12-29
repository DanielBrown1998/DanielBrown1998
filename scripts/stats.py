"""Gera assets/stats-{light,dark}.svg com dados públicos do GitHub, nas cores do design system."""
import base64, datetime as dt, html, json, os, re, urllib.request
from collections import Counter
from pathlib import Path

USER = "DanielBrown1998"
ASSETS = Path(__file__).resolve().parent.parent / "assets"
THEMES = {
    "light": dict(bg="#fbfbf9", ink="#383b52", muted="#5a5e78", line="#e2e2ee", accent="#4a49e0"),
    "dark": dict(bg="#1b1c27", ink="#ececf6", muted="#a9adc6", line="#383b52", accent="#8f8eff"),
}


def get(url, api=False):
    headers = {"User-Agent": USER}
    if api and os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return r.read().decode()


def fetch():
    repos, page = [], 1
    while True:
        batch = json.loads(get(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}", True))
        repos += batch
        if len(batch) < 100:
            break
        page += 1
    own = [r for r in repos if not r["fork"]]

    cal = get(f"https://github.com/users/{USER}/contributions")
    dates = dict((i, d) for d, i in re.findall(r'data-date="([\d-]+)" id="([^"]+)"', cal))
    days = {}
    for cell, text in re.findall(r'<tool-tip[^>]*?for="(contribution-day-component[^"]+)"[^>]*>([^<]+)<', cal):
        n = re.match(r"\s*([\d,]+) contribution", text)
        days[dates[cell]] = int(n[1].replace(",", "")) if n else 0
    if not days:
        raise SystemExit("Calendário de contribuições não reconhecido; SVGs mantidos.")
    counts = [days[d] for d in sorted(days)]

    best = run = 0
    for c in counts:
        run = run + 1 if c else 0
        best = max(best, run)

    return dict(
        total=sum(counts),
        active=sum(1 for c in counts if c),
        best=best,
        repos=len(own),
        weeks=[sum(counts[i:i + 7]) for i in range(0, len(counts), 7)],
        langs=Counter(r["language"] for r in own if r["language"]).most_common(5),
    )


def font(name, file):
    data = base64.b64encode((ASSETS / "fonts" / file).read_bytes()).decode()
    return f"@font-face{{font-family:'{name}';src:url(data:font/woff2;base64,{data}) format('woff2')}}"


def svg(s, t):
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="360" viewBox="0 0 900 360" role="img">',
        "<style>" + font("B", "bebas-neue-latin-400-normal.woff2") + font("O", "open-sans-latin-400-normal.woff2")
        + f"text{{font-family:O,sans-serif;font-size:14px;fill:{t['muted']}}}.n{{font-family:B,Impact,sans-serif;font-size:46px;fill:{t['accent']}}}"
        + f".h{{font-family:B,Impact,sans-serif;font-size:24px;fill:{t['ink']}}}</style>",
        f'<rect x=".5" y=".5" width="899" height="359" rx="8" fill="{t["bg"]}" stroke="{t["line"]}"/>',
    ]
    tiles = [(s["total"], "contributions in the last year"), (s["active"], "active days"),
             (s["best"], "day longest streak"), (s["repos"], "public repositories")]
    for i, (n, label) in enumerate(tiles):
        x = 32 + i * 218
        out.append(f'<text class="n" x="{x}" y="66">{n:,}</text><text x="{x}" y="90">{label}</text>')
    out.append(f'<path d="M32 114H868" stroke="{t["line"]}"/><text class="h" x="32" y="150">Weekly activity</text>')
    top, w = max(s["weeks"]) or 1, 500 / len(s["weeks"])
    for i, v in enumerate(s["weeks"]):
        h = max(2, 150 * v / top)
        out.append(f'<rect x="{32 + i * w:.1f}" y="{326 - h:.1f}" width="{w - 3:.1f}" height="{h:.1f}" rx="1.5" fill="{t["accent"]}"><title>{v}</title></rect>')
    out.append('<text class="h" x="580" y="150">Main language per repository</text>')
    biggest = s["langs"][0][1] if s["langs"] else 1
    for i, (name, n) in enumerate(s["langs"]):
        y = 178 + i * 34
        out.append(f'<text x="580" y="{y}">{html.escape(name)}</text><text x="868" y="{y}" text-anchor="end">{n}</text>'
                   f'<rect x="580" y="{y + 7}" width="{288 * n / biggest:.1f}" height="5" rx="2.5" fill="{t["accent"]}"/>')
    out.append(f'<text x="32" y="348" style="font-size:11px">Updated {dt.date.today():%d %b %Y}</text></svg>')
    return "".join(out)


if __name__ == "__main__":
    data = fetch()
    for name, theme in THEMES.items():
        (ASSETS / f"stats-{name}.svg").write_text(svg(data, theme), encoding="utf-8")
    print(data["total"], data["active"], data["best"], data["repos"], data["langs"])
