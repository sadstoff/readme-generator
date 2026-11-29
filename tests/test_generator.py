"""Автотесты для README Generator v2.0."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from readme_gen.badges import make_github_badges, make_tech_badge, normalize_tech_name
from readme_gen.cli import resolve_output_path
from readme_gen.detector import detect_project
from readme_gen.templates import ProjectConfig, build_tree, generate_readme


class TestBadges(unittest.TestCase):
    def test_known_tech_badge(self) -> None:
        b = make_tech_badge("python")
        self.assertIn("https://img.shields.io/badge/Python-3776AB", b)
        self.assertIn("logo=python", b)

    def test_alias_normalization(self) -> None:
        self.assertEqual(normalize_tech_name("ts"), "TypeScript")
        self.assertEqual(normalize_tech_name("golang"), "Go")
        self.assertEqual(normalize_tech_name("aiogram"), "Telegram Bot")

    def test_custom_tech_escaping(self) -> None:
        b = make_tech_badge("My-Custom_Lib")
        self.assertIn("My--Custom__Lib", b)

    def test_github_badges(self) -> None:
        badges = make_github_badges("octocat", "hello-world")
        self.assertEqual(len(badges), 3)
        self.assertIn("github/stars/octocat/hello-world", badges[0])


class TestDetector(unittest.TestCase):
    def test_detect_node_and_git_project(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "package.json").write_text(
                json.dumps(
                    {
                        "name": "cool-app",
                        "version": "1.2.3",
                        "description": "Fast Bun app",
                        "author": "Andrey <andrey@example.com>",
                        "license": "MIT",
                        "dependencies": {"react": "^19.0.0", "typescript": "^5.0.0"},
                        "scripts": {"dev": "bun run index.ts", "test": "bun test"},
                    }
                ),
                encoding="utf-8",
            )
            (p / "bun.lock").write_text("", encoding="utf-8")
            (p / ".git").mkdir()
            (p / ".git" / "config").write_text(
                '[remote "origin"]\n\turl = https://github.com/andrey-dev/cool-app.git\n',
                encoding="utf-8",
            )

            det = detect_project(p)
            self.assertEqual(det.name, "cool-app")
            self.assertEqual(det.version, "1.2.3")
            self.assertEqual(det.author, "Andrey")
            self.assertEqual(det.github_user, "andrey-dev")
            self.assertEqual(det.github_repo, "cool-app")
            self.assertEqual(det.license_name, "MIT")
            self.assertIn("Bun", det.tech_stack)
            self.assertIn("React", det.tech_stack)
            self.assertIn("TypeScript", det.tech_stack)
            self.assertEqual(det.install_cmd, "bun install")
            self.assertEqual(det.run_cmd, "bun run dev")
            self.assertEqual(det.test_cmd, "bun test")

    def test_detect_python_project_and_license(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "requirements.txt").write_text("fastapi==0.115.0\nredis\n", encoding="utf-8")
            (p / "main.py").write_text("print('hi')\n", encoding="utf-8")
            (p / "LICENSE").write_text("MIT License\nPermission is hereby granted, free of charge...", encoding="utf-8")

            det = detect_project(p)
            self.assertIn("Python", det.tech_stack)
            self.assertIn("FastAPI", det.tech_stack)
            self.assertIn("Redis", det.tech_stack)
            self.assertEqual(det.license_name, "MIT")
            self.assertEqual(det.install_cmd, "pip install -r requirements.txt")
            self.assertEqual(det.run_cmd, "python main.py")


class TestTemplatesAndUX(unittest.TestCase):
    def test_output_path_protects_against_yes_typo(self) -> None:
        default = Path(r"C:\tmp\output\README.md")
        for typo in ("", "д", "Д", "да", "y", "yes", "ok"):
            self.assertEqual(resolve_output_path(typo, default), default.resolve())

    def test_output_path_adds_md_extension(self) -> None:
        default = Path(r"C:\tmp\output\README.md")
        res = resolve_output_path(r"C:\tmp\custom_doc", default)
        self.assertEqual(res.name, "custom_doc.md")

    def test_all_three_templates(self) -> None:
        for tpl in ("pro", "classic", "minimal"):
            for lang in ("ru", "en"):
                cfg = ProjectConfig(
                    lang=lang,
                    template=tpl,
                    name="Demo Project",
                    tagline="Short description",
                    version="2.0.0",
                    author="Andrey",
                    github_user="andrey-dev",
                    github_repo="demo-project",
                    tech_stack=["Python", "SQLite"],
                    features=["Feature A", "Feature B"],
                    install_cmd="pip install -r requirements.txt",
                    run_cmd="python main.py",
                    test_cmd="python -m unittest",
                    include_roadmap=True,
                )
                md = generate_readme(cfg)
                self.assertIn("# Demo Project", md)
                self.assertIn("img.shields.io/badge/Python-3776AB", md)
                if tpl == "pro":
                    self.assertIn("<details open>", md)
                    self.assertIn("> [!TIP]", md)
                    self.assertIn("| ", md)

    def test_build_tree_ignores_junk(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "src").mkdir()
            (p / "src" / "app.py").write_text("", encoding="utf-8")
            (p / "__pycache__").mkdir()
            (p / "__pycache__" / "x.pyc").write_text("", encoding="utf-8")
            tree = build_tree(p)
            self.assertIn("app.py", tree)
            self.assertNotIn("__pycache__", tree)


class TestCLIEndToEnd(unittest.TestCase):
    def test_non_interactive_yes_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_file = Path(tmp) / "AUTO_README.md"
            env = os.environ.copy()
            env["PYTHONIOENCODING"] = "utf-8"
            res = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "readme_generator.py"),
                    "--dir",
                    str(ROOT),
                    "--lang",
                    "ru",
                    "--template",
                    "pro",
                    "--out",
                    str(out_file),
                    "--yes",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=env,
            )
            self.assertEqual(res.returncode, 0, msg=res.stderr or res.stdout)
            self.assertTrue(out_file.is_file())
            text = out_file.read_text(encoding="utf-8")
            self.assertIn("Python", text)
            self.assertIn("<details open>", text)

    def test_interactive_with_d_typo_saves_to_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            expected_out = Path(tmp) / "README.md"
            answers = "\n".join(
                [
                    "",  # папка проекта (вручную)
                    "1",  # Русский
                    "1",  # Pro
                    "My Cool CLI",  # Название
                    "Крутая утилита",  # Описание
                    "1.0.0",  # Версия
                    "Andrey",  # Автор
                    "andrey-dev",  # GitHub user
                    "",  # GitHub repo (default)
                    "1, 25",  # Python, SQLite
                    "1",  # Active
                    "1",  # MIT
                    "1",  # for-the-badge
                    "Автодетект проекта",  # фича 1
                    "",  # конец фич
                    "",  # install default
                    "",  # run default
                    "",  # test default
                    "д",  # TOC
                    "д",  # Structure
                    "н",  # Screenshots
                    "д",  # Roadmap
                    "д",  # Contributing
                    "н",  # Предпросмотр
                    "д",  # <-- СПЕЦИАЛЬНО вводим 'д' вместо Enter!
                ]
            ) + "\n"

            env = os.environ.copy()
            env["PYTHONIOENCODING"] = "utf-8"
            res = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "readme_generator.py"),
                    "--out",
                    str(expected_out),
                ],
                input=answers,
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=env,
            )
            self.assertEqual(res.returncode, 0, msg=res.stderr or res.stdout)
            self.assertTrue(expected_out.is_file(), "Файл должен сохраниться по пути по умолчанию, а не как 'д'")
            self.assertFalse((ROOT / "д").exists())
            content = expected_out.read_text(encoding="utf-8")
            self.assertIn("# My Cool CLI", content)
            self.assertIn("v1.0.0", content)


if __name__ == "__main__":
    unittest.main()
