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
    "Node.js": "#22c55e",
    "Next.js": "#e2e8f0",
    "React": "#38bdf8",
    "Spring Boot": "#4ade80",
    "HTML": "#f43f5e",
    "CSS": "#c084fc",
    "Ballerina": "#2dd4bf",
    "Default": "#94a3b8",
}

# Frameworks & runtimes that GitHub's language detector doesn't separate
EXTRA_TECHS = ["Node.js", "Next.js", "React", "Spring Boot"]

# Languages/files you may want to hide from the chart
IGNORED_LANGS = {"Makefile", "Dockerfile", "Shell", "Batchfile", "PowerShell"}

def get_color(lang):
    return CUSTOM_COLORS.get(lang, CUSTOM_COLORS["Default"])

def github_get(url):
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Accept": "application/vnd.github+json",
        },
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())

def generate_svg(core_techs, top_langs, repo_count):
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

    # Adjust card height dynamically if you have many tech pills
    card_height = max(225, y_cursor + 52)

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

    svg = f"""<svg width="820" height="{card_height}" viewBox="0 0 820 {card_height}" fill="none" xmlns="http://www.w3.org/2000/svg">
  <!-- Left Card -->
  <rect x="0.5" y="0.5" width="398" height="{card_height - 1}" rx="12" fill="#0d1117" stroke="#30363d"/>
  <text x="24" y="34" fill="#8b949e" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="11" font-weight="700" letter-spacing="1.2">CORE TECHNOLOGIES</text>
  {pills_svg}

  <!-- Right Card -->
  <rect x="414.5" y="0.5" width="405" height="{card_height - 1}" rx="12" fill="#0d1117" stroke="#30363d"/>
  <g transform="translate(414, 0)">
    {arcs_svg}
    <text x="{cx}" y="{cy + 4}" text-anchor="middle" fill="#8b949e" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="12" font-weight="500">{len(top_langs)} langs</text>
    {legend_svg}
    <text x="24" y="{card_height - 22}" fill="#6e7681" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="11">Based on {repo_count} repos</text>
  </g>
</svg>
"""
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)

if __name__ == "__main__":
    # Fetch both owned AND collaborator repos (public + private)
    repos = github_get("https://api.github.com/user/repos?affiliation=owner,collaborator&sort=pushed&per_page=100")
    
    lang_bytes = {}
    scanned_repos = 0

    for repo in repos:
        # Skip forks unless you want forked repos included too
        if repo.get("fork"):
            continue
        
        scanned_repos += 1
        # Fetch full language breakdown (in bytes) for every repo
        repo_langs = github_get(repo["languages_url"])
        for lang, bytes_count in repo_langs.items():
            if lang not in IGNORED_LANGS:
                lang_bytes[lang] = lang_bytes.get(lang, 0) + bytes_count

    total_bytes = sum(lang_bytes.values()) or 1
    sorted_langs = sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True)

    # Merge GitHub-detected languages with your frameworks
    detected = [name for name, _ in sorted_langs]
    core_techs = list(dict.fromkeys(detected + EXTRA_TECHS))
    
    # Top 5 languages by code volume go into the Donut Chart
    top_langs = [
        {"name": name, "percentage": max(1, round((b / total_bytes) * 100))}
        for name, b in sorted_langs[:5]
    ]

    generate_svg(core_techs, top_langs, scanned_repos)
