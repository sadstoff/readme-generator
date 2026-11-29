<a id="readme-top"></a>

<div align="center">

# README.md Generator

**Интерактивный и автоматический генератор красивых `README.md` со значками shields.io, автодетектом проекта и 3 стилями шаблонов**

![Статус](https://img.shields.io/badge/%D0%A1%D1%82%D0%B0%D1%82%D1%83%D1%81-%D0%90%D0%BA%D1%82%D0%B8%D0%B2%D0%B5%D0%BD-brightgreen?style=for-the-badge) ![Версия](https://img.shields.io/badge/%D0%92%D0%B5%D1%80%D1%81%D0%B8%D1%8F-v2.0.0-blueviolet?style=for-the-badge) ![Лицензия](https://img.shields.io/badge/%D0%9B%D0%B8%D1%86%D0%B5%D0%BD%D0%B7%D0%B8%D1%8F-MIT-blue?style=for-the-badge) [![GitHub Stars](https://img.shields.io/github/stars/sadstoff/readme-generator?style=for-the-badge&color=yellow)](https://github.com/sadstoff/readme-generator/stargazers) [![GitHub Issues](https://img.shields.io/github/issues/sadstoff/readme-generator?style=for-the-badge)](https://github.com/sadstoff/readme-generator/issues)

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white) ![Zero Dependencies](https://img.shields.io/badge/Zero%20Dependencies-2ea44f?style=for-the-badge)

[Сообщить об ошибке](https://github.com/sadstoff/readme-generator/issues) · [Предложить идею](https://github.com/sadstoff/readme-generator/issues)

</div>

---

## Содержание

- [Ключевые возможности](#ключевые-возможности)
- [Стили шаблонов](#стили-шаблонов)
- [Быстрый старт](#быстрый-старт)
- [Примеры CLI](#примеры-cli)
- [Тестирование](#тестирование)
- [Структура проекта](#структура-проекта)
- [Лицензия](#лицензия)

## Ключевые возможности

- **Автодетект проекта** — сам читает `package.json`, `pyproject.toml`, `requirements.txt`, `Cargo.toml`, `go.mod`, `*.csproj`, `.git/config` и `LICENSE`, чтобы заполнить поля автоматически.
- **35+ готовых значков shields.io** — фирменные цвета и логотипы технологий, статус, версия, лицензия, GitHub Stars/Issues/Last Commit, 4 стиля оформления (`for-the-badge`, `flat-square`, `flat`, `plastic`).
- **3 профессиональных шаблона** — `pro` (с таблицами, GitHub Alerts и сворачиваемым деревом файлов), `classic` и `minimal`.
- **Два языка из коробки** — русский (`ru`) и английский (`en`).
- **Zero Dependencies** — работает на чистой стандартной библиотеке Python 3.9+, ничего не нужно устанавливать через `pip`.
- **Удобный CLI и пресеты** — интерактивный мастер с предпросмотром, быстрый режим `--yes` для автоматизации и сохранение конфигов (`--save-config` / `--config`).

## Стили шаблонов

| Шаблон | Описание |
| :--- | :--- |
| **`pro`** | Максимум стиля для GitHub: таблицы стека, `> [!TIP]`-блоки, сворачиваемое `<details>` дерево проекта, кнопка «Наверх» |
| **`classic`** | Классический структурированный `README.md` со всеми основными разделами |
| **`minimal`** | Компактный и лаконичный `README.md` для небольших скриптов и утилит |

## Быстрый старт

### Windows (двойной клик)

Просто запустите `Генератор README.cmd`.

### Из терминала

```bash
git clone https://github.com/sadstoff/readme-generator.git
cd readme-generator
python readme_generator.py
```

> [!TIP]
> Используйте `python readme_generator.py --help`, чтобы увидеть все доступные параметры CLI.

## Примеры CLI

Мгновенно просканировать папку проекта и создать `README.md` в стиле `pro` без вопросов:

```bash
python readme_generator.py --dir ./my-project --template pro --lang ru --yes
```

Сохранить ответы в пресет и переиспользовать их позже:

```bash
python readme_generator.py --save-config readme-gen.json
python readme_generator.py --config readme-gen.json --yes
```

## Тестирование

```bash
python -m unittest discover -s tests -v
```

## Структура проекта

<details open>
<summary><strong>Показать дерево файлов</strong></summary>

```text
README-Generator/
├── readme_gen/
│   ├── __init__.py          # Версия пакета
│   ├── badges.py            # Генератор shields.io значков (35+ технологий)
│   ├── cli.py               # Интерактивный мастер и CLI-аргументы
│   ├── detector.py          # Автоопределение проекта по файлам и git
│   └── templates.py         # Шаблоны Pro, Classic, Minimal и дерево файлов
├── tests/
│   └── test_generator.py    # 12 автотестов (юнит + сквозные CLI)
├── Генератор README.cmd     # Лаунчер для Windows
├── readme_generator.py      # Точка входа
├── .gitignore
├── LICENSE
└── README.md
```

</details>

## Лицензия

Проект распространяется под лицензией **MIT**. Подробности — в файле [LICENSE](LICENSE).

## Автор

**sadstoff** — [@sadstoff](https://github.com/sadstoff)

<p align="right">(<a href="#readme-top">Наверх ↑</a>)</p>
