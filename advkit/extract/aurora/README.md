# Aurora (Neverwinter Nights 1, NWN:EE; позже NWN2)

Выгрузка игр на движке Aurora (BioWare) для адаптации в книгу D&D 5e. Сделано в проекте
«Новелизация Невервинтер» на NWN: Enhanced Edition 89.8193.37-17 (GOG). Только чтение файлов игры.

## Файлы

| Файл | Что делает |
|---|---|
| `aurora.py` | Форматы: KEY V1 / BIFF V1, ERF V1.0/V1.1 (.mod .nwm .hak .erf), TLK V3.0, GFF V3.2 (.dlg .jrl .uti .utc .are .git .ifo .utp …), 2DA V2.0; класс `Game` (ovr → KEY); `TxtTlk` — текстовый TLK русификаторов (строка файла = strref, cp1251, `\n`) с CSV-патчем; `open_tlk()` |
| `extract_nwn1.py` | Выгрузка кампаний NWN1 (OC, SoU, HotU) по модулям-главам: `диалоги.md` (дерево, условия и действия скриптов кратко, журнал), `журнал.md`, `предметы.md`, `существа.md`, `области.md` (переходы), `тексты.md` (книги, надписи, строки из скриптов); сводные TSV и `dialog_tlk_en.tsv`. RU рядом с EN по strref (`--ru`) |
| `extras_nwn1.py` | Концовки (выдержки финальных диалогов), экраны глав и загрузок, учёт премиум-модулей, где лежат иконки (TGA/PLT/DDS) |
| `names_check.py` | Имена в русском TLK: перевод подписи или форма из текста, согласованность по всем строкам, сверка с глоссарием другого проекта (Библия Балдура и т. п.). Печатает только отклонения |
| `to_schema.py` | Готовая выгрузка → файлы по `docs/SCHEMA.md` (meta.json, items.tsv, creatures.tsv, areas.tsv, names.tsv, summary.md) без повторного чтения игры |
| `terms_nwn1.txt` | Список ключевых имён NWN1 для `names_check.py` (EN, где встречается) |

Иконки пока только учитываются (`Иконки_где_лежат.md`); декодер TGA/PLT/DDS — следующий шаг.

## Запуск

```
# 1. выгрузка (RU — необязательно; .tlk или .txt русификатора + CSV-патч)
python -m advkit.extract.aurora.extract_nwn1 "<папка игры>" "<папка _данные_игры_NWN1>" \
       [--ru "<dialog.tlk RU | dialog.tlk_RU.txt>" --ru-patch "<Patch_dialog_EE.csv>"] [--only Prelude,Chapter1]
python -m advkit.extract.aurora.extras_nwn1  "<папка игры>" "<папка выгрузки>" [--ru … --ru-patch …]

# 2. имена: согласованность и сверка с глоссарием (JSON из Библии или TSV en/ru/примечание)
python -m advkit.extract.aurora.names_check --en "<игра>/lang/en/data/dialog.tlk" --ru "<RU>" [--ru-patch "<csv>"] \
       --terms advkit/extract/aurora/terms_nwn1.txt [--glossary <глоссарий>] --out "<выгрузка>/Сводные/имена_RU.tsv"

# 3. файлы по SCHEMA
python -m advkit.extract.aurora.to_schema "<папка выгрузки>" --game "Neverwinter Nights" \
       --edition "Enhanced Edition 89.8193.37-17 (GOG)" --langs en,de,es,fr,it,pl --ru-source "<откуда RU>"
```

Короткие имена: `python -m advkit aurora-extract …`, `aurora-extras …`, `names-check …`, `aurora-schema …`.
Скорость: три кампании (13 модулей, 63 тыс. реплик) — около 10 секунд.

## Как читать диалог

`**Говорящий** [E12]: «EN» | RU: «…» `#50680`` — реплика NPC; `_Игрок_ [R5]` — ответ; `#N` — strref;
`_(если: скрипт: условие)_` — тело StartingConditional кратко (PC — игрок, NPC — говорящий);
`_(действие: скрипт: вызовы)_` — журнал, переменные, золото, бой, предметы; `↪ E7` — переход к показанной
реплике; «[продолжить]» — пустой ответ. Дубли ответов для низкого Интеллекта (`nw_d2_intl`) пропускаются.

## Русский текст

В NWN:EE русского нет. Русификатор EE (текст 1С 1.66 + fix 1.69, порт DragonZH, редактура Lord_Draconis) —
установщик Inno Setup; без запуска распаковывается `innoextract`, нужны `patcher/dialog.tlk_RU.txt`
(строка = strref, 112 010 строк) и `patcher/Patch_dialog_EE.csv` (правки EE). `TxtTlk` читает их напрямую,
бинарный TLK не собирается и игра не меняется.

## Ограничения

- Список модулей кампаний — `CAMPAIGNS` в `extract_nwn1.py` (имена .nwm NWN1 EE). Для премиум-модулей
  и NWN2 нужен свой список; у премиум-модулей диалоги часто в .hak.
- Межглавные ролики (WBM) — без текста. Переходы между модулями — скриптом.
- NWN2 (GFF 3.2 тот же, но ZIP-архивы и TLK с другими языками) — не проверялось.
