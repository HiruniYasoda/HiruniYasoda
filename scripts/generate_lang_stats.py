import os
import math
import urllib.request
import json

TOKEN = os.environ.get("GH_STATS_TOKEN")
OUTPUT_PATH = "assets/lang-stats.svg"

# Customize your 6-digit hex colors here!
CUSTOM_COLORS = {
    "TypeScript": "#a855f7",
    "JavaScript": "#facc15",
    "Python": "#38bdf8",
    "Java": "#f59e0b",
    "PHP": "#818cf8",
    "C#": "#10b981",
    "C": "#6b7280",
    "C++": "#ec4899",
    "HTML": "#f43f5e",
    "CSS": "#c084fc",
    "Ballerina": "#2dd4bf",
    "Default": "#94a3b8",
}

def get_color(lang):
    return CUSTOM_COLORS.get(lang, CUSTOM_COLORS["Default"])

def fetch_repos():
    url = "https://api.github.com/user/repos?affiliation=owner&sort=pushed&per_page=20"
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Accept": "application/vnd.github+json",
        },
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())

def generate_svg(core_techs, top_langs):
    # --- LEFT CARD: CORE TECHNOLOGIES PILLS ---
    pills_svg = ""
    x_cursor = 24
    y_cursor = 58
    card_width = 390

    for tech in core_techs:
        color = get_color(tech)
        pill_w = len(tech) * 7.5 + 34
        if x_cursor + pill_w > card_width - 20:
            x_cursor = 24
            y_cursor += 36

        pills_svg += f"""
        <g transform="translate({x_cursor}, {y_cursor})">
          <rect width="{pill_w}" height="26" rx="13" fill="{color}" fill-opacity="0.14" stroke="{color}" stroke-opacity="0.45" stroke-width="1"/>
          <circle cx="13" cy="13" r="4" fill="{color}"/>
          <text x="24" y="17" fill="{color}" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="12" font-weight="600">{tech}</text>
        </g>
        """
        x_cursor += pill_w + 10

    # --- RIGHT CARD: DONUT CHART & LEGEND ---
    cx, cy, r = 85, 105, 42
    circumference = 2 * math.pi * r
    total_pct = sum(item["percentage"] for item in top_langs) or 1
    cumulative = 0
    arcs_svg = ""
    legend_svg = ""

    for idx, item in enumerate(top_langs):
        color = get_color(item["name"])
        frac = item["percentage"] / total_pct
        stroke_len = frac * circumference
        offset = -(cumulative / total_pct) * circumference
        cumulative += item["percentage"]

        arcs_svg += f"""
        <circle cx="{cx}" cy="{cy}" r="{r}" fill="transparent"
                stroke="{color}" stroke-width="14"
                stroke-dasharray="{stroke_len:.2f} {circumference:.2f}"
                stroke-dashoffset="{offset:.2f}"
                transform="rotate(-90 {cx} {cy})"/>
        """

        row_y = 54 + idx * 24
        legend_svg += f"""
        <g transform="translate(165, {row_y})">
          <circle cx="6" cy="-4" r="5" fill="{color}"/>
          <text x="18" y="0" fill="#e6edf3" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="13" font-weight="500">{item['name']}</text>
          <text x="200" y="0" text-anchor="end" fill="#8b949e" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12">{item['percentage']}%</text>
        </g>
        """

    svg = f"""<svg width="820" height="225" viewBox="0 0 820 225" fill="none" xmlns="http://www.w3.org/2000/svg">
  <!-- Left Card -->
  <rect x="0.5" y="0.5" width="398" height="224" rx="12" fill="#0d1117" stroke="#30363d"/>
  <text x="24" y="34" fill="#8b949e" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="11" font-weight="700" letter-spacing="1.2">CORE TECHNOLOGIES</text>
  {pills_svg}

  <!-- Right Card -->
  <rect x="414.5" y="0.5" width="405" height="224" rx="12" fill="#0d1117" stroke="#30363d"/>
  <g transform="translate(414, 0)">
    {arcs_svg}
    <text x="{cx}" y="{cy + 4}" text-anchor="middle" fill="#8b949e" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="12" font-weight="500">{len(top_langs)} langs</text>
    {legend_svg}
    <text x="24" y="202" fill="#6e7681" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="11">Based on top 20 repos</text>
  </g>
</svg>
"""
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)

if __name__ == "__main__":
    repos = fetch_repos()
    counts = {}
    total = 0
    for repo in repos:
        if not repo.get("fork") and repo.get("language"):
            lang = repo["language"]
            counts[lang] = counts.get(lang, 0) + 1
            total += 1

    sorted_langs = sorted(counts.items(), key=lambda x: x[1], reverse=True)
    core_techs = [name for name, _ in sorted_langs]
    top_langs = [
        {"name": name, "percentage": round((count / total) * 100)}
        for name, count in sorted_langs[:5]
    ]
    generate_svg(core_techs, top_langs)
