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


def metric_badge(label: str, value: int, color: str, logo: str) -> str:
    badge_label = urllib.parse.quote(label.replace(" ", "_"), safe="")
    return (
        f'<img src="https://img.shields.io/badge/{badge_label}-{value}-{color}'
        f'?style=for-the-badge&logo={logo}&logoColor=white" '
        f'alt="{label}: {value}">'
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
    badges = [
        metric_badge("Repository Publik", len(data), "0A66C2", "github"),
        metric_badge("Proyek Bersource", projects_with_source, "16A34A", "git"),
        metric_badge("Teknologi", len(all_technologies), "7C3AED", "stackblitz"),
        metric_badge("Proyek Mobile", mobile_projects, "02569B", "flutter"),
        metric_badge("Proyek Web", web_projects, "E34F26", "googlechrome"),
    ]
    return "\n".join(
        [STATS_START, '<div align="center">', "", *badges, "", "</div>", STATS_END]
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
