"""Шаблоны и рендерер README.md (Pro / Showcase, Classic, Minimal)."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .badges import (
    STATUS_OPTIONS,
    make_github_badges,
    make_static_badge,
    make_tech_badge,
)

IGNORED_DIRS = {
    ".git",
    ".svn",
    ".hg",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    "env",
    ".idea",
    ".vscode",
    "dist",
    "build",
    "target",
    ".next",
    ".cache",
    ".pytest_cache",
    ".mypy_cache",
}

TEMPLATE_CHOICES: List[Tuple[str, str]] = [
    ("pro", "Pro / Showcase — максимум стиля: GitHub Alerts, таблицы, сворачиваемое дерево"),
    ("classic", "Classic — сбалансированный стандартный GitHub README"),
    ("minimal", "Minimal — компактный README для небольших утилит и скриптов"),
]


@dataclass
class ProjectConfig:
    lang: str = "ru"  # "ru" | "en"
    template: str = "pro"  # "pro" | "classic" | "minimal"
    name: str = "My Project"
    tagline: str = ""
    version: str = ""
    author: str = ""
    github_user: str = ""
    github_repo: str = ""
    tech_stack: List[str] = field(default_factory=list)
    status_idx: int = 0
    license_name: str = "MIT"
    badge_style: str = "for-the-badge"
    features: List[str] = field(default_factory=list)
    install_cmd: str = ""
    run_cmd: str = ""
    test_cmd: str = ""
    include_toc: bool = True
    include_structure: bool = True
    scan_dir: Optional[str] = None
    include_screenshots: bool = False
    include_roadmap: bool = False
    include_contributing: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ProjectConfig":
        valid = {f for f in cls.__dataclass_fields__}
        filtered = {k: v for k, v in data.items() if k in valid}
        return cls(**filtered)


def slugify(text: str) -> str:
    slug = re.sub(r"[^\w\s-]", "", text.strip().lower(), flags=re.UNICODE)
    slug = re.sub(r"[\s_]+", "-", slug).strip("-")
    return slug or "my-project"


def make_anchor(heading: str) -> str:
    """Формирует GitHub-совместимый якорь для заголовка."""
    clean = re.sub(r"[^\w\s-]", "", heading.lower(), flags=re.UNICODE)
    clean = re.sub(r"\s+", "-", clean.strip())
    return f"#{clean}"


def build_tree(root_path: Path, max_depth: int = 3, max_entries: int = 70) -> str:
    """Строит ASCII-дерево файлов, игнорируя служебные папки."""
    if not root_path.exists() or not root_path.is_dir():
        return ""

    lines = [f"{root_path.resolve().name}/"]
    count = 0
    truncated = False

    def walk(current: Path, prefix: str, depth: int) -> None:
        nonlocal count, truncated
        if depth > max_depth or truncated:
            return
        try:
            entries = sorted(
                current.iterdir(),
                key=lambda p: (not p.is_dir(), p.name.lower()),
            )
        except PermissionError:
            return

        filtered = [
            e for e in entries if not (e.is_dir() and e.name in IGNORED_DIRS)
        ]

        for idx, entry in enumerate(filtered):
            if count >= max_entries:
                truncated = True
                lines.append(f"{prefix}└── ...")
                return
            is_last = idx == len(filtered) - 1
            connector = "└── " if is_last else "├── "
            suffix = "/" if entry.is_dir() else ""
            lines.append(f"{prefix}{connector}{entry.name}{suffix}")
            count += 1
            if entry.is_dir():
                extension = "    " if is_last else "│   "
                walk(entry, prefix + extension, depth + 1)

    walk(root_path, "", 1)
    return "\n".join(lines)


def suggest_commands(tech_stack: List[str]) -> Tuple[str, str, str]:
    """Подсказывает (install_cmd, run_cmd, test_cmd) по стеку."""
    lower = {t.lower() for t in tech_stack}
    if "python" in lower or "fastapi" in lower or "django" in lower or "flask" in lower:
        return "pip install -r requirements.txt", "python main.py", "pytest"
    if "bun" in lower:
        return "bun install", "bun run start", "bun test"
    if any(k in lower for k in ("node.js", "typescript", "javascript", "react", "next.js", "vue.js")):
        return "npm install", "npm start", "npm test"
    if "rust" in lower:
        return "cargo build --release", "cargo run", "cargo test"
    if "go" in lower:
        return "go mod download", "go run .", "go test ./..."
    if "c#" in lower:
        return "dotnet restore", "dotnet run", "dotnet test"
    return "", "", ""


def _localized_strings(ru: bool) -> Dict[str, str]:
    if ru:
        return {
            "toc": "Содержание",
            "features": "Ключевые возможности",
            "tech": "Стек технологий",
            "quickstart": "Быстрый старт",
            "install": "Установка",
            "usage": "Использование",
            "testing": "Тестирование",
            "structure": "Структура проекта",
            "structure_toggle": "Показать дерево файлов",
            "screenshots": "Скриншоты",
            "roadmap": "Планы развития",
            "contributing": "Вклад в проект",
            "license": "Лицензия",
            "author": "Автор",
            "status_label": "Статус",
            "license_label": "Лицензия",
            "version_label": "Версия",
            "report_bug": "Сообщить об ошибке",
            "request_feature": "Предложить идею",
            "clone_step": "1. Клонируйте репозиторий",
            "deps_step": "2. Установите зависимости",
            "run_step": "3. Запустите проект",
            "clone_hint": "Клонируйте репозиторий:",
            "deps_hint": "Установите зависимости:",
            "run_hint": "Запустите проект:",
            "test_hint": "Запустите тесты:",
            "tip_box": "> [!TIP]\n> Используйте `--help`, чтобы увидеть все доступные параметры запуска.",
            "screenshot_body": "Добавьте сюда скриншоты или GIF-демонстрацию работы:\n\n```markdown\n![Демонстрация](docs/demo.png)\n```",
            "roadmap_body": "- [x] Базовый функционал и первый релиз\n- [ ] Расширенные настройки и новые шаблоны\n- [ ] Автоматические сборки и релизы через GitHub Actions",
            "contrib_body": (
                "Pull Request'ы и идеи всегда приветствуются!\n\n"
                "1. Сделайте **Fork** репозитория\n"
                "2. Создайте ветку: `git checkout -b feature/my-feature`\n"
                "3. Закоммитьте изменения: `git commit -m 'feat: add my feature'`\n"
                "4. Отправьте ветку: `git push origin feature/my-feature`\n"
                "5. Откройте **Pull Request**"
            ),
            "license_body": "Проект распространяется под лицензией **{lic}**. Подробности — в файле [LICENSE](LICENSE).",
            "back_to_top": "Наверх ↑",
            "tech_col": "Технология",
            "role_col": "Назначение",
            "role_default": "Компонент проекта",
        }
    return {
        "toc": "Table of Contents",
        "features": "Key Features",
        "tech": "Tech Stack",
        "quickstart": "Quick Start",
        "install": "Installation",
        "usage": "Usage",
        "testing": "Testing",
        "structure": "Project Structure",
        "structure_toggle": "Show file tree",
        "screenshots": "Screenshots",
        "roadmap": "Roadmap",
        "contributing": "Contributing",
        "license": "License",
        "author": "Author",
        "status_label": "Status",
        "license_label": "License",
        "version_label": "Version",
        "report_bug": "Report Bug",
        "request_feature": "Request Feature",
        "clone_step": "1. Clone the repository",
        "deps_step": "2. Install dependencies",
        "run_step": "3. Run the project",
        "clone_hint": "Clone the repository:",
        "deps_hint": "Install dependencies:",
        "run_hint": "Run the project:",
        "test_hint": "Run tests:",
        "tip_box": "> [!TIP]\n> Run with `--help` to see all available CLI options.",
        "screenshot_body": "Add screenshots or a demo GIF here:\n\n```markdown\n![Demo](docs/demo.png)\n```",
        "roadmap_body": "- [x] Core functionality and initial release\n- [ ] Extended configuration & additional templates\n- [ ] Automated CI/CD builds with GitHub Actions",
        "contrib_body": (
            "Contributions, issues, and feature requests are welcome!\n\n"
            "1. **Fork** the repository\n"
            "2. Create your feature branch: `git checkout -b feature/my-feature`\n"
            "3. Commit your changes: `git commit -m 'feat: add my feature'`\n"
            "4. Push to the branch: `git push origin feature/my-feature`\n"
            "5. Open a **Pull Request**"
        ),
        "license_body": "Distributed under the **{lic}** License. See [LICENSE](LICENSE) for more information.",
        "back_to_top": "Back to top ↑",
        "tech_col": "Technology",
        "role_col": "Role",
        "role_default": "Project component",
    }


def _collect_badges(cfg: ProjectConfig, s: Dict[str, str]) -> Tuple[List[str], List[str]]:
    ru = cfg.lang == "ru"
    style = cfg.badge_style
    meta_badges: List[str] = []

    st_en, st_ru, st_color = STATUS_OPTIONS[cfg.status_idx % len(STATUS_OPTIONS)]
    meta_badges.append(make_static_badge(s["status_label"], st_ru if ru else st_en, st_color, style))

    if cfg.version:
        meta_badges.append(make_static_badge(s["version_label"], f"v{cfg.version.lstrip('v')}", "blueviolet", style))

    if cfg.license_name and cfg.license_name != "None":
        meta_badges.append(make_static_badge(s["license_label"], cfg.license_name, "blue", style))

    if cfg.github_user and cfg.github_repo:
        meta_badges.extend(make_github_badges(cfg.github_user, cfg.github_repo, style))

    tech_badges = [make_tech_badge(t, style=style) for t in cfg.tech_stack]
    return meta_badges, tech_badges


def _project_tree_str(cfg: ProjectConfig) -> str:
    if cfg.scan_dir:
        tree = build_tree(Path(cfg.scan_dir))
        if tree:
            return tree
    folder = slugify(cfg.name)
    if cfg.lang == "ru":
        return (
            f"{folder}/\n"
            "├── src/               # Исходный код\n"
            "├── tests/             # Автотесты\n"
            "├── docs/              # Документация и скриншоты\n"
            "├── LICENSE            # Лицензия\n"
            "└── README.md          # Документация проекта"
        )
    return (
        f"{folder}/\n"
        "├── src/               # Source code\n"
        "├── tests/             # Automated tests\n"
        "├── docs/              # Documentation & assets\n"
        "├── LICENSE            # License file\n"
        "└── README.md          # Project documentation"
    )


def _render_minimal(cfg: ProjectConfig, s: Dict[str, str]) -> str:
    meta_badges, tech_badges = _collect_badges(cfg, s)
    lines: List[str] = [f"# {cfg.name}", ""]
    if cfg.tagline:
        lines.extend([cfg.tagline, ""])
    all_badges = meta_badges[:3] + tech_badges
    if all_badges:
        lines.extend([" ".join(all_badges), ""])

    if cfg.features:
        lines.extend([f"## {s['features']}", ""])
        for feat in cfg.features:
            lines.append(f"- {feat}")
        lines.append("")

    repo_url = f"https://github.com/{cfg.github_user}/{cfg.github_repo}" if (cfg.github_user and cfg.github_repo) else ""
    if repo_url or cfg.install_cmd or cfg.run_cmd:
        lines.extend([f"## {s['quickstart']}", "", "```bash"])
        if repo_url:
            lines.append(f"git clone {repo_url}.git && cd {cfg.github_repo}")
        if cfg.install_cmd:
            lines.append(cfg.install_cmd)
        if cfg.run_cmd:
            lines.append(cfg.run_cmd)
        lines.extend(["```", ""])

    if cfg.license_name and cfg.license_name != "None":
        lines.extend([f"## {s['license']}", "", s["license_body"].format(lic=cfg.license_name), ""])

    return "\n".join(lines).rstrip() + "\n"


def generate_readme(cfg: ProjectConfig) -> str:
    """Генерирует Markdown-текст README.md по выбранному шаблону."""
    ru = cfg.lang == "ru"
    s = _localized_strings(ru)

    if cfg.template == "minimal":
        return _render_minimal(cfg, s)

    is_pro = cfg.template == "pro"
    meta_badges, tech_badges = _collect_badges(cfg, s)
    repo_url = (
        f"https://github.com/{cfg.github_user}/{cfg.github_repo}"
        if (cfg.github_user and cfg.github_repo)
        else ""
    )

    # --- Шапка ---
    header = ['<a id="readme-top"></a>', "", '<div align="center">', "", f"# {cfg.name}", ""]
    if cfg.tagline:
        header.extend([f"**{cfg.tagline}**", ""])
    if meta_badges:
        header.extend([" ".join(meta_badges), ""])
    if tech_badges:
        header.extend([" ".join(tech_badges), ""])
    if repo_url:
        nav = [
            f"[{s['report_bug']}]({repo_url}/issues)",
            f"[{s['request_feature']}]({repo_url}/issues)",
        ]
        header.extend([" · ".join(nav), ""])
    header.append("</div>")

    # --- Секции тела ---
    body_sections: List[Tuple[str, str]] = []

    # Возможности
    if cfg.features:
        feat_md = "\n".join(f"- {f}" for f in cfg.features)
        body_sections.append((s["features"], feat_md))

    # Стек технологий (в Pro — аккуратная таблица, в Classic — список)
    if cfg.tech_stack:
        if is_pro:
            rows = [
                f"| {s['tech_col']} | {s['role_col']} |",
                "| :--- | :--- |",
            ]
            for tech in cfg.tech_stack:
                rows.append(f"| **{tech}** | {s['role_default']} |")
            body_sections.append((s["tech"], "\n".join(rows)))
        else:
            body_sections.append((s["tech"], "\n".join(f"- **{t}**" for t in cfg.tech_stack)))

    # Установка и запуск
    if is_pro and (repo_url or cfg.install_cmd or cfg.run_cmd):
        qs_parts: List[str] = []
        if repo_url:
            qs_parts.append(f"### {s['clone_step']}\n\n```bash\ngit clone {repo_url}.git\ncd {cfg.github_repo}\n```")
        if cfg.install_cmd:
            step = s["deps_step"] if repo_url else s["deps_hint"]
            qs_parts.append(f"### {step}\n\n```bash\n{cfg.install_cmd}\n```")
        if cfg.run_cmd:
            step = s["run_step"] if (repo_url and cfg.install_cmd) else s["run_hint"]
            qs_parts.append(f"### {step}\n\n```bash\n{cfg.run_cmd}\n```")
        qs_parts.append(s["tip_box"])
        body_sections.append((s["quickstart"], "\n\n".join(qs_parts)))
    else:
        if repo_url or cfg.install_cmd:
            inst_parts: List[str] = []
            if repo_url:
                inst_parts.append(f"{s['clone_hint']}\n\n```bash\ngit clone {repo_url}.git\ncd {cfg.github_repo}\n```")
            if cfg.install_cmd:
                inst_parts.append(f"{s['deps_hint']}\n\n```bash\n{cfg.install_cmd}\n```")
            body_sections.append((s["install"], "\n\n".join(inst_parts)))
        if cfg.run_cmd:
            body_sections.append((s["usage"], f"{s['run_hint']}\n\n```bash\n{cfg.run_cmd}\n```"))

    # Тестирование
    if cfg.test_cmd:
        body_sections.append((s["testing"], f"{s['test_hint']}\n\n```bash\n{cfg.test_cmd}\n```"))

    # Структура проекта
    if cfg.include_structure:
        tree_str = _project_tree_str(cfg)
        if is_pro:
            struct_md = (
                f"<details open>\n"
                f"<summary><strong>{s['structure_toggle']}</strong></summary>\n\n"
                f"```text\n{tree_str}\n```\n\n"
                f"</details>"
            )
        else:
            struct_md = f"```text\n{tree_str}\n```"
        body_sections.append((s["structure"], struct_md))

    # Скриншоты
    if cfg.include_screenshots:
        body_sections.append((s["screenshots"], s["screenshot_body"]))

    # Roadmap
    if cfg.include_roadmap:
        body_sections.append((s["roadmap"], s["roadmap_body"]))

    # Contributing
    if cfg.include_contributing:
        body_sections.append((s["contributing"], s["contrib_body"]))

    # Лицензия
    if cfg.license_name and cfg.license_name != "None":
        body_sections.append((s["license"], s["license_body"].format(lic=cfg.license_name)))

    # Автор
    if cfg.author or cfg.github_user:
        author_name = cfg.author or cfg.github_user
        if cfg.github_user:
            author_md = f"**{author_name}** — [@{cfg.github_user}](https://github.com/{cfg.github_user})"
        else:
            author_md = f"**{author_name}**"
        body_sections.append((s["author"], author_md))

    # --- Собираем финальный документ ---
    parts: List[str] = ["\n".join(header), "---"]

    if cfg.include_toc and body_sections:
        toc_lines = [f"## {s['toc']}", ""]
        for title, _ in body_sections:
            toc_lines.append(f"- [{title}]({make_anchor(title)})")
        parts.append("\n".join(toc_lines))

    for title, content in body_sections:
        parts.append(f"## {title}\n\n{content}")

    if is_pro:
        parts.append(f'<p align="right">(<a href="#readme-top">{s["back_to_top"]}</a>)</p>')

    return "\n\n".join(parts).rstrip() + "\n"
