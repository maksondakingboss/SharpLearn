"""Короткие видео к урокам раздела SQL: lesson id -> [(якорь, id, название, автор, длительность)].

Проверено через YouTube Data API (videos.list: contentDetails, status) 2026-12-03:
все ролики embeddable = true, без региональных ограничений, не длиннее 12 минут.
Ролики Bro Code сняты на MySQL: идеи те же, отличия синтаксиса (LIMIT, AUTO_INCREMENT) разобраны в уроках.
"""
BRO = 'Bro Code (англ., MySQL)'

VIDEOS = {
    's01-l1': [('## WHERE: фильтр строк', 'kUDznItqKbI', 'SELECT: выборка данных из таблицы', BRO, '5:01'),
               ('## TOP и DISTINCT', 'R-5F3BF8IeY', 'ORDER BY: сортировка', BRO, '2:37')],
    's02-l1': [('## NULL и агрегаты', 'jcoJuc5e3RE', 'COUNT, SUM, AVG, MAX, MIN', 'Becoming a Data Scientist (англ.)', '5:44')],
    's02-l2': [('## Группировка по нескольким столбцам', 'x2_mOJ3skSc', 'GROUP BY: как работает группировка', 'Database Star (англ.)', '5:05'),
               ('## Полный порядок выполнения', 'nNrgRVIzeHg', 'GROUP BY, HAVING и WHERE', 'Becoming a Data Scientist (англ.)', '6:00')],
    's03-l1': [('## Несколько таблиц', 'G3lJAxg1cy8', 'JOIN за 5 минут', BRO, '5:04')],
    's04-l1': [('## EXISTS: есть ли хоть одна строка', 'i5acg3Hvu6g', 'Подзапросы', BRO, '6:46')],
    's04-l2': [('## Рекурсивный CTE: обход дерева', 'ZaFMM-vNlvc', 'CTE: зачем и как', 'Database Star (англ.)', '7:56')],
    's05-l1': [('## Топ N в каждой группе', 'rIcB4zMYMas', 'Оконные функции: PARTITION BY, ROW_NUMBER, RANK', 'Maven Analytics (англ.)', '7:52')],
    's06-l1': [('## UPDATE', 'Cxilfg-M158', 'INSERT: добавление строк', BRO, '5:54'),
               ('## OUTPUT: что изменилось', 'OB2leB2iZ6U', 'UPDATE и DELETE', BRO, '3:32')],
    's06-l2': [('## Ограничения', 'XfrgCK6BX5w', 'CREATE TABLE: создание таблицы', BRO, '8:10'),
               ('## Изменение таблицы', '620DzFVz41o', 'Первичный ключ', BRO, '5:25')],
    's07-l1': [('## Составной индекс: порядок важен', 't0grczCICMk', 'Индексы', BRO, '6:26')],
    's07-l2': [('## Неявное преобразование типов', 'So9ABjTqs4A', 'Scan, Seek и SARGability в SQL Server', 'Brent Ozar (англ.)', '8:50')],
    's08-l1': [('## TRY/CATCH', 'GOQVlrQohtM', 'COMMIT и ROLLBACK', BRO, '2:38')],
    's08-l2': [('## Проблемы параллельной работы', 'GAe5oB742dw', 'ACID на примерах', 'ByteByteGo (англ.)', '4:57'),
               ('## Как избежать потерянного обновления', '0Mfm_sclq0E', 'Уровни изоляции транзакций', 'NPC Codes (англ.)', '4:58')],
    's09-l1': [('## Скалярная функция', 'wciubfRhvtM', 'Представления (VIEW)', BRO, '6:03')],
    's09-l2': [('## Выходные параметры', 'oagHZwY9JJY', 'Хранимые процедуры', BRO, '8:02')],
    's10-l1': [('## Строка подключения', 'vTbv2kPx7GU', 'Подключение к SQL Server из C# (ADO.NET)', 'The Code Bites (англ.)', '11:02')],
    's10-l2': [('## Параметры', 'O9Yye537soM', 'SQL-инъекции за 180 секунд', 'Cybr (англ.)', '4:08')],
    's11-l1': [('## Code First и миграции', 'DCYVfLT5_QI', 'EF Core и существующая база', 'dotnet (англ.)', '6:02')],
    's11-l2': [('## Проблема N+1', 'jgESld7U5Bw', 'EF Core: советы по производительности', 'dotnet (англ.)', '6:36')],
    's11-l3': [('## Состояния сущностей', 'uXDYEBexlYk', 'Как EF Core отслеживает изменения', 'Hubert Mijalski (англ.)', '9:51')],
}
