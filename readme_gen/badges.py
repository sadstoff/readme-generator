"""Генератор значков (badges) shields.io с поддержкой 35+ технологий и GitHub-статистики."""

from __future__ import annotations

import urllib.parse
from typing import Dict, List, Tuple

# (Отображаемое имя, HEX-цвет, shields.io logo slug, цвет логотипа)
TECH_PRESETS: List[Tuple[str, str, str, str]] = [
    ("Python", "3776AB", "python", "white"),
    ("JavaScript", "F7DF1E", "javascript", "black"),
    ("TypeScript", "3178C6", "typescript", "white"),
    ("Node.js", "339933", "nodedotjs", "white"),
    ("Bun", "000000", "bun", "white"),
    ("React", "61DAFB", "react", "black"),
    ("Next.js", "000000", "nextdotjs", "white"),
    ("Vue.js", "4FC08D", "vuedotjs", "white"),
    ("Svelte", "FF3E00", "svelte", "white"),
    ("Tailwind CSS", "06B6D4", "tailwindcss", "white"),
    ("HTML5", "E34F26", "html5", "white"),
    ("CSS3", "1572B6", "css3", "white"),
    ("FastAPI", "009688", "fastapi", "white"),
    ("Django", "092E20", "django", "white"),
    ("Flask", "000000", "flask", "white"),
    ("Express", "000000", "express", "white"),
    ("Electron", "47848F", "electron", "white"),
    ("C++", "00599C", "cplusplus", "white"),
    ("C#", "239120", "csharp", "white"),
    ("Rust", "000000", "rust", "white"),
    ("Go", "00ADD8", "go", "white"),
    ("Java", "ED8B00", "openjdk", "white"),
    ("Kotlin", "7F52FF", "kotlin", "white"),
    ("Lua", "2C2D72", "lua", "white"),
    ("SQLite", "003B57", "sqlite", "white"),
    ("PostgreSQL", "4169E1", "postgresql", "white"),
    ("MongoDB", "47A248", "mongodb", "white"),
    ("Redis", "DC382D", "redis", "white"),
    ("Docker", "2496ED", "docker", "white"),
    ("GitHub Actions", "2088FF", "githubactions", "white"),
    ("PyTorch", "EE4C2C", "pytorch", "white"),
    ("Unity", "000000", "unity", "white"),
    ("Godot", "478CBF", "godotengine", "white"),
    ("Telegram Bot", "26A5E4", "telegram", "white"),
    ("Discord Bot", "5865F2", "discord", "white"),
]

TECH_LOOKUP: Dict[str, Tuple[str, str, str, str]] = {
    item[0].lower(): item for item in TECH_PRESETS
}

# Синонимы для автодетекта и свободного ввода
TECH_ALIASES: Dict[str, str] = {
    "py": "Python",
    "python3": "Python",
    "js": "JavaScript",
    "ts": "TypeScript",
    "node": "Node.js",
    "nodejs": "Node.js",
    "next": "Next.js",
    "nextjs": "Next.js",
    "vue": "Vue.js",
    "tailwind": "Tailwind CSS",
    "tailwindcss": "Tailwind CSS",
    "html": "HTML5",
    "css": "CSS3",
    "cpp": "C++",
    "csharp": "C#",
    "dotnet": "C#",
    "golang": "Go",
    "postgres": "PostgreSQL",
    "mongo": "MongoDB",
    "torch": "PyTorch",
    "aiogram": "Telegram Bot",
    "pytelegrambotapi": "Telegram Bot",
    "python-telegram-bot": "Telegram Bot",
    "discord.py": "Discord Bot",
    "discord.js": "Discord Bot",
}

STATUS_OPTIONS: List[Tuple[str, str, str]] = [
    ("Active", "Активен", "brightgreen"),
    ("In Development", "В разработке", "yellow"),
    ("Beta", "Бета", "orange"),
    ("Stable", "Стабильный", "blue"),
    ("Archived", "Архив", "lightgrey"),
]

LICENSE_OPTIONS: List[str] = [
    "MIT",
    "Apache-2.0",
    "GPL-3.0",
    "BSD-3-Clause",
    "MPL-2.0",
    "Unlicense",
    "None",
]

BADGE_STYLES: List[Tuple[str, str]] = [
    ("for-the-badge", "Крупные (for-the-badge)"),
    ("flat-square", "Плоские квадратные (flat-square)"),
    ("flat", "Классические (flat)"),
    ("plastic", "Объёмные (plastic)"),
]


def escape_badge(text: str) -> str:
    """Экранирует спецсимволы для URL shields.io."""
    escaped = text.replace("-", "--").replace("_", "__")
    return urllib.parse.quote(escaped, safe="")


def normalize_tech_name(raw: str) -> str:
    """Нормализует название технологии по таблице алиасов и пресетов."""
    cleaned = raw.strip()
    key = cleaned.lower()
    if key in TECH_LOOKUP:
        return TECH_LOOKUP[key][0]
    if key in TECH_ALIASES:
        return TECH_ALIASES[key]
    return cleaned


def make_static_badge(label: str, value: str, color: str, style: str = "for-the-badge") -> str:
    url = (
        f"https://img.shields.io/badge/"
        f"{escape_badge(label)}-{escape_badge(value)}-{color}?style={style}"
    )
    return f"![{label}]({url})"


def make_tech_badge(tech: str, style: str = "for-the-badge") -> str:
    canonical = normalize_tech_name(tech)
    key = canonical.lower()
    if key in TECH_LOOKUP:
        label, color, logo, logo_color = TECH_LOOKUP[key]
        url = (
            f"https://img.shields.io/badge/{escape_badge(label)}-{color}"
            f"?style={style}&logo={logo}&logoColor={logo_color}"
        )
        return f"![{label}]({url})"
    url = f"https://img.shields.io/badge/{escape_badge(canonical)}-555555?style={style}"
    return f"![{canonical}]({url})"


def make_github_badges(user: str, repo: str, style: str = "for-the-badge") -> List[str]:
    if not user or not repo:
        return []
    repo_url = f"https://github.com/{user}/{repo}"
    return [
        f"[![GitHub Stars](https://img.shields.io/github/stars/{user}/{repo}?style={style}&color=yellow)]({repo_url}/stargazers)",
        f"[![GitHub Issues](https://img.shields.io/github/issues/{user}/{repo}?style={style})]({repo_url}/issues)",
        f"[![Last Commit](https://img.shields.io/github/last-commit/{user}/{repo}?style={style})]({repo_url}/commits)",
    ]
