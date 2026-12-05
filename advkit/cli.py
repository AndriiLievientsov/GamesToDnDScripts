"""Точка входа: python -m advkit <команда> [аргументы]. Без аргументов — список команд."""
import sys, runpy
CMDS = {
    'brew-meta':  ('advkit.check.brew_meta', 'проверить/починить метаданные брю (YAML)'),
    'links':      ('advkit.check.links', 'ссылки на картинки: сводка, jsDelivr→raw, HTTP-проверка'),
    'vdiff':      ('advkit.check.vdiff', 'сравнить две версии книги: слова, Сл, флаги, статблоки, картинки'),
    'lint':       ('advkit.check.lint_book', 'линтер текста: пометки, отсылки к игре, «не писать», флаги'),
    'brewcheck':  ('advkit.check.brewcheck', 'брю → локальный рендер (нужен advkit/hb + node)'),
    'move-rows':  ('advkit.check.mvrow', 'перенести строки таблицы между страницами брю'),
}
def main():
    if len(sys.argv) < 2 or sys.argv[1] not in CMDS:
        print('Команды advkit:'); [print(f'  {k:11s} {v[1]}') for k, v in CMDS.items()]
        print('\nОстальные инструменты — модулями: python -m advkit.extract.infinity.run_all и т. д. (см. README).'); return
    mod = CMDS[sys.argv[1]][0]; sys.argv = [mod] + sys.argv[2:]
    runpy.run_module(mod, run_name='__main__')
if __name__ == '__main__':
    main()
