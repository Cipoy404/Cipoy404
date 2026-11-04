from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


USERNAME = os.environ.get("PROFILE_USERNAME", "Cipoy404")
README_PATH = Path(__file__).resolve().parents[1] / "README.md"
STATS_ASSET_PATH = README_PATH.parent / "assets" / "profile-overview.svg"
TECH_START = "<!-- AUTO-TECH:START -->"
TECH_END = "<!-- AUTO-TECH:END -->"
STATS_START = "<!-- AUTO-STATS:START -->"
STATS_END = "<!-- AUTO-STATS:END -->"
PROJECTS_START = "<!-- AUTO-PROJECTS:START -->"
PROJECTS_END = "<!-- AUTO-PROJECTS:END -->"

TECH_ORDER = [
    "Flutter", "Dart", "Node.js", "TypeScript", "JavaScript", "HTML", "CSS",
    "Python", "Java", "Kotlin", "PHP", "Go", "Rust", "C#", "C++", "C", "SQL",
]
TECH_STYLE = {
    "Flutter": ("02569B", "flutter", "white"),
    "Dart": ("0175C2", "dart", "white"),
    "Node.js": ("339933", "nodedotjs", "white"),
    "TypeScript": ("3178C6", "typescript", "white"),
    "JavaScript": ("F7DF1E", "javascript", "black"),
    "HTML": ("E34F26", "html5", "white"),
    "CSS": ("1572B6", "css3", "white"),
    "Python": ("3776AB", "python", "white"),
    "Java": ("ED8B00", "openjdk", "white"),
    "Kotlin": ("7F52FF", "kotlin", "white"),
    "PHP": ("777BB4", "php", "white"),
    "Go": ("00ADD8", "go", "white"),
    "Rust": ("000000", "rust", "white"),
    "C#": ("512BD4", "dotnet", "white"),
    "C++": ("00599C", "cplusplus", "white"),
    "C": ("A8B9CC", "c", "black"),
    "SQL": ("4479A1", "mysql", "white"),
}
IGNORED_PARTS = {
    ".dart_tool", ".git", ".gradle", ".idea", "build", "coverage",
    "node_modules", "pods", "vendor",
}


def github_api(path: str):
    token = os.environ.get("GITHUB_TOKEN")
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-updater",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(f"https://api.github.com{path}", headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def public_repositories() -> list[dict]:
    repos = github_api(
        f"/users/{USERNAME}/repos?type=owner&sort=pushed&direction=desc&per_page=100"
    )
    return [
        repo
        for repo in repos
        if not repo["fork"]
        and not repo["archived"]
        and repo["name"].casefold() != USERNAME.casefold()
    ]


def repository_paths(repository: dict) -> list[str]:
    repo = urllib.parse.quote(repository["name"], safe="")
    branch = urllib.parse.quote(repository["default_branch"], safe="")
    try:
        tree = github_api(f"/repos/{USERNAME}/{repo}/git/trees/{branch}?recursive=1")
    except urllib.error.HTTPError as error:
        if error.code in {404, 409}:
            return []
        raise
    return [item["path"] for item in tree.get("tree", []) if item["type"] == "blob"]


def detect_technologies(paths: list[str]) -> list[str]:
    normalized = [path.replace("\\", "/") for path in paths]
    is_flutter = any(path.casefold().endswith("pubspec.yaml") for path in normalized)
    detected: set[str] = set()
    if is_flutter:
        detected.update({"Flutter", "Dart"})

    for path in normalized:
        parts = path.casefold().split("/")
        if any(part in IGNORED_PARTS for part in parts):
            continue
        if is_flutter and any(
            part in {"android", "ios", "linux", "macos", "windows", "web"}
            for part in parts[:-1]
        ):
            continue

        filename = parts[-1]
        suffix = Path(filename).suffix
        if filename == "package.json":
            detected.add("Node.js")
        if suffix == ".dart":
            detected.add("Dart")
        elif suffix in {".js", ".mjs", ".cjs"}:
            detected.add("JavaScript")
        elif suffix in {".ts", ".tsx"}:
            detected.add("TypeScript")
        elif suffix in {".html", ".htm"}:
            detected.add("HTML")
        elif suffix == ".css":
            detected.add("CSS")
        elif suffix == ".py":
            detected.add("Python")
        elif suffix == ".java":
            detected.add("Java")
        elif suffix in {".kt", ".kts"}:
            detected.add("Kotlin")
        elif suffix == ".php":
            detected.add("PHP")
        elif suffix == ".go":
            detected.add("Go")
        elif suffix == ".rs":
            detected.add("Rust")
        elif suffix == ".cs":
            detected.add("C#")
        elif suffix in {".cpp", ".cc", ".cxx"}:
            detected.add("C++")
        elif suffix == ".c":
            detected.add("C")
        elif suffix == ".sql":
            detected.add("SQL")

    return [technology for technology in TECH_ORDER if technology in detected]


def repository_data(repositories: list[dict]) -> list[tuple[dict, list[str]]]:
    return [(repository, detect_technologies(repository_paths(repository))) for repository in repositories]


def clean_table_text(value: str | None, fallback: str) -> str:
    text = (value or fallback).replace("|", "\\|")
    return " ".join(text.split())


def technology_badge(technology: str) -> str:
    color, logo, logo_color = TECH_STYLE[technology]
    label = urllib.parse.quote(technology, safe="")
    return (
        f'<img src="https://img.shields.io/badge/{label}-{color}'
        f'?style=for-the-badge&logo={logo}&logoColor={logo_color}" '
        f'alt="{technology}">'
    )


def render_technologies(data: list[tuple[dict, list[str]]]) -> str:
    detected = {technology for _, technologies in data for technology in technologies}
    badges = [technology_badge(technology) for technology in TECH_ORDER if technology in detected]
    return "\n".join(
        [TECH_START, '<div align="center">', "", *badges, "", "</div>", TECH_END]
    )


def render_stats(data: list[tuple[dict, list[str]]]) -> str:
    all_technologies = {technology for _, technologies in data for technology in technologies}
    projects_with_source = sum(bool(technologies) for _, technologies in data)
    mobile_projects = sum("Flutter" in technologies for _, technologies in data)
    web_projects = sum(
        bool({"HTML", "CSS", "JavaScript", "TypeScript"} & set(technologies))
        and "Flutter" not in technologies
        for _, technologies in data
    )
    metrics = [
        ("REPOSITORY PUBLIK", len(data), "#3B82F6"),
        ("PROYEK BERSOURCE", projects_with_source, "#22C55E"),
        ("TEKNOLOGI", len(all_technologies), "#A855F7"),
        ("PROYEK MOBILE", mobile_projects, "#06B6D4"),
        ("PROYEK WEB", web_projects, "#F97316"),
    ]
    cards = []
    for index, (label, value, color) in enumerate(metrics):
        x = 35 + index * 168
        cards.append(
            f'''<g transform="translate({x},112)">
  <rect width="150" height="105" rx="14" fill="#111C36" stroke="#243456"/>
  <rect width="5" height="105" rx="3" fill="{color}"/>
  <text x="22" y="46" fill="#F8FAFC" font-size="31" font-weight="700">{value}</text>
  <text x="22" y="76" fill="#94A3B8" font-size="11" font-weight="600" letter-spacing="0.7">{label}</text>
</g>'''
        )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="260" viewBox="0 0 900 260" role="img" aria-labelledby="title desc">
<title id="title">Ringkasan statistik proyek GitHub Heldi Irwansah</title>
<desc id="desc">Statistik otomatis repository publik, proyek bersource, teknologi, proyek mobile, dan proyek web.</desc>
<defs>
  <linearGradient id="background" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#071225"/>
    <stop offset="1" stop-color="#101B35"/>
  </linearGradient>
  <linearGradient id="accent" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#3B82F6"/>
    <stop offset="0.5" stop-color="#8B5CF6"/>
    <stop offset="1" stop-color="#06B6D4"/>
  </linearGradient>
</defs>
<rect x="1" y="1" width="898" height="258" rx="20" fill="url(#background)" stroke="#243456" stroke-width="2"/>
<rect x="35" y="30" width="60" height="5" rx="2.5" fill="url(#accent)"/>
<text x="35" y="70" fill="#F8FAFC" font-family="Segoe UI,Arial,sans-serif" font-size="25" font-weight="700">GitHub Portfolio Overview</text>
<text x="35" y="94" fill="#94A3B8" font-family="Segoe UI,Arial,sans-serif" font-size="13">Data diperbarui otomatis dari source code repository publik Cipoy404</text>
<g font-family="Segoe UI,Arial,sans-serif">
{''.join(cards)}
</g>
<text x="865" y="241" text-anchor="end" fill="#64748B" font-family="Segoe UI,Arial,sans-serif" font-size="11">HELDI IRWANSAH · DEVELOPER PROFILE</text>
</svg>
'''
    STATS_ASSET_PATH.parent.mkdir(parents=True, exist_ok=True)
    with STATS_ASSET_PATH.open("w", encoding="utf-8", newline="\n") as asset:
        asset.write(svg)
    return "\n".join(
        [
            STATS_START,
            '<div align="center">',
            "",
            '<img width="100%" src="./assets/profile-overview.svg" alt="Ringkasan statistik proyek GitHub Heldi Irwansah">',
            "",
            "</div>",
            STATS_END,
        ]
    )


def render_projects(data: list[tuple[dict, list[str]]]) -> str:
    rows = []
    for repository, technologies in data:
        if not technologies:
            continue
        name = repository["name"]
        description = clean_table_text(
            repository.get("description"), "Proyek GitHub oleh Heldi Irwansah."
        )
        language = ", ".join(technologies) or "—"
        rows.append(
            f"| [{name}]({repository['html_url']}) | {description} | {language} |"
        )
    return "\n".join(
        [
            PROJECTS_START,
            "| Proyek | Deskripsi | Teknologi |",
            "|---|---|---|",
            *rows,
            PROJECTS_END,
        ]
    )


def replace_section(content: str, start: str, end: str, replacement: str) -> str:
    pattern = rf"{re.escape(start)}.*?{re.escape(end)}"
    updated, count = re.subn(pattern, replacement, content, flags=re.DOTALL)
    if count != 1:
        raise RuntimeError(f"Marker section not found or duplicated: {start}")
    return updated


def main() -> None:
    repositories = public_repositories()
    data = repository_data(repositories)
    content = README_PATH.read_text(encoding="utf-8")
    content = replace_section(content, TECH_START, TECH_END, render_technologies(data))
    content = replace_section(content, STATS_START, STATS_END, render_stats(data))
    content = replace_section(
        content,
        PROJECTS_START,
        PROJECTS_END,
        render_projects(data),
    )
    with README_PATH.open("w", encoding="utf-8", newline="\n") as readme:
        readme.write(content.rstrip() + "\n")


if __name__ == "__main__":
    main()
