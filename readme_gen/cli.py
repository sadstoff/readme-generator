"""Интерактивный мастер и CLI-интерфейс генератора README.md."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import List, Optional, Sequence

from . import __version__
from .badges import (
    BADGE_STYLES,
    LICENSE_OPTIONS,
    STATUS_OPTIONS,
    TECH_PRESETS,
    normalize_tech_name,
)
from .detector import DetectedProject, detect_project
from .templates import (
    TEMPLATE_CHOICES,
    ProjectConfig,
    generate_readme,
    slugify,
    suggest_commands,
)

YES_TOKENS = {"д", "да", "y", "yes", "ok", "ок", "1", "+"}
NO_TOKENS = {"н", "нет", "n", "no", "0", "-"}


def enable_ansi_windows() -> None:
    if os.name == "nt":
        try:
            import ctypes

            kernel32 = ctypes.windll.kernel32
            handle = kernel32.GetStdHandle(-11)
            mode = ctypes.c_ulong()
            if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                kernel32.SetConsoleMode(handle, mode.value | 0x0004)
        except Exception:
            pass


USE_COLOR = sys.stdout.isatty()


class C:
    RESET = "\033[0m" if USE_COLOR else ""
    BOLD = "\033[1m" if USE_COLOR else ""
    DIM = "\033[2m" if USE_COLOR else ""
    CYAN = "\033[96m" if USE_COLOR else ""
    GREEN = "\033[92m" if USE_COLOR else ""
    YELLOW = "\033[93m" if USE_COLOR else ""
    MAGENTA = "\033[95m" if USE_COLOR else ""
    RED = "\033[91m" if USE_COLOR else ""


def resolve_output_path(user_input: str, default_out: Path) -> Path:
    """
    Безопасно разбирает путь сохранения.
    Защищает от случайного ввода 'д'/'да'/'y'/'yes' вместо Enter.
    """
    cleaned = user_input.strip().strip('"').strip("'")
    if not cleaned or cleaned.lower() in YES_TOKENS:
        return default_out.resolve()

    path = Path(cleaned)
    if path.exists() and path.is_dir():
        return (path / "README.md").resolve()

    # Если нет расширения (например, ввели просто имя папки или файла без .md)
    if not path.suffix:
        if cleaned.endswith(("/", "\\")):
            return (path / "README.md").resolve()
        path = path.with_suffix(".md")

    return path.resolve()


def _print_banner() -> None:
    print()
    print(f"{C.CYAN}{C.BOLD}╔════════════════════════════════════════════════════════════╗{C.RESET}")
    print(f"{C.CYAN}{C.BOLD}║        README.md GENERATOR  v{__version__:<8} (GitHub Pro)       ║{C.RESET}")
    print(f"{C.CYAN}{C.BOLD}╚════════════════════════════════════════════════════════════╝{C.RESET}")
    print(f"{C.DIM}Автодетект проекта · Значки shields.io · 3 стиля шаблонов{C.RESET}")
    print(f"{C.DIM}Enter = оставить значение в [квадратных скобках].{C.RESET}\n")


def _ask(prompt: str, default: str = "", required: bool = False) -> str:
    while True:
        hint = f" {C.DIM}[{default}]{C.RESET}" if default else ""
        val = input(f"{C.BOLD}{prompt}{C.RESET}{hint}: ").strip()
        if not val:
            if default:
                return default
            if required:
                print(f"{C.RED}  Это поле обязательно — введите значение.{C.RESET}")
                continue
            return ""
        return val


def _ask_yes_no(prompt: str, default: bool = True) -> bool:
    hint = "Д/н" if default else "д/Н"
    while True:
        val = input(f"{C.BOLD}{prompt}{C.RESET} {C.DIM}[{hint}]{C.RESET}: ").strip().lower()
        if not val:
            return default
        if val in YES_TOKENS:
            return True
        if val in NO_TOKENS:
            return False
        print(f"{C.YELLOW}  Введите 'д' (да) или 'н' (нет).{C.RESET}")


def _ask_choice(prompt: str, options: List[str], default_idx: int = 0) -> int:
    print(f"\n{C.BOLD}{prompt}{C.RESET}")
    for i, opt in enumerate(options, 1):
        mark = f" {C.GREEN}(по умолчанию){C.RESET}" if (i - 1) == default_idx else ""
        print(f"  {C.CYAN}{i}.{C.RESET} {opt}{mark}")
    while True:
        raw = input(f"{C.DIM}Выберите номер [1-{len(options)}]: {C.RESET}").strip()
        if not raw:
            return default_idx
        if raw.isdigit():
            idx = int(raw) - 1
            if 0 <= idx < len(options):
                return idx
        print(f"{C.YELLOW}  Введите число от 1 до {len(options)}.{C.RESET}")


def _ask_tech_stack(detected: List[str]) -> List[str]:
    print(f"\n{C.BOLD}Стек технологий{C.RESET} {C.DIM}(номера через запятую и/или свои названия){C.RESET}:")
    cols = 4
    for i, (name, _, _, _) in enumerate(TECH_PRESETS, 1):
        end = "\n" if i % cols == 0 or i == len(TECH_PRESETS) else ""
        print(f"  {C.CYAN}{i:2d}.{C.RESET} {name:<15}", end=end)

    if detected:
        print(f"\n{C.GREEN}  Найдено автоматически:{C.RESET} {', '.join(detected)}")
        prompt = f"{C.DIM}Enter — оставить найденное, '0' — очистить, или введите стек: {C.RESET}"
    else:
        prompt = f"{C.DIM}Стек (например: 1, 25, Godot; Enter — пропустить): {C.RESET}"

    raw = input(prompt).strip()
    if not raw:
        return list(detected)
    if raw == "0":
        return []

    result: List[str] = []
    seen = set()
    for token in raw.split(","):
        tok = token.strip()
        if not tok:
            continue
        if tok.isdigit():
            idx = int(tok) - 1
            if 0 <= idx < len(TECH_PRESETS):
                name = TECH_PRESETS[idx][0]
            else:
                continue
        else:
            name = normalize_tech_name(tok)
        key = name.lower()
        if key not in seen:
            seen.add(key)
            result.append(name)
    return result


def _ask_features() -> List[str]:
    print(f"\n{C.BOLD}Ключевые возможности проекта{C.RESET} {C.DIM}(по одной на строку; пустая строка — закончить){C.RESET}:")
    items: List[str] = []
    while True:
        line = input(f"  {C.CYAN}•{C.RESET} ").strip()
        if not line:
            break
        items.append(line)
    return items


def _apply_detected(cfg: ProjectConfig, det: DetectedProject, scan_dir: Optional[Path]) -> None:
    if det.name:
        cfg.name = det.name
    if det.description:
        cfg.tagline = det.description
    if det.version:
        cfg.version = det.version
    if det.author:
        cfg.author = det.author
    if det.github_user:
        cfg.github_user = det.github_user
    if det.github_repo:
        cfg.github_repo = det.github_repo
    if det.license_name and det.license_name in LICENSE_OPTIONS:
        cfg.license_name = det.license_name
    if det.tech_stack:
        cfg.tech_stack = list(det.tech_stack)
    if det.install_cmd:
        cfg.install_cmd = det.install_cmd
    if det.run_cmd:
        cfg.run_cmd = det.run_cmd
    if det.test_cmd:
        cfg.test_cmd = det.test_cmd
    if scan_dir is not None:
        cfg.scan_dir = str(scan_dir.resolve())


def _print_detected_summary(det: DetectedProject) -> None:
    print(f"\n{C.GREEN}{C.BOLD}Автоопределение проекта:{C.RESET}")
    if det.sources:
        print(f"  Источники: {', '.join(det.sources)}")
    if det.name:
        print(f"  Название:  {det.name}")
    if det.github_user and det.github_repo:
        print(f"  GitHub:    https://github.com/{det.github_user}/{det.github_repo}")
    if det.tech_stack:
        print(f"  Стек:      {', '.join(det.tech_stack)}")
    if det.license_name:
        print(f"  Лицензия:  {det.license_name}")


def _write_readme(out_path: Path, content: str, force: bool = False) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists() and not force:
        if not _ask_yes_no(f"Файл {out_path} уже существует. Перезаписать?", default=False):
            out_path = out_path.with_name(f"{out_path.stem}_new{out_path.suffix}")
    out_path.write_text(content, encoding="utf-8")
    return out_path


def run_interactive(args: argparse.Namespace) -> int:
    enable_ansi_windows()
    _print_banner()

    cfg = ProjectConfig()
    if args.config:
        cfg = ProjectConfig.from_dict(json.loads(Path(args.config).read_text(encoding="utf-8")))

    # 1. Автодетект по папке проекта
    scan_dir: Optional[Path] = Path(args.dir).resolve() if args.dir else None
    if scan_dir is None:
        raw_dir = _ask("Папка проекта для автозаполнения (перетащите сюда или Enter — вручную)").strip('"').strip("'")
        if raw_dir:
            candidate = Path(raw_dir)
            if candidate.is_dir():
                scan_dir = candidate.resolve()
            else:
                print(f"{C.YELLOW}  Папка не найдена — продолжим в ручном режиме.{C.RESET}")

    det = DetectedProject()
    if scan_dir is not None:
        det = detect_project(scan_dir)
        _apply_detected(cfg, det, scan_dir)
        _print_detected_summary(det)

    # 2. Язык и шаблон
    if args.lang:
        cfg.lang = args.lang
    else:
        lang_idx = _ask_choice("Язык README.md:", ["Русский", "English"], default_idx=0 if cfg.lang == "ru" else 1)
        cfg.lang = "ru" if lang_idx == 0 else "en"

    if args.template:
        cfg.template = args.template
    else:
        tpl_idx = _ask_choice("Стиль шаблона:", [desc for _, desc in TEMPLATE_CHOICES], default_idx=0)
        cfg.template = TEMPLATE_CHOICES[tpl_idx][0]

    # 3. Основные метаданные
    print()
    cfg.name = _ask("Название проекта", default=cfg.name if scan_dir else "", required=True)
    cfg.tagline = _ask("Краткое описание (1–2 предложения)", default=cfg.tagline)
    cfg.version = _ask("Версия (например 1.0.0, опционально)", default=cfg.version)
    cfg.author = _ask("Имя автора (опционально)", default=cfg.author)
    cfg.github_user = _ask("Ник на GitHub (опционально, для ссылок и звёзд)", default=cfg.github_user)
    if cfg.github_user:
        cfg.github_repo = _ask("Название репозитория на GitHub", default=cfg.github_repo or slugify(cfg.name))

    # 4. Стек, статус, лицензия, стиль значков
    cfg.tech_stack = _ask_tech_stack(cfg.tech_stack)

    status_labels = [f"{ru} ({en})" for en, ru, _ in STATUS_OPTIONS]
    cfg.status_idx = _ask_choice("Статус проекта:", status_labels, default_idx=cfg.status_idx)

    lic_default = LICENSE_OPTIONS.index(cfg.license_name) if cfg.license_name in LICENSE_OPTIONS else 0
    lic_labels = [lic if lic != "None" else "Без лицензии" for lic in LICENSE_OPTIONS]
    cfg.license_name = LICENSE_OPTIONS[_ask_choice("Лицензия:", lic_labels, default_idx=lic_default)]

    style_idx = _ask_choice("Стиль значков (badges):", [label for _, label in BADGE_STYLES], default_idx=0)
    cfg.badge_style = BADGE_STYLES[style_idx][0]

    # 5. Возможности и команды
    cfg.features = _ask_features()

    s_install, s_run, s_test = suggest_commands(cfg.tech_stack)
    print()
    cfg.install_cmd = _ask("Команда установки зависимостей", default=cfg.install_cmd or s_install)
    cfg.run_cmd = _ask("Команда запуска проекта", default=cfg.run_cmd or s_run)
    if cfg.template != "minimal":
        cfg.test_cmd = _ask("Команда запуска тестов (опционально)", default=cfg.test_cmd or s_test)

    # 6. Дополнительные секции
    if cfg.template != "minimal":
        print()
        cfg.include_toc = _ask_yes_no("Добавить оглавление (Table of Contents)?", default=True)
        cfg.include_structure = _ask_yes_no("Добавить блок «Структура проекта»?", default=True)
        cfg.include_screenshots = _ask_yes_no("Добавить блок «Скриншоты»?", default=False)
        cfg.include_roadmap = _ask_yes_no("Добавить блок «Планы развития (Roadmap)»?", default=False)
        cfg.include_contributing = _ask_yes_no("Добавить блок «Вклад в проект»?", default=True)

    # 7. Генерация и предпросмотр
    readme_text = generate_readme(cfg)
    lines_count = readme_text.count("\n")
    print(f"\n{C.CYAN}Сгенерировано:{C.RESET} {len(readme_text)} символов, {lines_count} строк (шаблон: {cfg.template}).")
    if _ask_yes_no("Показать предпросмотр перед сохранением?", default=False):
        print(f"\n{C.DIM}{'─' * 60}{C.RESET}")
        print(readme_text)
        print(f"{C.DIM}{'─' * 60}{C.RESET}\n")

    # 8. Сохранение с защитой от случайного ввода 'д'
    default_dir = scan_dir if scan_dir is not None else (Path(__file__).resolve().parent.parent / "output")
    default_out = Path(args.out).resolve() if args.out else (default_dir / "README.md")
    print(f"\n{C.DIM}Подсказка: нажмите Enter, чтобы сохранить по пути по умолчанию.{C.RESET}")
    raw_out = input(f"{C.BOLD}Куда сохранить файл{C.RESET} {C.DIM}[{default_out}]{C.RESET}: ")
    out_path = resolve_output_path(raw_out, default_out)

    saved_path = _write_readme(out_path, readme_text, force=False)
    print(f"\n{C.GREEN}{C.BOLD}Готово! Файл сохранён:{C.RESET} {saved_path}")

    if args.save_config:
        cfg_path = Path(args.save_config).resolve()
        cfg_path.write_text(json.dumps(cfg.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"{C.DIM}Конфиг сохранён: {cfg_path}{C.RESET}")

    print()
    return 0


def run_non_interactive(args: argparse.Namespace) -> int:
    cfg = ProjectConfig()
    if args.config:
        cfg = ProjectConfig.from_dict(json.loads(Path(args.config).read_text(encoding="utf-8")))

    scan_dir = Path(args.dir).resolve() if args.dir else Path.cwd()
    if args.dir or not args.config:
        det = detect_project(scan_dir)
        _apply_detected(cfg, det, scan_dir)

    if args.lang:
        cfg.lang = args.lang
    if args.template:
        cfg.template = args.template

    readme_text = generate_readme(cfg)
    default_out = (scan_dir / "README.md") if args.dir else (Path.cwd() / "README.md")
    out_path = resolve_output_path(args.out or "", default_out)
    saved = _write_readme(out_path, readme_text, force=True)

    if args.save_config:
        cfg_path = Path(args.save_config).resolve()
        cfg_path.write_text(json.dumps(cfg.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Saved: {saved} ({len(readme_text)} chars, {readme_text.count(chr(10))} lines)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="readme_generator",
        description="Интерактивный и автоматический генератор README.md со значками shields.io и автодетектом проекта.",
    )
    parser.add_argument("-v", "--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--dir", help="Папка проекта для автодетекта и дерева файлов")
    parser.add_argument("--out", help="Путь для сохранения README.md")
    parser.add_argument("--lang", choices=["ru", "en"], help="Язык README (ru или en)")
    parser.add_argument("--template", choices=["pro", "classic", "minimal"], help="Стиль шаблона")
    parser.add_argument("-y", "--yes", action="store_true", help="Автоматический режим без вопросов (по автодетекту или --config)")
    parser.add_argument("--config", help="Загрузить настройки из JSON-файла")
    parser.add_argument("--save-config", help="Сохранить настройки в JSON-файл")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.yes:
            return run_non_interactive(args)
        return run_interactive(args)
    except (KeyboardInterrupt, EOFError):
        print(f"\n{C.YELLOW}Отменено пользователем.{C.RESET}")
        return 130
