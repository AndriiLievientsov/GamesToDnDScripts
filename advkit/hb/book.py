"""Сборка книги из глав: python3 book.py doip"""
import sys, re
sys.path.insert(0, '/home/claude/s6')
from brewkit import OUT
ORDER = {'doip': ['doip_02a', 'doip_02b', 'AXEHOLM', 'doip_04', 'doip_05', 'doip_06', 'doip_07', 'doip_08', 'doip_09',
                  'doip_10', 'doip_11', 'doip_12', 'doip_13', 'doip_14', 'doip_15', 'doip_16', 'doip_17', 'doip_18',
                  'doip_19', 'doip_20', 'doip_21'],
         # «Ярость Повелителя Бурь»: порядок глав RU (01 титул — на Этапе 7); 16–18 — приложения С, D, E (нет в RU)
         'slw': ['slw_02', 'slw_04', 'slw_05', 'slw_06', 'slw_07', 'slw_08', 'slw_09', 'slw_10', 'slw_11', 'slw_12',
                 'slw_13', 'slw_14', 'slw_15', 'slw_16', 'slw_17', 'slw_18'],
         # «Пробуждение Спящего Дракона»: порядок глав RU (01 титул — на Этапе 7); 14–16 — приложения С, D, E
         'sdw': ['sdw_02', 'sdw_04', 'sdw_05', 'sdw_06', 'sdw_07', 'sdw_08', 'sdw_09', 'sdw_10', 'sdw_11', 'sdw_12',
                 'sdw_13', 'sdw_14', 'sdw_15', 'sdw_16'],
         'sdw_pilot': ['sdw_02', 'sdw_04', 'sdw_05', 'sdw_06'],
         # «Божественный Конфликт»: порядок глав RU (01 титул — на Этапе 7); 06 = Ледяная Смерть + События; 16–17 — приложения С, D
         'dc': ['dc_02', 'dc_04', 'dc_05', 'dc_06', 'dc_08', 'dc_09', 'dc_10', 'dc_11', 'dc_12', 'dc_13', 'dc_14', 'dc_15', 'dc_16', 'dc_17'],
         'dc_pilot': ['dc_02', 'dc_04', 'dc_05', 'dc_09'],
         'bg1': ['bg1_route', 'bg1_01', 'bg1_02', 'bg1_03', 'bg1_04', 'bg1_05', 'bg1_06', 'bg1_07', 'bg1_08', 'bg1_09', 'bg1_10', 'bg1_11', 'bg1_12', 'bg1_13', 'bg1_14', 'bg1_15', 'bg1_16', 'bg1_17', 'bg1_18', 'bg1_19', 'bg1_20', 'bg1_21', 'bg1_22'],
         'bg1_pilot': ['bg1_route', 'bg1_02', 'bg1_03', 'bg1_10'],
         'slw_pilot': ['slw_02', 'slw_04', 'slw_05', 'slw_06']}
book = sys.argv[1]
parts = []
for n in ORDER[book]:
    f = '/home/claude/pilot/axeholm_brew.md' if n == 'AXEHOLM' else f'{OUT}/{n}/{n}.md'
    parts.append(open(f, encoding='utf-8').read().strip())
brew = '\n\n\\page\n\n'.join(parts) + '\n'
open(f'{OUT}/{book}_book.md', 'w', encoding='utf-8').write(brew)
print(len(brew), 'chars,', brew.count('\\page') + 1, 'pages')
