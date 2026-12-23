"""Пересобирает раздел "Проект": шаги гайда "Склад" (Project/guide.json).

    python3 build_project.py
"""
import sys

import projfw
import p01_06, p07_12  # noqa: F401  (шаги регистрируются при импорте)

INTRO = '''
Ты пишешь свой **Web API для склада** на ASP.NET Core и EF Core: товары, остатки, заказы. Готовый проект можно показать на собеседовании.

* Код живет в **твоем отдельном репозитории**. SharpLearn его не видит и не хранит.
* На каждом шаге есть теория, задание и подсказки. Готово - запусти свой API и нажми **Проверить шаг**.
* Проверка повторяет и все прошлые шаги, чтобы новый код не сломал старый.

**Что пройти до старта:** модули [Классы и ООП](#/lesson/m09-l1), [SOLID](#/lesson/m14-l2) и [async/await](#/lesson/m17-l1),
а в разделе SQL модули [Транзакции](#/sql-lesson/s08-l1) и [Entity Framework Core](#/sql-lesson/s11-l1).
'''

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    projfw.write('Проект "Склад"', INTRO)
