# Скрипты для «Атласа Торила»

Повторяемая работа над атласом — механика здесь, решения и тексты — у Claude.
Скрипты работают с проектом `F:\Project\InteractiveDnDWorldMap-master`
(другой путь — переменная `TORIL_ATLAS`) и книгами в `D:\Claude\Книги`.
Запуск: `python <скрипт> …` из этой папки; нужны Pillow и numpy.

| Скрипт | Что делает |
|---|---|
| `atlas.py` | общее: пути, чтение `maps.json` и мест, запись по строке на элемент, счёт файлов выкладки |
| `import_maps.py <таблица.csv>` | карты в атлас по таблице: webp, превью, тайлы для больших, запись в `maps.json`, счёт файлов против предела Cloudflare (20 000). `--dry-run` — только проверить |
| `find_wiki_maps.py <папка>` | для мест без карт ищет картинки на Forgotten Realms Wiki (`--wiki bg` — Baldur's Gate Wiki), скачивает, делает листы миниатюр `sheet-NN.jpg` и черновик `maps.csv` для `import_maps.py` |
| `book_snippets.py <выход.md> <id …>` | выписки из книг `md/` о местах: книга, страница, абзац. `--all-desc template` — все места Toril Explorer с составленным описанием |
| `set_desc.py <описания.json>` | записать описания мест (`{id: {desc, source}}`) в данные атласа: заменяет `desc_ru`, снимает пометку «составлено по данным Toril Explorer», дописывает источник |
| `grid_view.py <id карты> <выход.jpg>` | карта (или `--box` часть) с сеткой координат через `--step` px и точками `--marks` — снимать и проверять пиксели мест |
| `set_places.py <точки.json>` | нанести места на карты: `{id карты: {id места: [x, y]}}` → `places` в `maps.json` (у карт без региона — и в `locations`) |
| `bg3_pak.py list|extract <архив.pak> …` | архивы Baldur's Gate 3: список файлов (с regex) и извлечение одного файла; нужен `pip install lz4`. Карта путешествия — `Game.pak`, `Public/Game/GUI/Assets/Map/BG3_Worldmap_A.DDS` |
| `bg3_names.py "English name" …` / `--grep текст` | официальные русские названия Baldur's Gate 3 из локализации игры (english.loca ↔ russian.loca) |
| `wiki_ru.py <отчёт.json> [--apply]` | ссылки на русские вики (FR ru, rpg/dnd ru, ru.wikipedia) и uk.wikipedia для всех мест без `wiki_ru`: точные названия пачками, проверка темы по категориям; кэш ответов рядом с отчётом |
| `set_coords.py <координаты.json> [--note …]` | записать новые координаты мест (`{id: [lon, lat]}`) во все файлы данных, дописать в source, откуда они; печатает сдвиг в км |
| `map_text.py <картинка> <выход.json> [--sheet лист.jpg]` | найти надписи на карте (RapidOCR на исходной и повёрнутых копиях): текст, рамка, угол; `pip install rapidocr-onnxruntime opencv-python-headless` |
| `map_relabel.py <картинка> <спецификация.json> <выход.png>` | заменить надписи: стереть английский текст по фону и написать русский тем же цветом и наклоном; подложка у крупных; формат спецификации — в начале файла, примеры — `specs/` |
| `georef.py <задание.json>` | пиксели книжной карты → координаты карты мира по опорным местам; невязка опор в км, `--local K` для искажённых карт |

## Обычный порядок

**Новые карты с вики:**
1. `python find_wiki_maps.py C:\…\wm --limit 40`
2. Claude смотрит листы, удаляет из `maps.csv` лишние строки, правит `title_ru`/`id`.
3. `python import_maps.py C:\…\wm\maps.csv --dry-run`, затем без `--dry-run`.
4. В проекте — `validate.py`, тесты, PR (`tools/dev/ship.sh`).

**Карты из книг:** таблица вручную (файл из `Книги\maps\…\NNN.jpg`, id `<место>-<книга>[-players]`), дальше — шаг 3.

**Описания по книгам:** `python book_snippets.py выписки.md --all-desc template --max 3 --ctx 1` → Claude пишет описания в JSON → `python set_desc.py описания.json`.

**Места на карте региона/города:** `grid_view.py` → снять пиксели → `grid_view.py --marks` для проверки → `set_places.py`.

**Перевести надписи на карте:** `map_text.py` → по рамкам составить спецификацию (центр, размер, угол, русский текст, стиль) → `map_relabel.py --preview` → проверить сравнение «до/после» в полном масштабе → картинку в `maps/cities/`, превью и тайлы пересобрать.

**Новые места по книжной карте:** опоры (известные места) и цели в пикселях → `python georef.py задание.json`.
