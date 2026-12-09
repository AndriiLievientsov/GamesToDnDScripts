"""Точка входа: python -m advkit <команда> [аргументы]. Без аргументов — список команд."""
import sys, runpy
CMDS = {
    'brew-meta':  ('advkit.check.brew_meta', 'проверить/починить метаданные брю (YAML)'),
    'links':      ('advkit.check.links', 'ссылки на картинки: сводка, jsDelivr→raw, HTTP-проверка'),
    'vdiff':      ('advkit.check.vdiff', 'сравнить две версии книги: слова, Сл, флаги, статблоки, картинки'),
    'lint':       ('advkit.check.lint_book', 'линтер текста: пометки, отсылки к игре, «не писать», флаги'),
    'brewcheck':  ('advkit.check.brewcheck', 'брю → локальный рендер (нужен advkit/hb + node)'),
    'move-rows':  ('advkit.check.mvrow', 'перенести строки таблицы между страницами брю'),
    'aurora-extract': ('advkit.extract.aurora.extract_nwn1', 'выгрузка NWN1 (OC/SoU/HotU): диалоги, журнал, предметы, существа, области; RU по strref'),
    'aurora-extras':  ('advkit.extract.aurora.extras_nwn1', 'NWN1: концовки, экраны глав, премиум-модули, где лежат иконки'),
    'aurora-schema':  ('advkit.extract.aurora.to_schema', 'готовая выгрузка Aurora → meta.json, items/creatures/areas/names.tsv, summary.md'),
    'llm-digest':     ('advkit.llm.digest', 'выжимки глав моделью (Ollama на ПК или OpenRouter): диалоги → куски → глава'),
    'llm-models':     ('advkit.llm.models', 'модели Ollama и бесплатные OpenRouter; --ping — пробный запрос'),
    'art-plan':       ('advkit.art.plan', 'места под арты из брю + текст страницы → plan.json (промты пишет Claude)'),
    'art-gen':        ('advkit.art.gen', 'арты по plan.json через ComfyUI (Flux), варианты и лист-превью'),
    'names-check':    ('advkit.extract.aurora.names_check', 'имена в русском TLK: варианты, согласованность, сверка с глоссарием'),
}
def main():
    if len(sys.argv) < 2 or sys.argv[1] not in CMDS:
        print('Команды advkit:'); [print(f'  {k:15s} {v[1]}') for k, v in CMDS.items()]
        print('\nОстальные инструменты — модулями: python -m advkit.extract.infinity.run_all и т. д. (см. README).'); return
    mod = CMDS[sys.argv[1]][0]; sys.argv = [mod] + sys.argv[2:]
    runpy.run_module(mod, run_name='__main__')
if __name__ == '__main__':
    main()
