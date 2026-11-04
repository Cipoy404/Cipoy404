from __future__ import annotations

import json
import os
import re
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path


USERNAME = os.environ.get("PROFILE_USERNAME", "Cipoy404")
README_PATH = Path(__file__).resolve().parents[1] / "README.md"
LANGUAGES_START = "<!-- AUTO-LANGUAGES:START -->"
LANGUAGES_END = "<!-- AUTO-LANGUAGES:END -->"
PROJECTS_START = "<!-- AUTO-PROJECTS:START -->"
PROJECTS_END = "<!-- AUTO-PROJECTS:END -->"

LANGUAGE_STYLE = {
    "Dart": ("0175C2", "dart", "white"),
    "JavaScript": ("F7DF1E", "javascript", "black"),
    "TypeScript": ("3178C6", "typescript", "white"),
    "HTML": ("E34F26", "html5", "white"),
    "CSS": ("1572B6", "css3", "white"),
    "Python": ("3776AB", "python", "white"),
    "Kotlin": ("7F52FF", "kotlin", "white"),
    "Java": ("ED8B00", "openjdk", "white"),
    "Swift": ("F05138", "swift", "white"),
    "C++": ("00599C", "cplusplus", "white"),
    "C": ("A8B9CC", "c", "black"),
    "CMake": ("064F8C", "cmake", "white"),
    "Shell": ("4EAA25", "gnubash", "white"),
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


def language_totals(repositories: list[dict]) -> Counter[str]:
    totals: Counter[str] = Counter()
    for repository in repositories:
        languages = github_api(
            f"/repos/{USERNAME}/{urllib.parse.quote(repository['name'])}/languages"
        )
        totals.update(languages)
    return totals


def language_badge(language: str) -> str:
    color, logo, logo_color = LANGUAGE_STYLE.get(
        language, ("334155", "github", "white")
    )
    label = urllib.parse.quote(language, safe="")
    return (
        f'<img src="https://img.shields.io/badge/{label}-{color}'
        f'?style=for-the-badge&logo={logo}&logoColor={logo_color}" '
        f'alt="{language}">'
    )


def render_languages(totals: Counter[str]) -> str:
    badges = [language_badge(name) for name, _ in totals.most_common()]
    return "\n".join(
        [
            LANGUAGES_START,
            '<div align="center">',
            "",
            *badges,
            "",
            "</div>",
            LANGUAGES_END,
        ]
    )


def clean_table_text(value: str | None, fallback: str) -> str:
    text = (value or fallback).replace("|", "\\|")
    return " ".join(text.split())


def project_technology(repository: dict) -> str:
    topics = {topic.casefold() for topic in repository.get("topics", [])}
    if "flutter" in topics or "dart" in topics:
        return "Flutter, Dart"
    return repository.get("language") or "—"


def render_projects(repositories: list[dict]) -> str:
    rows = []
    for repository in repositories:
        name = repository["name"]
        description = clean_table_text(
            repository.get("description"), "Proyek GitHub oleh Heldi Irwansah."
        )
        language = project_technology(repository)
        rows.append(
            f"| [{name}]({repository['html_url']}) | {description} | {language} |"
        )
    return "\n".join(
        [
            PROJECTS_START,
            "| Proyek | Deskripsi | Bahasa Utama |",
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
    totals = language_totals(repositories)
    content = README_PATH.read_text(encoding="utf-8")
    content = replace_section(
        content,
        LANGUAGES_START,
        LANGUAGES_END,
        render_languages(totals),
    )
    content = replace_section(
        content,
        PROJECTS_START,
        PROJECTS_END,
        render_projects(repositories),
    )
    with README_PATH.open("w", encoding="utf-8", newline="\n") as readme:
        readme.write(content.rstrip() + "\n")


if __name__ == "__main__":
    main()
