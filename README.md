# GamesToDnDScripts (advkit)

Инструменты для адаптации компьютерных RPG в книги приключений D&D 5e на русском:
выгрузка файлов игры → Библия проекта → текст книги → издание Homebrewery.
Выросли из трилогии «Врата Балдура» (BG1 EE, BG2 EE, BG3); дальше — Neverwinter Nights,
Icewind Dale, Planescape: Torment, Dragon Age, Divinity, Pillars, Pathfinder, Tyranny, Solasta.

Главный принцип: скрипт выгружает, сверяет и проверяет, а Claude читает только итог
и отклонения. Решения по тексту — за автором и Claude.

Где лежит: GitHub (истина) и копия на ПК — `D:\Claude\GamesToDnDScripts`.
Работать в копии репозитория: `git clone https://github.com/AndriiLievientsov/GamesToDnDScripts`.

## Быстрый старт

```
python -m advkit                 # список команд
python -m advkit lint книга.txt --glossary глоссарий.tsv
python -m advkit vdiff v4.0.txt v4.1.txt
python -m advkit brew-meta *_Homebrewery.txt [--fix]
python -m advkit links брю.txt --raw --http
```

Python 3.10+. Выгрузка Infinity — только стандартная библиотека; иконки и карты — Pillow, numpy,
opencv-python-headless; OCR надписей — rapidocr-onnxruntime; рендер Homebrewery — Node.js
(`advkit/hb`: `npm install`, пакет marked-hbfm и тема 5ePHB), PDF — Playwright (Chromium).

## Состав

| Папка | Что внутри | Статус |
|---|---|---|
| `advkit/check` | `lint_book` (пометки, отсылки к игре, «не писать», флаги), `vdiff` (версии: слова, Сл, флаги, статблоки, картинки), `brew_meta` (YAML метаданных брю), `links` (jsDelivr→raw, проверка ссылок), `brewcheck`/`ovf`/`foot`/`fill`/`free` (локальный рендер и проверки страниц), `mvrow` (перенос строк таблиц между страницами) | работает; `lint`, `vdiff`, `brew-meta`, `links` — без жёстких путей |
| `advkit/extract/infinity` | Выгрузка Infinity Engine (BG1 EE, BG2 EE; подойдёт для IWD, PST EE): KEY/BIF, TLK, DLG, ARE, WMP, 2DA → диалоги по регионам, квесты, локации, тексты, предметы и существа; `bam.py` (BAM V1/V2 + PVRZ/DXT) и `mkicons.py` — иконки предметов; `maps/` — карты областей и мира | как в Балдуре; профили — `game_profile.py` |
| `advkit/extract/larian` | BG3 (подойдёт для Divinity: Original Sin 2): `lspk.py` (PAK), `lsf.py` (LSF), локализация .loca, диалоги, журнал, книги, имена; `find_icons.py`/`match.py` — иконки предметов | как в Балдуре, пути жёсткие |
| `advkit/extract/aurora` | Neverwinter Nights 1 (EE): KEY/BIF, ERF, TLK V3.0 и текстовый TLK русификаторов, GFF, 2DA → диалоги, журнал, предметы, существа, области, тексты; `names_check` (имена в RU TLK, сверка с глоссарием), `to_schema` (выход по SCHEMA) | работает на NWN1 EE; без жёстких путей; NWN2 — позже |
| `advkit/llm` | Черновая работа моделями: `llm-digest` (выжимки глав из выгрузки), `llm-models`; исполнители Ollama (ПК) и OpenRouter (бесплатные модели); кэш и продолжение после обрыва; запуск на Windows — `bin\advkit.bat` | пилот на NWN1 |
| `advkit/art` | Арты по тексту страницы (идея, решения, пилот — папка «Сразу картинки в текст генерировать»): `art-plan` (места под арты из брю, вид маски, текст страницы), `art-gen` (ComfyUI, Flux.1 dev, апскейл, варианты и превью) | пилот |
| `advkit/hb` | Конвейер Homebrewery: `chapter.py` (глава → страницы, таблицы, колонки, верхние картинки), `parity3.py` (чётность глав), `toc.py`, `mkpdf.py`, `render.mjs` (локальный рендер), `sim_a4.css`, `examples/` (сборка книги и раздатки Частей II–III) | работает в облачной среде Балдура; пути жёсткие |
| `advkit/maps` | `mapkit.py` (снять подписи, ключи N.M, подписи), `align.py` (перенос ключей между картами, SIFT), `map_text.py` + `map_relabel.py` (OCR и замена надписей), `find_wiki_maps.py`, `wiki_ru.py`, `shadowfell.py` (пример схемы) | работает |
| `advkit/icons` | Иконки в таблицу предметов приложения Е (`ins.py`), карточки предметов раздатки (`cards.py`, `hcards.py`) | работает, пути жёсткие |
| `advkit/bible` | Правка Библии (docx) скриптом без Word: `bible36.py`, `bible37_edit.py` | примеры |
| `extra/atlas` | Скрипты «Атласа Торила» (интерактивная карта) | отдельный проект |
| `docs` | `LLM_LOCAL.md` (Ollama и OpenRouter: что кому отдавать), `ROADMAP.md`, `SCHEMA.md` (единый формат выгрузки), `WORKFLOW.md` (этапы адаптации), README конвейера Балдура | — |

## Правила

- Скрипты не трогают файлы игры; результат — в папку проекта или в `D:\Claude\<игра>`.
- Удаление в подключённых папках ПК — только с разрешения автора.
- Новая игра — новый модуль в `advkit/extract/<движок>` с выходом по `docs/SCHEMA.md`.
- Перед коммитом: нет секретов, нет игровых данных (только код и описания), нет выгрузок.
