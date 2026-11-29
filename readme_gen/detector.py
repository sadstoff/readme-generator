"""Автоопределение метаданных проекта по его папке (git, package.json, pyproject.toml, LICENSE и др.)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Set, Tuple

from .badges import normalize_tech_name

try:
    import tomllib  # Python 3.11+
except ImportError:
    tomllib = None  # type: ignore[assignment]


@dataclass
class DetectedProject:
    name: str = ""
    description: str = ""
    version: str = ""
    author: str = ""
    github_user: str = ""
    github_repo: str = ""
    license_name: str = ""
    tech_stack: List[str] = field(default_factory=list)
    install_cmd: str = ""
    run_cmd: str = ""
    test_cmd: str = ""
    sources: List[str] = field(default_factory=list)


def _add_unique(items: List[str], seen: Set[str], value: str) -> None:
    norm = normalize_tech_name(value)
    key = norm.lower()
    if norm and key not in seen:
        seen.add(key)
        items.append(norm)


def _parse_github_url(url: str) -> Tuple[str, str]:
    """Извлекает (user, repo) из HTTPS или SSH GitHub URL."""
    patterns = [
        r"github\.com[:/](?P<user>[^/\s]+)/(?P<repo>[^/\s]+?)(?:\.git)?$",
    ]
    for pat in patterns:
        m = re.search(pat, url.strip())
        if m:
            return m.group("user"), m.group("repo")
    return "", ""


def _detect_git(root: Path, res: DetectedProject) -> None:
    git_cfg = root / ".git" / "config"
    if not git_cfg.is_file():
        return
    try:
        text = git_cfg.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return
    m_url = re.search(r"url\s*=\s*(.+)", text)
    if m_url:
        user, repo = _parse_github_url(m_url.group(1))
        if user and repo:
            res.github_user = res.github_user or user
            res.github_repo = res.github_repo or repo
            res.sources.append(".git/config")


def _detect_license(root: Path, res: DetectedProject) -> None:
    for fname in ("LICENSE", "LICENSE.md", "LICENSE.txt"):
        p = root / fname
        if not p.is_file():
            continue
        try:
            head = p.read_text(encoding="utf-8", errors="ignore")[:1500].lower()
        except OSError:
            continue
        if "mit license" in head or "permission is hereby granted, free of charge" in head:
            res.license_name = res.license_name or "MIT"
        elif "apache license" in head and "version 2.0" in head:
            res.license_name = res.license_name or "Apache-2.0"
        elif "gnu general public license" in head:
            res.license_name = res.license_name or "GPL-3.0"
        elif "bsd 3-clause" in head or "redistribution and use in source and binary forms" in head:
            res.license_name = res.license_name or "BSD-3-Clause"
        elif "unlicense" in head:
            res.license_name = res.license_name or "Unlicense"
        if res.license_name:
            res.sources.append(fname)
        break


def _detect_package_json(root: Path, res: DetectedProject, seen: Set[str]) -> None:
    pkg_path = root / "package.json"
    if not pkg_path.is_file():
        return
    try:
        data = json.loads(pkg_path.read_text(encoding="utf-8", errors="ignore"))
    except (OSError, json.JSONDecodeError):
        return

    res.sources.append("package.json")
    if isinstance(data.get("name"), str) and not res.name:
        res.name = data["name"]
    if isinstance(data.get("description"), str) and not res.description:
        res.description = data["description"]
    if isinstance(data.get("version"), str) and not res.version:
        res.version = data["version"]
    if isinstance(data.get("license"), str) and not res.license_name:
        res.license_name = data["license"]

    author = data.get("author")
    if isinstance(author, str) and not res.author:
        res.author = author.split("<")[0].strip()
    elif isinstance(author, dict) and isinstance(author.get("name"), str) and not res.author:
        res.author = author["name"]

    repo = data.get("repository")
    repo_url = repo if isinstance(repo, str) else (repo.get("url", "") if isinstance(repo, dict) else "")
    if repo_url and not res.github_user:
        u, r = _parse_github_url(repo_url)
        if u and r:
            res.github_user, res.github_repo = u, r

    deps = {}
    for key in ("dependencies", "devDependencies"):
        if isinstance(data.get(key), dict):
            deps.update(data[key])

    uses_bun = (root / "bun.lockb").exists() or (root / "bun.lock").exists()
    if uses_bun:
        _add_unique(res.tech_stack, seen, "Bun")
    else:
        _add_unique(res.tech_stack, seen, "Node.js")

    dep_map = {
        "typescript": "TypeScript",
        "react": "React",
        "next": "Next.js",
        "vue": "Vue.js",
        "svelte": "Svelte",
        "tailwindcss": "Tailwind CSS",
        "express": "Express",
        "electron": "Electron",
        "discord.js": "Discord Bot",
        "pg": "PostgreSQL",
        "mongodb": "MongoDB",
        "mongoose": "MongoDB",
        "redis": "Redis",
        "better-sqlite3": "SQLite",
        "sqlite3": "SQLite",
    }
    for dep_name, tech_label in dep_map.items():
        if dep_name in deps:
            _add_unique(res.tech_stack, seen, tech_label)

    if "typescript" not in deps:
        _add_unique(res.tech_stack, seen, "JavaScript")

    pm = "bun" if uses_bun else ("pnpm" if (root / "pnpm-lock.yaml").exists() else ("yarn" if (root / "yarn.lock").exists() else "npm"))
    if not res.install_cmd:
        res.install_cmd = f"{pm} install"

    scripts = data.get("scripts") if isinstance(data.get("scripts"), dict) else {}
    if not res.run_cmd:
        if "dev" in scripts:
            res.run_cmd = f"{pm} run dev"
        elif "start" in scripts:
            res.run_cmd = f"{pm} start" if pm == "npm" else f"{pm} run start"
    if not res.test_cmd and "test" in scripts:
        res.test_cmd = f"{pm} test"


def _detect_python(root: Path, res: DetectedProject, seen: Set[str]) -> None:
    pyproject = root / "pyproject.toml"
    req_txt = root / "requirements.txt"
    has_py = pyproject.is_file() or req_txt.is_file() or any(root.glob("*.py"))
    if not has_py:
        return

    _add_unique(res.tech_stack, seen, "Python")

    deps_raw: List[str] = []
    if pyproject.is_file() and tomllib is not None:
        try:
            data = tomllib.loads(pyproject.read_text(encoding="utf-8", errors="ignore"))
            proj = data.get("project", {})
            if isinstance(proj, dict):
                res.sources.append("pyproject.toml")
                if isinstance(proj.get("name"), str) and not res.name:
                    res.name = proj["name"]
                if isinstance(proj.get("description"), str) and not res.description:
                    res.description = proj["description"]
                if isinstance(proj.get("version"), str) and not res.version:
                    res.version = proj["version"]
                authors = proj.get("authors")
                if isinstance(authors, list) and authors and isinstance(authors[0], dict) and not res.author:
                    res.author = str(authors[0].get("name", ""))
                for d in proj.get("dependencies", []):
                    if isinstance(d, str):
                        deps_raw.append(d.lower())
        except Exception:
            pass

    if req_txt.is_file():
        res.sources.append("requirements.txt")
        try:
            for line in req_txt.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = line.strip().lower()
                if line and not line.startswith("#"):
                    deps_raw.append(line)
        except OSError:
            pass

    joined = " ".join(deps_raw)
    py_map = {
        "fastapi": "FastAPI",
        "django": "Django",
        "flask": "Flask",
        "torch": "PyTorch",
        "aiogram": "Telegram Bot",
        "telebot": "Telegram Bot",
        "python-telegram-bot": "Telegram Bot",
        "discord": "Discord Bot",
        "psycopg": "PostgreSQL",
        "redis": "Redis",
        "pymongo": "MongoDB",
    }
    for kw, label in py_map.items():
        if kw in joined:
            _add_unique(res.tech_stack, seen, label)

    if not res.install_cmd:
        if req_txt.is_file():
            res.install_cmd = "pip install -r requirements.txt"
        elif pyproject.is_file():
            res.install_cmd = "pip install -e ."

    if not res.run_cmd:
        for candidate in ("main.py", "app.py", "run.py", "bot.py", "cli.py"):
            if (root / candidate).is_file():
                res.run_cmd = f"python {candidate}"
                break
        if not res.run_cmd:
            py_files = sorted(root.glob("*.py"))
            if py_files:
                res.run_cmd = f"python {py_files[0].name}"

    if not res.test_cmd:
        if (root / "tests").is_dir():
            res.test_cmd = "python -m unittest discover -s tests"


def _detect_other_ecosystems(root: Path, res: DetectedProject, seen: Set[str]) -> None:
    if (root / "Cargo.toml").is_file():
        res.sources.append("Cargo.toml")
        _add_unique(res.tech_stack, seen, "Rust")
        res.install_cmd = res.install_cmd or "cargo build --release"
        res.run_cmd = res.run_cmd or "cargo run"
        res.test_cmd = res.test_cmd or "cargo test"

    if (root / "go.mod").is_file():
        res.sources.append("go.mod")
        _add_unique(res.tech_stack, seen, "Go")
        res.install_cmd = res.install_cmd or "go mod download"
        res.run_cmd = res.run_cmd or "go run ."
        res.test_cmd = res.test_cmd or "go test ./..."

    if any(root.glob("*.csproj")):
        _add_unique(res.tech_stack, seen, "C#")
        res.install_cmd = res.install_cmd or "dotnet restore"
        res.run_cmd = res.run_cmd or "dotnet run"
        res.test_cmd = res.test_cmd or "dotnet test"

    if (root / "Dockerfile").is_file() or (root / "docker-compose.yml").is_file():
        _add_unique(res.tech_stack, seen, "Docker")

    if (root / ".github" / "workflows").is_dir():
        _add_unique(res.tech_stack, seen, "GitHub Actions")

    if any(root.glob("*.lua")):
        _add_unique(res.tech_stack, seen, "Lua")


def detect_project(folder: Path) -> DetectedProject:
    """Сканирует папку проекта и возвращает всё, что удалось определить автоматически."""
    res = DetectedProject()
    if not folder.exists() or not folder.is_dir():
        return res

    seen: Set[str] = set()
    _detect_git(folder, res)
    _detect_license(folder, res)
    _detect_package_json(folder, res, seen)
    _detect_python(folder, res, seen)
    _detect_other_ecosystems(folder, res, seen)

    if not res.name:
        res.name = folder.resolve().name
    return res
