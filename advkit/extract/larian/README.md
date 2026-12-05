# Извлечение текстов Baldur's Gate 3

Только python 3 + `pip install lz4 zstandard`. LSLib / Divine не нужны. Пути зашиты для shell Claude (`~/mnt/...`): игра — `~/mnt/Baldurs Gate 3/Data`, распаковка — `~/mnt/Claude/BG3_распаковка` (= D:\Claude\BG3_распаковка), итог — `01 Балдур Адаптация\_данные_игры_BG3`.

## Скрипты

| Скрипт | Что делает |
|---|---|
| `lspk.py` | Читатель архивов Larian LSPK v15–v18 (LZ4 / zstd / zlib). `list <pak> [фильтр]`, `extract <pak> <папка> [регэксп]` — пропускает уже распакованные файлы, поэтому большие выборки гоняются повторно до конца |
| `loca.py` | Читатель `.loca` (LOCA): handle → строка, снимает `<LSTag>`, `<i>`, `<b>`, `<br>` |
| `lsf.py` | Читатель бинарного LSF (LSOF v5–v7) → дерево узлов. GUID с перестановкой байтов Larian |
| `names.py` | UUID → имя RU/EN по шаблонам (RootTemplates) и объектам уровней (Levels/*/Characters, Items, Globals) → `names.pkl` |
| `maps.py` | Флаги, теги, классы сложности → `maps.pkl` (инкрементально: запускать до «готово»); группы голосов добавлены отдельно (SpeakerGroups) |
| `dialogs.py [фильтр | !искл1,искл2]` | Диалоги .lsj → `Диалоги\*.md` и `_ActN.tsv` |
| `journal.py` | Журнал заданий → `Журнал_заданий.md/.tsv` |
| `books.py` | Книги, письма, газеты, подписи областей → `Книги_и_письма\` |
| `extras.py` | Предметы и существа RU/EN, `Сны.md`, `Эпилоги.md` |
| `lookup.py 'EN' … [--ru 'RU' …]` | Быстрый поиск коротких строк (имён) RU↔EN |

## Порядок

1. Локализация: `python3 lspk.py extract .../Localization/Russian/Russian.pak ~/mnt/Claude/BG3_распаковка/loc`, то же для `English.pak` (`english\.loca$`).
2. Gustav.pak (13 ГБ, 145 832 файла) — выборка регэкспом: `Story/Journal/|/Localization/.*\.lsf$|RootTemplates/_merged|Story/Dialogs/.*\.lsj$|(Levels|Globals)/.*(Characters|Items)/.*\.lsf$|/Flags/|/Tags/|DifficultyClasses|Voice/SpeakerGroups|Origins/Origins`; Shared.pak — `RootTemplates/_merged|/Localization/.*\.lsf$|/Flags/|/Tags/|DifficultyClasses|Voice/SpeakerGroups`. Каждый вызов ≤ 3 мин; повторять до «распаковано 0».
3. `names.py`, `maps.py` (до «готово»), `dialogs.py /Dialogs/Act1/`, `…Act2/`, `…Act3/`, `dialogs.py '!/Dialogs/Act1/,/Dialogs/Act2/,/Dialogs/Act3/'`, `journal.py`, `books.py`, `extras.py`.
4. Титры — `Patch8_HotFix10.pak`, `Public/Game/Credits/credits.txt`.

## Форматы (проверено на Patch 8 HotFix 10)

- LSPK v18: заголовок 40 байт; список файлов — LZ4 block, запись 272 байта (имя 256, смещение 48 бит, часть, флаги, размеры). Флаги & 0x0F: 2 — LZ4 block (в редких случаях frame), 3 — zstd.
- LOCA: «LOCA», число записей, смещение текстов; запись 70 байт (ключ 64, версия 2, длина 4); тексты UTF-8 с нулём.
- LSF v7: 10 размеров секций (строки, ключи, узлы, атрибуты, значения), метаформат 1 — узлы/атрибуты по 16 байт; TranslatedString — версия u16 + длина + handle.
- Диалоги лежат и как .lsj (JSON) в `Story/Dialogs`, и как .lsf в `DialogsBinary` — берём .lsj.
- Русская локализация без «ё»; варианты по роду собеседника — `Russian/Gender/*/russian*.loca` (не разобраны).

## Помощники сверки книги (v3.2)

Пишут во временную папку `~/w` (вне Drive); модель книги — `3\v15 (3.2)\_рабочее\скрипты\dump.py ~/w/model32b.txt`.

| Скрипт | Что делает |
|---|---|
| `names_check.py` | Слова книги с заглавной буквы, которых нет в локализации → `~/w/names_missing.txt` |
| `quotes_check.py` | Цитаты книги (≥ 8 слов) → ближайшая строка игры → `~/w/quotes.tsv` |
| `rep_cands.py` | Для каждой реплики NPC — 4 кандидата того же говорящего из диалогов игры → `~/w/rep_cands.md` |
| `q.py 'файл' 'говорящий' [слово…]` | Реплики из tsv диалогов по файлу и говорящему (N=… — сколько строк) |
