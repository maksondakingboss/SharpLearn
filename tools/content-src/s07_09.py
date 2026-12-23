from sqlfw import *
from s01_03 import PG

INDEX_CHECK = '''SELECT i.name AS IndexName, i.is_unique AS IsUnique, i.has_filter AS HasFilter,
       c.name AS ColumnName, ic.key_ordinal AS KeyOrder, ic.is_included_column AS Included
FROM sys.indexes i
JOIN sys.index_columns ic ON ic.object_id = i.object_id AND ic.index_id = i.index_id
JOIN sys.columns c ON c.object_id = ic.object_id AND c.column_id = ic.column_id
WHERE i.object_id = OBJECT_ID(N'{table}') AND i.type = 2 AND i.is_unique_constraint = 0
ORDER BY i.name, ic.is_included_column, ic.key_ordinal, c.name;'''

# =====================================================================
m = SqlModule(7, 'indexes', 'Индексы и планы выполнения', 'Как работает индекс, составные и покрывающие индексы, SARGable-запросы')

m.lesson('l1', 'Индексы', r'''
Найти в толстом справочнике фамилию "Петренко" можно двумя способами: листать все страницы подряд или открыть
алфавитный указатель в конце книги. **Индекс** в базе данных это и есть такой указатель: отсортированная копия
некоторых столбцов со ссылками на строки.

Без индекса базе приходится читать всю таблицу (**scan**). С подходящим индексом она находит нужное место сразу
(**seek**), как по алфавиту. На таблице в миллион строк это разница между секундами и миллисекундами.

## Кластерный и некластерный

* **Кластерный индекс** определяет, в каком порядке лежат сами строки таблицы. Он один на таблицу, обычно это первичный ключ.
* **Некластерный индекс** это отдельная структура (сбалансированное дерево, B-tree): значения ключа плюс ссылка на строку.
  Их может быть много.

```sql
CREATE INDEX IX_Orders_CustomerId ON Orders (CustomerId);
```

Теперь `WHERE CustomerId = 7` найдет заказы клиента без чтения всей таблицы. Индексы обычно создают на
**внешних ключах** и на столбцах, по которым часто фильтруют, соединяют или сортируют.

## Составной индекс: порядок важен

```sql
CREATE INDEX IX_Orders_Status_Date ON Orders (Status, OrderDate);
```

Индекс отсортирован сначала по `Status`, внутри статуса по `OrderDate`, как телефонная книга по фамилии, потом по имени.
Он помогает запросам по `Status` и по `Status + OrderDate`, но **не** помогает запросу только по `OrderDate`
(в книге нельзя быстро найти всех "Иванов" без фамилии). Правило: сначала столбцы с условием равенства, потом с диапазоном.

## Покрывающий индекс: INCLUDE

Если в индексе есть **все** столбцы запроса, база вообще не обращается к таблице:

```sql
CREATE INDEX IX_Orders_Status_Date ON Orders (Status, OrderDate) INCLUDE (CustomerId);

SELECT OrderDate, CustomerId FROM Orders WHERE Status = N'paid' AND OrderDate >= '2025-10-01';
```

`INCLUDE` кладет столбец в листья индекса без участия в сортировке.

## Уникальный и фильтрованный индекс

```sql
CREATE UNIQUE INDEX UX_Customers_Email ON Customers (Email) WHERE Email IS NOT NULL;
```

Такой индекс запрещает повтор почты, но разрешает сколько угодно клиентов без почты (обычный `UNIQUE` пустил бы только один `NULL`).

## Цена индексов

Индекс ускоряет чтение, но **замедляет запись**: каждый `INSERT`, `UPDATE`, `DELETE` обновляет все индексы таблицы,
и они занимают место. Поэтому индексы создают под реальные запросы, а не на все столбцы подряд.

> **Частая ошибка новичка.** "Сделаем индекс на каждый столбец". Индекс на `IsActive` (два значения) почти бесполезен:
> половину таблицы все равно читать. Индекс полезен, когда условие отбирает малую часть строк.

## Проверь себя

Есть индекс `(Status, OrderDate)`. Поможет ли он запросу `WHERE OrderDate = '2025-10-05'`?

<details><summary>Ответ</summary>

Почти нет: индекс отсортирован сначала по статусу, и даты одного дня разбросаны по разным статусам. Нужен индекс,
где `OrderDate` первый.

</details>
''', links=[('Microsoft Learn: руководство по индексам', 'https://learn.microsoft.com/ru-ru/sql/relational-databases/sql-server-index-design-guide'),
            ('Microsoft Learn: CREATE INDEX', f'{ML}/statements/create-index-transact-sql'),
            ('METANIT: индексы', f'{MT}/2.9.php')],
    starter='''CREATE INDEX IX_Orders_CustomerId ON Orders (CustomerId);

SELECT i.name, c.name AS column_name
FROM sys.indexes i
JOIN sys.index_columns ic ON ic.object_id = i.object_id AND ic.index_id = i.index_id
JOIN sys.columns c ON c.object_id = ic.object_id AND c.column_id = ic.column_id
WHERE i.object_id = OBJECT_ID(N'Orders');''')

m.lesson('l2', 'Планы выполнения и SARGable-запросы', r'''
Ты пишешь, **что** нужно получить, а **как** это сделать, решает оптимизатор: в каком порядке соединять таблицы,
какой индекс взять, читать все или искать. Его решение называется **планом выполнения**.

## Как посмотреть план

В SQL Server Management Studio или Azure Data Studio есть кнопки "Estimated Execution Plan" и "Include Actual Execution Plan".
В плане ищи:

* **Index Seek**: поиск по индексу, хорошо;
* **Index Scan / Table Scan / Clustered Index Scan**: чтение всего, на больших таблицах плохо;
* **Key Lookup**: индекс нашел строку, но за недостающими столбцами пришлось идти в таблицу (лечится `INCLUDE`).

Сколько страниц прочитано, покажет:

```sql
SET STATISTICS IO ON;
SELECT * FROM Orders WHERE CustomerId = 7;
-- во вкладке Messages: Table 'Orders'. Scan count 1, logical reads ...
```

## SARGable: условие, с которым индекс работает

SARGable (Search ARGument able) значит "условие можно использовать для поиска по индексу". Главное правило:
**не применяй функцию к столбцу** в `WHERE`.

| Плохо (scan) | Хорошо (seek) |
|---|---|
| `WHERE YEAR(OrderDate) = 2025` | `WHERE OrderDate >= '2025-01-01' AND OrderDate < '2026-01-01'` |
| `WHERE LEFT(Sku, 3) = N'TLS'` | `WHERE Sku LIKE N'TLS%'` |
| `WHERE Price * 1.2 > 100` | `WHERE Price > 100 / 1.2` |
| `WHERE ISNULL(Email, '') = ''` | `WHERE Email IS NULL OR Email = ''` |
| `WHERE Name LIKE N'%сок%'` | (полнотекстовый поиск; с `%` в начале индекс не поможет) |

Почему: индекс отсортирован по значениям столбца, а не по `YEAR(столбца)`. Чтобы вычислить функцию, базе приходится
пройти все строки.

Обрати внимание на диапазон дат: `< '2026-01-01'`, а не `<= '2025-12-31'`. Для `DATETIME2` второе потеряло бы
события 31 декабря после полуночи.

## Неявное преобразование типов

Если столбец `NVARCHAR`, а сравниваешь с числом (`WHERE Sku = 123`), база преобразует **каждое значение столбца**,
и индекс не используется. Сравнивай с литералом того же типа: `N'123'`. Та же проблема бывает, когда приложение
передает параметр не того типа (в EF Core и ADO.NET это частый источник медленных запросов).

> **Частая ошибка новичка.** Думать, что `SELECT *` ничего не стоит. Лишние столбцы мешают индексу покрыть запрос,
> и база делает Key Lookup на каждую строку.

## Проверь себя

Перепиши условие `WHERE MONTH(OrderDate) = 10 AND YEAR(OrderDate) = 2025` так, чтобы оно было SARGable.

<details><summary>Ответ</summary>

`WHERE OrderDate >= '2025-10-01' AND OrderDate < '2025-11-01'`.

</details>
''', links=[('Microsoft Learn: планы выполнения', 'https://learn.microsoft.com/ru-ru/sql/relational-databases/performance/execution-plans'),
            ('Microsoft Learn: SET STATISTICS IO', f'{ML}/statements/set-statistics-io-transact-sql')],
    starter='''SET STATISTICS IO ON;

-- Сравни сообщения (вкладка вывода) для двух запросов
SELECT Id, OrderDate FROM Orders WHERE YEAR(OrderDate) = 2025 AND MONTH(OrderDate) = 10;
SELECT Id, OrderDate FROM Orders WHERE OrderDate >= '2025-10-01' AND OrderDate < '2025-11-01';''')

# ---------------------------------------------------------------- задачи s07
m.problem('index-fk', 'Индекс на внешний ключ', 1,
    'Заказы клиента часто ищут по `CustomerId`. Создай некластерный индекс с именем `IX_Orders_CustomerId` по этому столбцу.',
    'CREATE INDEX IX_Orders_CustomerId ON Orders (CustomerId);',
    '-- Создай индекс IX_Orders_CustomerId\n',
    alt='CREATE NONCLUSTERED INDEX IX_Orders_CustomerId ON dbo.Orders (CustomerId ASC);',
    tests=((BASE, None, INDEX_CHECK.format(table='Orders')),),
    hints=['`CREATE INDEX имя ON таблица (столбец);`'])

m.problem('covering-index', 'Покрывающий индекс под запрос', 2,
    'Отчет менеджера постоянно выполняет запрос\n\n'
    '```sql\nSELECT OrderDate, CustomerId\nFROM Orders\nWHERE Status = N\'paid\' AND OrderDate >= \'2025-10-01\';\n```\n\n'
    'Создай индекс `IX_Orders_Status_OrderDate`, который позволяет выполнить этот запрос **только по индексу**: '
    'ключ из столбцов условия в правильном порядке (сначала равенство, потом диапазон), остальные столбцы запроса '
    'добавь в `INCLUDE`.',
    'CREATE INDEX IX_Orders_Status_OrderDate ON Orders (Status, OrderDate) INCLUDE (CustomerId);',
    'CREATE INDEX IX_Orders_Status_OrderDate ON Orders (OrderDate, Status);',
    alt='CREATE NONCLUSTERED INDEX IX_Orders_Status_OrderDate ON dbo.Orders (Status ASC, OrderDate ASC) INCLUDE (CustomerId) WITH (FILLFACTOR = 90);',
    tests=((BASE, None, INDEX_CHECK.format(table='Orders')),),
    hints=['В ключе сначала столбец с равенством (`Status`), потом с диапазоном (`OrderDate`).',
           'Столбец, который только выводится, кладется в `INCLUDE (...)`.'])

m.problem('sargable-dates', 'Заказы за октябрь без функций над датой', 2,
    'Выведи `Id` и `OrderDate` **не отмененных** заказов за октябрь 2025 года, сортировка по дате и `Id`. '
    'Условие должно позволять использовать индекс по `OrderDate`: функции `YEAR`, `MONTH`, `DATEPART`, `FORMAT`, `CONVERT` и `CAST` '
    'в решении запрещены. Используй диапазон дат.',
    '''SELECT Id, OrderDate
FROM Orders
WHERE OrderDate >= '2025-10-01' AND OrderDate < '2025-11-01'
  AND Status <> N'cancelled'
ORDER BY OrderDate, Id;''',
    '''SELECT Id, OrderDate
FROM Orders
WHERE YEAR(OrderDate) = 2025 AND MONTH(OrderDate) = 10
  AND Status <> N'cancelled'
ORDER BY OrderDate, Id;''',
    alt='''SELECT Id, OrderDate
FROM Orders
WHERE OrderDate BETWEEN '2025-10-01' AND '2025-10-31' AND Status IN (N'new', N'paid', N'shipped')
ORDER BY OrderDate, Id;''',
    ordered=True,
    tests=((BASE, None, None), ('Границы месяца', '''INSERT INTO Orders (CustomerId, WarehouseId, OrderDate, Status) VALUES
(1, 1, '2025-09-30', N'new'), (1, 1, '2025-10-01', N'new'), (2, 1, '2025-10-31', N'paid'), (2, 1, '2025-11-01', N'paid');''', None)),
    forbid=((r'\b(YEAR|MONTH|DATEPART|DATENAME|FORMAT|CONVERT|CAST|EOMONTH)\s*\(',
             'Функция над датой мешает индексу: перепиши условие диапазоном `OrderDate >= ... AND OrderDate < ...`.'),),
    hints=['Октябрь это даты не раньше 1 октября и **раньше** 1 ноября.', 'Литерал даты: `\'2025-10-01\'`.'])

m.problem('sargable-prefix', 'Поиск по началу артикула', 1,
    'Выведи `Sku` и `Name` товаров, артикул которых начинается на `TLS`, сортировка по артикулу. '
    'Функции `LEFT`, `SUBSTRING`, `CHARINDEX` и `PATINDEX` запрещены: используй условие, с которым работает индекс по `Sku`.',
    '''SELECT Sku, Name
FROM Products
WHERE Sku LIKE N'TLS%'
ORDER BY Sku;''',
    '''SELECT Sku, Name
FROM Products
WHERE LEFT(Sku, 3) = N'TLS'
ORDER BY Sku;''',
    alt='''SELECT Sku, Name
FROM Products
WHERE Sku >= N'TLS' AND Sku < N'TLT'
ORDER BY Sku;''',
    ordered=True,
    tests=((BASE, None, None), ('Похожие артикулы', '''INSERT INTO Products (Sku, Name, CategoryId, SupplierId, Price, WeightKg, IsActive, CreatedAt)
VALUES (N'TLS-100', N'Уровень', 9, 5, 120.00, 0.300, 1, '2025-06-01'),
       (N'XTLS-01', N'Не инструмент', 7, NULL, 10.00, NULL, 1, '2025-06-01'),
       (N'TL-01', N'Тоже не он', 7, NULL, 10.00, NULL, 1, '2025-06-01');''', None)),
    forbid=((r'\b(LEFT|SUBSTRING|CHARINDEX|PATINDEX|RIGHT)\s*\(', 'Функция над столбцом мешает индексу: используй `LIKE N\'TLS%\'`.'),),
    hints=['`LIKE` с шаблоном, у которого `%` только в конце, умеет искать по индексу.'])

FILTERED_CHECK = '''DECLARE @r TABLE (N INT, CaseName NVARCHAR(100), Result NVARCHAR(20));
BEGIN TRY INSERT INTO Customers (Name, Email, City, RegisteredAt) VALUES (N'Без почты A', NULL, NULL, '2026-01-01'), (N'Без почты B', NULL, NULL, '2026-01-01');
    INSERT INTO @r VALUES (1, N'два клиента без почты', N'принят'); END TRY
BEGIN CATCH INSERT INTO @r VALUES (1, N'два клиента без почты', N'отклонен'); END CATCH;
BEGIN TRY INSERT INTO Customers (Name, Email, City, RegisteredAt) VALUES (N'Новый', N'new@mail.ua', NULL, '2026-01-01');
    INSERT INTO @r VALUES (2, N'новая почта', N'принят'); END TRY
BEGIN CATCH INSERT INTO @r VALUES (2, N'новая почта', N'отклонен'); END CATCH;
BEGIN TRY INSERT INTO Customers (Name, Email, City, RegisteredAt) VALUES (N'Двойник', N'client1@mail.ua', NULL, '2026-01-01');
    INSERT INTO @r VALUES (3, N'повтор почты', N'принят'); END TRY
BEGIN CATCH INSERT INTO @r VALUES (3, N'повтор почты', N'отклонен'); END CATCH;
INSERT INTO @r SELECT 4, N'это индекс (не ограничение)', CASE WHEN EXISTS (
    SELECT 1 FROM sys.indexes WHERE object_id = OBJECT_ID(N'Customers') AND name = N'UX_Customers_Email'
      AND is_unique = 1 AND has_filter = 1) THEN N'да' ELSE N'нет' END;
SELECT N, CaseName, Result FROM @r ORDER BY N;'''

m.problem('unique-email', 'Уникальная почта, но пустая разрешена', 2,
    'Сделай так, чтобы два клиента не могли иметь одинаковую почту, но клиентов **без почты** (`NULL`) могло быть сколько угодно. '
    'Обычный `UNIQUE` не подойдет: в SQL Server он пропускает только один `NULL`. '
    'Создай уникальный фильтрованный индекс `UX_Customers_Email`.',
    'CREATE UNIQUE INDEX UX_Customers_Email ON Customers (Email) WHERE Email IS NOT NULL;',
    'ALTER TABLE Customers ADD CONSTRAINT UX_Customers_Email UNIQUE (Email);',
    alt='CREATE UNIQUE NONCLUSTERED INDEX UX_Customers_Email ON dbo.Customers (Email ASC) WHERE (Email IS NOT NULL);',
    tests=((BASE, None, FILTERED_CHECK),),
    hints=['`CREATE UNIQUE INDEX ... ON ... (Email) WHERE Email IS NOT NULL;`',
           'Заготовка с `UNIQUE` не даст добавить второго клиента без почты: проверь сам в песочнице.'])

# =====================================================================
m = SqlModule(8, 'transactions', 'Транзакции и ACID', 'BEGIN TRAN, COMMIT, ROLLBACK, TRY/CATCH, XACT_ABORT, точки сохранения, изоляция')

m.lesson('l1', 'Транзакции и обработка ошибок', r'''
Перемещение товара со склада на склад это две операции: списать на одном складе и оприходовать на другом.
Если после списания свет погаснет, товар "исчезнет". Нужно, чтобы обе операции выполнились **вместе или ни одна**.
Это и есть **транзакция**.

```sql
BEGIN TRANSACTION;
UPDATE Stock SET Quantity = Quantity - 10 WHERE WarehouseId = 1 AND ProductId = 1;
UPDATE Stock SET Quantity = Quantity + 10 WHERE WarehouseId = 2 AND ProductId = 1;
COMMIT;            -- зафиксировать
-- или ROLLBACK;   -- отменить все изменения с начала транзакции
```

## TRY/CATCH

Ошибка внутри транзакции сама по себе транзакцию **не откатывает**: в SQL Server многие ошибки прерывают только
одну команду, а следующие команды и `COMMIT` выполнятся. Поэтому транзакцию оборачивают в обработку ошибок:

```sql
BEGIN TRY
    BEGIN TRANSACTION;
    UPDATE Stock SET Quantity = Quantity - 10 WHERE WarehouseId = 1 AND ProductId = 1;
    UPDATE Stock SET Quantity = Quantity + 10 WHERE WarehouseId = 2 AND ProductId = 1;
    COMMIT;
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK;                  -- есть открытая транзакция? откатить
    PRINT N'Ошибка: ' + ERROR_MESSAGE();          -- или THROW; чтобы передать ошибку дальше
END CATCH;
```

В `CATCH` доступны `ERROR_NUMBER()`, `ERROR_MESSAGE()`, `ERROR_LINE()`. `THROW;` без параметров пробрасывает
пойманную ошибку дальше, а `THROW 50001, N'текст', 1;` бросает свою.

## SET XACT_ABORT ON

С этой настройкой **любая** ошибка откатывает всю транзакцию автоматически. Хорошая практика для процедур, которые
меняют данные: `SET XACT_ABORT ON;` в начале плюс `TRY/CATCH`.

## Проверка и @@ROWCOUNT

`@@ROWCOUNT` хранит число строк, затронутых последней командой. С ним удобно проверять, что изменение случилось:

```sql
UPDATE Stock SET Quantity = Quantity - @qty
WHERE WarehouseId = @from AND ProductId = @product AND Quantity >= @qty;   -- спишем, только если хватает
IF @@ROWCOUNT = 0 THROW 50001, N'Не хватает товара', 1;
```

## Точки сохранения

`SAVE TRANSACTION имя` ставит закладку, и `ROLLBACK TRANSACTION имя` откатывает только до нее, а сама транзакция продолжается.
Обычный `ROLLBACK` без имени откатывает **все**, даже если `BEGIN TRANSACTION` вызывали несколько раз
(вложенных транзакций в SQL Server по-настоящему нет, `@@TRANCOUNT` просто считает уровни).

''' + PG + r''' В PostgreSQL ошибка в транзакции переводит ее в состояние "aborted", и дальше работают
> только `ROLLBACK` или откат к точке сохранения. В SQL Server без `XACT_ABORT` транзакция часто остается живой
> и может "закоммитить половину". Это одно из самых опасных отличий.

> **Частая ошибка новичка.** `ROLLBACK` в `CATCH` без проверки `@@TRANCOUNT`: если ошибка случилась до `BEGIN TRANSACTION`,
> откатывать нечего, и `ROLLBACK` сам вызовет ошибку.

## Проверь себя

Что останется в базе после этого скрипта без `XACT_ABORT` и без `TRY/CATCH`, если второй `INSERT` нарушит внешний ключ?

```sql
BEGIN TRANSACTION;
INSERT INTO Warehouses (Name, City) VALUES (N'Северный', N'Харьков');
INSERT INTO Stock (WarehouseId, ProductId, Quantity) VALUES (SCOPE_IDENTITY(), 99999, 1);
COMMIT;
```

<details><summary>Ответ</summary>

Новый склад останется: ошибка прервала только второй `INSERT`, а `COMMIT` зафиксировал первый.

</details>
''', links=[('Microsoft Learn: транзакции', f'{ML}/language-elements/transactions-transact-sql'),
            ('Microsoft Learn: TRY...CATCH', f'{ML}/language-elements/try-catch-transact-sql'),
            ('Microsoft Learn: SET XACT_ABORT', f'{ML}/statements/set-xact-abort-transact-sql'),
            ('METANIT: транзакции', f'{MT}/9.1.php')],
    starter='''BEGIN TRANSACTION;
INSERT INTO Warehouses (Name, City) VALUES (N'Северный', N'Харьков');
INSERT INTO Stock (WarehouseId, ProductId, Quantity) VALUES (SCOPE_IDENTITY(), 99999, 1);
COMMIT;
GO
-- Ошибка выше, но склад создан: проверь
SELECT * FROM Warehouses;''')

m.lesson('l2', 'ACID и уровни изоляции', r'''
На собеседовании почти наверняка спросят: "Что такое ACID?". Это четыре гарантии транзакций.

| Буква | Свойство | Что значит |
|---|---|---|
| A | Atomicity (атомарность) | все изменения транзакции применяются целиком или не применяются вовсе |
| C | Consistency (согласованность) | после транзакции все ограничения (ключи, CHECK) соблюдены |
| I | Isolation (изоляция) | параллельные транзакции не мешают друг другу (насколько именно, задает уровень изоляции) |
| D | Durability (долговечность) | после `COMMIT` данные не пропадут даже при сбое: они уже в журнале транзакций на диске |

## Проблемы параллельной работы

Два менеджера одновременно работают с одними строками. Что может пойти не так:

| Проблема | Пример |
|---|---|
| грязное чтение (dirty read) | ты прочитал остаток, который другая транзакция изменила, а потом откатила |
| неповторяющееся чтение (non-repeatable read) | дважды прочитал остаток в одной транзакции и получил разные числа: между чтениями его изменили |
| фантомы (phantom read) | дважды посчитал заказы клиента, а между подсчетами добавился новый заказ |
| потерянное обновление (lost update) | оба прочитали остаток 10, оба списали по 3 и записали 7, хотя должно быть 4 |

## Уровни изоляции SQL Server

| Уровень | Грязное чтение | Неповторяющееся | Фантомы |
|---|---|---|---|
| `READ UNCOMMITTED` (или `WITH (NOLOCK)`) | возможно | возможно | возможны |
| `READ COMMITTED` (**по умолчанию**) | нет | возможно | возможны |
| `REPEATABLE READ` | нет | нет | возможны |
| `SERIALIZABLE` | нет | нет | нет |
| `SNAPSHOT` | нет | нет | нет (читает "снимок" на начало транзакции, без блокировок чтения) |

```sql
SET TRANSACTION ISOLATION LEVEL REPEATABLE READ;
BEGIN TRANSACTION;
...
```

Чем выше уровень, тем больше блокировок и тем чаще транзакции ждут друг друга. Поэтому по умолчанию стоит
компромиссный `READ COMMITTED`.

## Как избежать потерянного обновления

Не "прочитать, посчитать в коде, записать", а изменять **одной командой с условием**:

```sql
UPDATE Stock SET Quantity = Quantity - 3
WHERE WarehouseId = 1 AND ProductId = 1 AND Quantity >= 3;
```

База сама заблокирует строку на время изменения. Тот же прием защищает от двойной оплаты:
`UPDATE Orders SET Status = N'paid' WHERE Id = @id AND Status = N'new'` сработает только один раз.

## Взаимоблокировка (deadlock)

Транзакция A заблокировала товар 1 и ждет товар 2, а транзакция B заблокировала товар 2 и ждет товар 1. SQL Server
заметит это и откатит одну из них с ошибкой 1205. Профилактика: короткие транзакции и обращение к таблицам и строкам
в одинаковом порядке.

> **Частая ошибка новичка.** Лепить `WITH (NOLOCK)` "для скорости". Запрос начинает читать незафиксированные и даже
> дублирующиеся строки. Для отчетов без блокировок правильнее `SNAPSHOT`.

## Проверь себя

Какой уровень изоляции в SQL Server по умолчанию и какую проблему он не решает?

<details><summary>Ответ</summary>

`READ COMMITTED`. Он запрещает грязное чтение, но допускает неповторяющееся чтение и фантомы.

</details>
''', links=[('Microsoft Learn: уровни изоляции', f'{ML}/statements/set-transaction-isolation-level-transact-sql'),
            ('Microsoft Learn: блокировки и управление версиями строк', 'https://learn.microsoft.com/ru-ru/sql/relational-databases/sql-server-transaction-locking-and-row-versioning-guide')],
    starter='''-- Защита от потерянного обновления: условие прямо в UPDATE
UPDATE Stock SET Quantity = Quantity - 3
WHERE WarehouseId = 1 AND ProductId = 1 AND Quantity >= 3;

SELECT @@ROWCOUNT AS Updated;
SELECT Quantity FROM Stock WHERE WarehouseId = 1 AND ProductId = 1;''')

# ---------------------------------------------------------------- задачи s08
TRANSFER_CHECK = 'SELECT WarehouseId, Quantity FROM Stock WHERE ProductId = 1 ORDER BY WarehouseId;'
m.problem('transfer', 'Перемещение между складами', 2,
    'Перемести 10 штук товара 1 со склада 1 на склад 2. Требования:\n\n'
    '* все или ничего: списание и приход в одной транзакции;\n'
    '* если на складе 1 меньше 10 штук, ничего не меняется;\n'
    '* если на складе 2 этого товара еще нет, строка остатка создается;\n'
    '* ошибка не должна выходить из скрипта наружу: поймай ее и выведи сообщение через `PRINT`.\n\n'
    'Начни скрипт с переменных `DECLARE @from INT = 1, @to INT = 2, @product INT = 1, @qty INT = 10;`.',
    '''DECLARE @from INT = 1, @to INT = 2, @product INT = 1, @qty INT = 10;

BEGIN TRY
    BEGIN TRANSACTION;

    UPDATE Stock SET Quantity = Quantity - @qty
    WHERE WarehouseId = @from AND ProductId = @product AND Quantity >= @qty;
    IF @@ROWCOUNT = 0 THROW 50001, N'Не хватает товара на складе-источнике', 1;

    IF EXISTS (SELECT 1 FROM Stock WHERE WarehouseId = @to AND ProductId = @product)
        UPDATE Stock SET Quantity = Quantity + @qty WHERE WarehouseId = @to AND ProductId = @product;
    ELSE
        INSERT INTO Stock (WarehouseId, ProductId, Quantity) VALUES (@to, @product, @qty);

    COMMIT;
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT N'Перемещение отменено: ' + ERROR_MESSAGE();
END CATCH;''',
    '''DECLARE @from INT = 1, @to INT = 2, @product INT = 1, @qty INT = 10;

UPDATE Stock SET Quantity = Quantity - @qty WHERE WarehouseId = @from AND ProductId = @product;
UPDATE Stock SET Quantity = Quantity + @qty WHERE WarehouseId = @to AND ProductId = @product;''',
    alt='''SET XACT_ABORT ON;
DECLARE @from INT = 1, @to INT = 2, @product INT = 1, @qty INT = 10;
BEGIN TRY
    BEGIN TRAN;
    UPDATE Stock SET Quantity = Quantity - @qty WHERE WarehouseId = @from AND ProductId = @product;   -- CHECK (Quantity >= 0) не даст уйти в минус
    MERGE Stock AS t
    USING (SELECT @to AS WarehouseId, @product AS ProductId) AS s
    ON t.WarehouseId = s.WarehouseId AND t.ProductId = s.ProductId
    WHEN MATCHED THEN UPDATE SET Quantity = t.Quantity + @qty
    WHEN NOT MATCHED THEN INSERT (WarehouseId, ProductId, Quantity) VALUES (@to, @product, @qty);
    COMMIT TRAN;
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK TRAN;
    PRINT ERROR_MESSAGE();
END CATCH;''',
    tests=(('Товара хватает', 'UPDATE Stock SET Quantity = 50 WHERE WarehouseId = 1 AND ProductId = 1;\nINSERT INTO Stock (WarehouseId, ProductId, Quantity) VALUES (2, 1, 3);', TRANSFER_CHECK),
           ('Товара не хватает', 'UPDATE Stock SET Quantity = 5 WHERE WarehouseId = 1 AND ProductId = 1;\nINSERT INTO Stock (WarehouseId, ProductId, Quantity) VALUES (2, 1, 3);', TRANSFER_CHECK),
           ('На складе 2 товара еще нет', '''UPDATE Stock SET Quantity = 50 WHERE WarehouseId = 1 AND ProductId = 1;''', TRANSFER_CHECK)),
    hints=['Списывай только если хватает: условие `AND Quantity >= @qty` прямо в `UPDATE`, потом проверь `@@ROWCOUNT`.',
           'Для склада 2 нужно два варианта: `UPDATE`, если строка есть, иначе `INSERT`.',
           'Шаблон: `BEGIN TRY BEGIN TRANSACTION ... COMMIT END TRY BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK; PRINT ... END CATCH`.'])

ORDER_CHECK = '''SELECT (SELECT COUNT(*) FROM Orders) AS Orders,
       (SELECT COUNT(*) FROM OrderItems) AS Items,
       (SELECT Quantity FROM Stock WHERE WarehouseId = 1 AND ProductId = 1) AS StockMilk,
       (SELECT Quantity FROM Stock WHERE WarehouseId = 1 AND ProductId = 6) AS StockBread,
       (SELECT SUM(i.Quantity * i.UnitPrice) FROM OrderItems i WHERE i.OrderId = (SELECT MAX(Id) FROM Orders WHERE CustomerId = 3)) AS LastOrderTotal,
       (SELECT TOP 1 Status FROM Orders WHERE CustomerId = 3 ORDER BY Id DESC) AS LastStatus;'''
m.problem('place-order', 'Оформить заказ целиком', 2,
    'Клиент 3 заказывает со склада 1: **2 штуки** товара 1 и **1 штуку** товара 6. Оформи заказ одной транзакцией:\n\n'
    '1. создай заказ (`OrderDate` = `\'2026-01-20\'`, статус `new`);\n'
    '2. добавь строки заказа с текущими ценами товаров (`UnitPrice` бери из `Products.Price`);\n'
    '3. спиши товар со склада 1.\n\n'
    'Если какого-то товара не хватает (остаток ушел бы в минус, это запрещает `CHECK`), **ничего** не должно сохраниться: '
    'ни заказа, ни строк, ни списаний. Ошибку поймай и выведи через `PRINT`.',
    '''SET XACT_ABORT ON;
BEGIN TRY
    BEGIN TRANSACTION;

    INSERT INTO Orders (CustomerId, WarehouseId, OrderDate, Status) VALUES (3, 1, '2026-01-20', N'new');
    DECLARE @orderId INT = SCOPE_IDENTITY();

    INSERT INTO OrderItems (OrderId, ProductId, Quantity, UnitPrice)
    SELECT @orderId, p.Id, x.Qty, p.Price
    FROM (VALUES (1, 2), (6, 1)) AS x (ProductId, Qty)
    JOIN Products p ON p.Id = x.ProductId;

    UPDATE s SET s.Quantity = s.Quantity - i.Quantity
    FROM Stock s
    JOIN OrderItems i ON i.ProductId = s.ProductId
    WHERE s.WarehouseId = 1 AND i.OrderId = @orderId;

    COMMIT;
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT N'Заказ не оформлен: ' + ERROR_MESSAGE();
END CATCH;''',
    '''INSERT INTO Orders (CustomerId, WarehouseId, OrderDate, Status) VALUES (3, 1, '2026-01-20', N'new');
DECLARE @orderId INT = SCOPE_IDENTITY();

INSERT INTO OrderItems (OrderId, ProductId, Quantity, UnitPrice) VALUES
(@orderId, 1, 2, 42.50), (@orderId, 6, 1, 24.00);

UPDATE Stock SET Quantity = Quantity - 2 WHERE WarehouseId = 1 AND ProductId = 1;
UPDATE Stock SET Quantity = Quantity - 1 WHERE WarehouseId = 1 AND ProductId = 6;''',
    alt='''BEGIN TRY
    BEGIN TRAN;
    DECLARE @id TABLE (Id INT);
    INSERT INTO Orders (CustomerId, WarehouseId, OrderDate, Status) OUTPUT inserted.Id INTO @id VALUES (3, 1, '2026-01-20', N'new');
    DECLARE @o INT = (SELECT Id FROM @id);
    INSERT INTO OrderItems (OrderId, ProductId, Quantity, UnitPrice) SELECT @o, 1, 2, Price FROM Products WHERE Id = 1;
    INSERT INTO OrderItems (OrderId, ProductId, Quantity, UnitPrice) SELECT @o, 6, 1, Price FROM Products WHERE Id = 6;
    UPDATE Stock SET Quantity = Quantity - 2 WHERE WarehouseId = 1 AND ProductId = 1;
    UPDATE Stock SET Quantity = Quantity - 1 WHERE WarehouseId = 1 AND ProductId = 6;
    COMMIT TRAN;
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK TRAN;
    PRINT ERROR_MESSAGE();
END CATCH;''',
    tests=(('Товара хватает', '''UPDATE Stock SET Quantity = 10 WHERE WarehouseId = 1 AND ProductId IN (1, 6);
UPDATE Products SET Price = 45.00 WHERE Id = 1;''', ORDER_CHECK),
           ('Хлеба нет', '''UPDATE Stock SET Quantity = 10 WHERE WarehouseId = 1 AND ProductId = 1;
UPDATE Stock SET Quantity = 0 WHERE WarehouseId = 1 AND ProductId = 6;''', ORDER_CHECK)),
    hints=['`SET XACT_ABORT ON` в начале: любая ошибка откатит всю транзакцию.',
           'Номер нового заказа: `SCOPE_IDENTITY()` сразу после `INSERT INTO Orders`.',
           'Цены не пиши руками: они берутся из `Products` (во втором тесте цена изменена).'])

SAVE_CHECK = 'SELECT ProductId, Quantity FROM Stock WHERE WarehouseId = 1 AND ProductId IN (2, 3) ORDER BY ProductId;'
m.problem('savepoint', 'Частичный откат: точка сохранения', 3,
    'В одной транзакции нужно:\n\n'
    '1. принять на склад 1 **20 штук** товара 2 (это обязательно должно сохраниться);\n'
    '2. попробовать списать со склада 1 **1000 штук** товара 3. Если не получилось (нарушен `CHECK`), отменить **только это списание**;\n'
    '3. зафиксировать транзакцию.\n\n'
    'Используй `SAVE TRANSACTION` и `TRY/CATCH`. Ошибка не должна выходить наружу.',
    '''BEGIN TRANSACTION;

UPDATE Stock SET Quantity = Quantity + 20 WHERE WarehouseId = 1 AND ProductId = 2;

SAVE TRANSACTION BeforeWriteOff;
BEGIN TRY
    UPDATE Stock SET Quantity = Quantity - 1000 WHERE WarehouseId = 1 AND ProductId = 3;
END TRY
BEGIN CATCH
    ROLLBACK TRANSACTION BeforeWriteOff;
    PRINT N'Списание отменено: ' + ERROR_MESSAGE();
END CATCH;

COMMIT;''',
    '''BEGIN TRANSACTION;

UPDATE Stock SET Quantity = Quantity + 20 WHERE WarehouseId = 1 AND ProductId = 2;

BEGIN TRY
    UPDATE Stock SET Quantity = Quantity - 1000 WHERE WarehouseId = 1 AND ProductId = 3;
END TRY
BEGIN CATCH
    ROLLBACK;
END CATCH;

IF @@TRANCOUNT > 0 COMMIT;''',
    alt='''BEGIN TRAN;
UPDATE Stock SET Quantity = Quantity + 20 WHERE WarehouseId = 1 AND ProductId = 2;
IF (SELECT Quantity FROM Stock WHERE WarehouseId = 1 AND ProductId = 3) >= 1000
    UPDATE Stock SET Quantity = Quantity - 1000 WHERE WarehouseId = 1 AND ProductId = 3;
ELSE
    PRINT N'Списание отменено: не хватает товара';
COMMIT TRAN;''',
    tests=(('Списать не получится', 'UPDATE Stock SET Quantity = 30 WHERE WarehouseId = 1 AND ProductId = 2;\nUPDATE Stock SET Quantity = 40 WHERE WarehouseId = 1 AND ProductId = 3;', SAVE_CHECK),
           ('Списать получится', 'UPDATE Stock SET Quantity = 30 WHERE WarehouseId = 1 AND ProductId = 2;\nUPDATE Stock SET Quantity = 1500 WHERE WarehouseId = 1 AND ProductId = 3;', SAVE_CHECK)),
    hints=['`SAVE TRANSACTION имя` перед рискованной операцией, `ROLLBACK TRANSACTION имя` в `CATCH`.',
           'Обычный `ROLLBACK` без имени отменит и прием 20 штук.'])

PRICES_CHECK = 'SELECT p.Sku, p.Price, p.IsActive FROM Products p WHERE p.Sku IN (SELECT Sku FROM #NewPrices) ORDER BY p.Sku;'
PRICES_SETUP = '''CREATE TABLE #NewPrices (Sku NVARCHAR(20) NOT NULL, Price DECIMAL(10,2) NOT NULL);
INSERT INTO #NewPrices (Sku, Price) VALUES {values};'''
m.problem('price-list', 'Новый прайс: все или ничего', 2,
    'Во временной таблице `#NewPrices (Sku, Price)` лежит новый прайс (ее создает тест). Для всех товаров из прайса нужно '
    '**включить продажу** (`IsActive = 1`) и **поставить новую цену**. Если хоть одна цена недопустима (база отклонит ее '
    'ограничением `CHECK (Price >= 0)`), не должно примениться **ничего**, в том числе включение продажи. '
    'Ошибка не должна выходить наружу.',
    '''SET XACT_ABORT ON;
BEGIN TRY
    BEGIN TRANSACTION;

    UPDATE p SET p.IsActive = 1
    FROM Products p JOIN #NewPrices n ON n.Sku = p.Sku;

    UPDATE p SET p.Price = n.Price
    FROM Products p JOIN #NewPrices n ON n.Sku = p.Sku;

    COMMIT;
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT N'Прайс не применен: ' + ERROR_MESSAGE();
END CATCH;''',
    '''UPDATE p SET p.IsActive = 1
FROM Products p JOIN #NewPrices n ON n.Sku = p.Sku;

UPDATE p SET p.Price = n.Price
FROM Products p JOIN #NewPrices n ON n.Sku = p.Sku;''',
    alt='''BEGIN TRY
    BEGIN TRAN;
    UPDATE p SET p.IsActive = 1, p.Price = n.Price FROM Products p JOIN #NewPrices n ON n.Sku = p.Sku;
    COMMIT TRAN;
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRAN;
    PRINT ERROR_MESSAGE();
END CATCH;''',
    tests=(('Правильный прайс', PRICES_SETUP.format(values="(N'MLK-005', 31.00), (N'GRC-006', 47.50), (N'MLK-001', 43.00)"), PRICES_CHECK),
           ('Одна цена отрицательная', PRICES_SETUP.format(values="(N'MLK-005', 31.00), (N'GRC-006', -1.00), (N'MLK-001', 43.00)"), PRICES_CHECK)),
    hints=['Два `UPDATE` без транзакции: первый успеет примениться, даже если второй упадет.',
           'Оберни оба в транзакцию с `SET XACT_ABORT ON` и `TRY/CATCH`.'])

PAY_CHECK = '''SELECT o.Status, s.ProductId, s.Quantity
FROM Orders o
JOIN OrderItems i ON i.OrderId = o.Id
JOIN Stock s ON s.ProductId = i.ProductId AND s.WarehouseId = o.WarehouseId
WHERE o.Id = 1
ORDER BY s.ProductId;'''
PAY_SETUP = 'UPDATE Orders SET WarehouseId = 1, Status = N\'{status}\' WHERE Id = 1;\nUPDATE Stock SET Quantity = 100 WHERE WarehouseId = 1;'
m.problem('pay-once', 'Оплата без двойного списания', 2,
    'Оплата заказа №1: статус меняется с `new` на `paid`, и товар заказа списывается со склада заказа (`Orders.WarehouseId`). '
    'Пользователь может нажать "Оплатить" дважды, поэтому скрипт должен быть **идемпотентным**: если заказ уже не в статусе `new`, '
    'ничего не меняется (ни статус, ни остатки). Обе операции выполняются в одной транзакции.\n\n'
    'Начни с `DECLARE @id INT = 1;`.',
    '''DECLARE @id INT = 1;
SET XACT_ABORT ON;
BEGIN TRANSACTION;

UPDATE Orders SET Status = N'paid'
WHERE Id = @id AND Status = N'new';

IF @@ROWCOUNT = 1
    UPDATE s SET s.Quantity = s.Quantity - i.Quantity
    FROM Stock s
    JOIN OrderItems i ON i.ProductId = s.ProductId
    JOIN Orders o ON o.Id = i.OrderId AND o.WarehouseId = s.WarehouseId
    WHERE o.Id = @id;

COMMIT;''',
    '''DECLARE @id INT = 1;

UPDATE Orders SET Status = N'paid' WHERE Id = @id;

UPDATE s SET s.Quantity = s.Quantity - i.Quantity
FROM Stock s
JOIN OrderItems i ON i.ProductId = s.ProductId
JOIN Orders o ON o.Id = i.OrderId AND o.WarehouseId = s.WarehouseId
WHERE o.Id = @id;''',
    alt='''DECLARE @id INT = 1;
BEGIN TRAN;
IF EXISTS (SELECT 1 FROM Orders WITH (UPDLOCK, HOLDLOCK) WHERE Id = @id AND Status = N'new')
BEGIN
    UPDATE Stock SET Quantity = Stock.Quantity - i.Quantity
    FROM OrderItems i JOIN Orders o ON o.Id = i.OrderId
    WHERE i.OrderId = @id AND Stock.ProductId = i.ProductId AND Stock.WarehouseId = o.WarehouseId;
    UPDATE Orders SET Status = N'paid' WHERE Id = @id;
END
COMMIT TRAN;''',
    tests=(('Новый заказ', PAY_SETUP.format(status='new'), PAY_CHECK),
           ('Уже оплачен (повторное нажатие)', PAY_SETUP.format(status='paid'), PAY_CHECK),
           ('Уже отправлен', PAY_SETUP.format(status='shipped'), PAY_CHECK)),
    hints=['Меняй статус условием `WHERE Id = @id AND Status = N\'new\'`, а потом смотри `@@ROWCOUNT`: 1 значит "это первая оплата".',
           'Списание делай только если статус действительно сменился.'])

# =====================================================================
m = SqlModule(9, 'programmability', 'Представления, функции, процедуры, триггеры', 'VIEW, скалярные и табличные функции, хранимые процедуры, триггеры')

m.lesson('l1', 'Представления и функции', r'''
Один и тот же запрос "активные товары с категорией" нужен в пяти отчетах. Копировать его в пять мест плохо:
при изменении правил придется править везде. SQL Server позволяет сохранить запрос в базе и дать ему имя.

## Представление (VIEW)

```sql
CREATE VIEW dbo.ActiveProducts AS
SELECT p.Sku, p.Name, c.Name AS Category, p.Price
FROM Products p
JOIN Categories c ON c.Id = p.CategoryId
WHERE p.IsActive = 1;
GO

SELECT * FROM dbo.ActiveProducts WHERE Price < 50;
```

Представление это **сохраненный запрос**, а не копия данных: при каждом обращении он выполняется заново и видит
актуальные строки. С ним работают как с таблицей. Внутри представления нельзя `ORDER BY` (без `TOP`):
сортируют там, где читают.

`CREATE VIEW`, `CREATE FUNCTION`, `CREATE PROCEDURE` и `CREATE TRIGGER` должны быть **первой командой в пакете**,
поэтому перед ними и после них ставят `GO`. Изменить объект можно через `CREATE OR ALTER`.

## Скалярная функция

Возвращает одно значение:

```sql
CREATE OR ALTER FUNCTION dbo.OrderTotal (@OrderId INT)
RETURNS DECIMAL(12, 2)
AS
BEGIN
    DECLARE @total DECIMAL(12, 2);
    SELECT @total = SUM(Quantity * UnitPrice) FROM OrderItems WHERE OrderId = @OrderId;
    RETURN ISNULL(@total, 0);
END;
GO

SELECT Id, dbo.OrderTotal(Id) AS Total FROM Orders;
```

Схему (`dbo.`) у функций указывать обязательно. Скалярная функция вызывается **для каждой строки**, поэтому на больших
таблицах она бывает медленной.

## Табличная функция

Возвращает таблицу и принимает параметры, "представление с параметрами":

```sql
CREATE OR ALTER FUNCTION dbo.LowStock (@Threshold INT)
RETURNS TABLE
AS
RETURN (
    SELECT s.WarehouseId, p.Sku, s.Quantity
    FROM Stock s JOIN Products p ON p.Id = s.ProductId
    WHERE s.Quantity < @Threshold
);
GO

SELECT * FROM dbo.LowStock(10);
```

Такая встроенная (inline) табличная функция работает быстро: оптимизатор подставляет ее текст в запрос.

> **Частая ошибка новичка.** Сделать `SELECT ... INTO NewTable` вместо представления. Получится копия данных
> на момент создания, которая не обновляется.

## Проверь себя

Почему у представления нельзя написать `ORDER BY` внутри?

<details><summary>Ответ</summary>

Представление это набор строк, как таблица, а у таблицы нет порядка. Порядок задают в запросе, который читает
представление.

</details>
''', links=[('Microsoft Learn: CREATE VIEW', f'{ML}/statements/create-view-transact-sql'),
            ('Microsoft Learn: CREATE FUNCTION', f'{ML}/statements/create-function-transact-sql'),
            ('METANIT: представления', f'{MT}/7.1.php')],
    starter='''CREATE OR ALTER FUNCTION dbo.LowStock (@Threshold INT)
RETURNS TABLE
AS
RETURN (
    SELECT s.WarehouseId, p.Sku, s.Quantity
    FROM Stock s JOIN Products p ON p.Id = s.ProductId
    WHERE s.Quantity < @Threshold
);
GO

SELECT * FROM dbo.LowStock(10) ORDER BY WarehouseId, Sku;''')

m.lesson('l2', 'Хранимые процедуры', r'''
Оприходование товара это несколько шагов: проверить количество, обновить остаток или создать строку, записать в журнал.
Если эту логику повторяет каждое приложение, где-нибудь забудут журнал. **Хранимая процедура** хранит такую
последовательность в базе, а приложения просто ее вызывают.

```sql
CREATE OR ALTER PROCEDURE dbo.ReceiveStock
    @WarehouseId INT,
    @ProductId INT,
    @Qty INT
AS
BEGIN
    SET NOCOUNT ON;          -- не отправлять сообщения "затронуто строк"
    SET XACT_ABORT ON;

    IF @Qty <= 0
        THROW 50001, N'Количество должно быть больше нуля', 1;

    BEGIN TRANSACTION;
    UPDATE Stock SET Quantity = Quantity + @Qty WHERE WarehouseId = @WarehouseId AND ProductId = @ProductId;
    IF @@ROWCOUNT = 0
        INSERT INTO Stock (WarehouseId, ProductId, Quantity) VALUES (@WarehouseId, @ProductId, @Qty);
    INSERT INTO StockMovements (WarehouseId, ProductId, Delta, Reason) VALUES (@WarehouseId, @ProductId, @Qty, N'receipt');
    COMMIT;
END;
GO

EXEC dbo.ReceiveStock @WarehouseId = 1, @ProductId = 5, @Qty = 12;
```

## Выходные параметры

Процедура может вернуть значения через параметры с `OUTPUT`:

```sql
CREATE OR ALTER PROCEDURE dbo.CustomerStats
    @CustomerId INT,
    @Orders INT OUTPUT,
    @Spent DECIMAL(12, 2) OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    SELECT @Orders = COUNT(DISTINCT o.Id), @Spent = ISNULL(SUM(i.Quantity * i.UnitPrice), 0)
    FROM Orders o JOIN OrderItems i ON i.OrderId = o.Id
    WHERE o.CustomerId = @CustomerId AND o.Status <> N'cancelled';
END;
GO

DECLARE @o INT, @s DECIMAL(12, 2);
EXEC dbo.CustomerStats @CustomerId = 1, @Orders = @o OUTPUT, @Spent = @s OUTPUT;
SELECT @o AS Orders, @s AS Spent;
```

`OUTPUT` пишется **и** в объявлении процедуры, **и** при вызове. Еще процедура может вернуть наборы строк обычным `SELECT`
и код возврата через `RETURN n`.

## Процедура или функция

| | Функция | Процедура |
|---|---|---|
| вызов | внутри запроса: `SELECT dbo.F(x)` | отдельной командой `EXEC` |
| может менять данные | нет | да |
| транзакции, `TRY/CATCH`, `THROW` | нет | да |

## Процедуры и приложение

Из C# процедуру вызывают так же, как запрос, с параметрами (это будет в модуле ADO.NET). Параметры защищают
от SQL-инъекций: значение никогда не склеивается с текстом запроса.

> **Частая ошибка новичка.** Склеивать SQL внутри процедуры из параметров и выполнять через `EXEC(@sql)`.
> Это та же SQL-инъекция. Если динамический SQL действительно нужен, используют `sp_executesql` с параметрами.

## Проверь себя

Как получить значение `@Spent` из процедуры, если забыть `OUTPUT` при вызове?

<details><summary>Ответ</summary>

Никак: без `OUTPUT` при вызове переменная передается как обычный входной параметр, и после вызова в ней останется старое значение.

</details>
''', links=[('Microsoft Learn: CREATE PROCEDURE', f'{ML}/statements/create-procedure-transact-sql'),
            ('Microsoft Learn: THROW', f'{ML}/language-elements/throw-transact-sql'),
            ('METANIT: хранимые процедуры', f'{MT}/8.1.php')],
    starter='''CREATE OR ALTER PROCEDURE dbo.CustomerStats
    @CustomerId INT,
    @Orders INT OUTPUT,
    @Spent DECIMAL(12, 2) OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    SELECT @Orders = COUNT(DISTINCT o.Id), @Spent = ISNULL(SUM(i.Quantity * i.UnitPrice), 0)
    FROM Orders o JOIN OrderItems i ON i.OrderId = o.Id
    WHERE o.CustomerId = @CustomerId AND o.Status <> N'cancelled';
END;
GO

DECLARE @o INT, @s DECIMAL(12, 2);
EXEC dbo.CustomerStats @CustomerId = 1, @Orders = @o OUTPUT, @Spent = @s OUTPUT;
SELECT @o AS Orders, @s AS Spent;''')

m.lesson('l3', 'Триггеры', r'''
Нужно, чтобы **любое** изменение остатков попадало в журнал: из приложения, из процедуры, из ручного запроса
администратора. Договориться "все пишем в журнал" не получится, кто-нибудь забудет. **Триггер** это код, который
база запускает сама после `INSERT`, `UPDATE` или `DELETE` в таблице.

```sql
CREATE OR ALTER TRIGGER trg_Stock_Log
ON Stock
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    INSERT INTO StockMovements (WarehouseId, ProductId, Delta, Reason)
    SELECT i.WarehouseId, i.ProductId, i.Quantity - d.Quantity, N'update'
    FROM inserted i
    JOIN deleted d ON d.WarehouseId = i.WarehouseId AND d.ProductId = i.ProductId
    WHERE i.Quantity <> d.Quantity;
END;
```

## inserted и deleted

Внутри триггера есть две псевдотаблицы:

| Операция | `inserted` | `deleted` |
|---|---|---|
| `INSERT` | новые строки | пусто |
| `DELETE` | пусто | удаленные строки |
| `UPDATE` | строки после изменения | строки до изменения |

## Главное правило: триггер срабатывает один раз на команду

Не на строку, а на **всю команду**. `UPDATE Stock SET Quantity = Quantity + 1 WHERE ProductId = 2` изменит три строки
(по одной на склад), а триггер выполнится **один раз**, и в `inserted` будет три строки. Поэтому триггер пишут через
наборы (`INSERT ... SELECT ... FROM inserted`), а не через переменные:

```sql
-- НЕПРАВИЛЬНО: при изменении трех строк в журнал попадет одна
DECLARE @delta INT;
SELECT @delta = i.Quantity - d.Quantity FROM inserted i JOIN deleted d ON ...;
INSERT INTO StockMovements (...) VALUES (..., @delta, ...);
```

## Когда триггер уместен

* журнал изменений (аудит);
* сложные проверки, которые не выражаются через `CHECK` и внешние ключи;
* поддержка производных данных.

Бизнес-логику в триггерах лучше не прятать: их не видно в коде приложения, и поведение базы становится неожиданным.
Триггер выполняется внутри той же транзакции, что и команда: ошибка в триггере откатит и саму команду.

''' + PG + r''' В PostgreSQL триггер это функция плюс `CREATE TRIGGER ... FOR EACH ROW`, и есть `NEW` и `OLD`.
> В SQL Server триггеров "на строку" нет, только на команду, и вместо `NEW`/`OLD` таблицы `inserted`/`deleted`.

> **Частая ошибка новичка.** Писать триггер в расчете на одну строку. Он ломается на первой массовой операции.

## Проверь себя

Сколько раз выполнится триггер `AFTER UPDATE` на команду `UPDATE Stock SET Quantity = 0 WHERE WarehouseId = 3`,
если команда изменила 15 строк?

<details><summary>Ответ</summary>

Один раз. В `inserted` и `deleted` будет по 15 строк.

</details>
''', links=[('Microsoft Learn: CREATE TRIGGER', f'{ML}/statements/create-trigger-transact-sql'),
            ('Microsoft Learn: inserted и deleted', 'https://learn.microsoft.com/ru-ru/sql/relational-databases/triggers/use-the-inserted-and-deleted-tables'),
            ('METANIT: триггеры', f'{MT}/10.1.php')],
    starter='''CREATE OR ALTER TRIGGER trg_Stock_Log
ON Stock
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    INSERT INTO StockMovements (WarehouseId, ProductId, Delta, Reason)
    SELECT i.WarehouseId, i.ProductId, i.Quantity - d.Quantity, N'update'
    FROM inserted i
    JOIN deleted d ON d.WarehouseId = i.WarehouseId AND d.ProductId = i.ProductId
    WHERE i.Quantity <> d.Quantity;
END;
GO

UPDATE Stock SET Quantity = Quantity + 1 WHERE ProductId = 2;
SELECT WarehouseId, ProductId, Delta, Reason FROM StockMovements;''')

# ---------------------------------------------------------------- задачи s09
VIEW_CHECK = '''INSERT INTO Products (Sku, Name, CategoryId, SupplierId, Price, WeightKg, IsActive, CreatedAt)
VALUES (N'CHK-VIEW', N'Добавлен после представления', 6, 2, 19.00, 0.200, 1, '2026-01-01');
UPDATE Products SET IsActive = 0 WHERE Sku = N'MLK-001';
SELECT Sku, Name, Category, Price FROM dbo.ActiveProducts ORDER BY Sku;'''
m.problem('view', 'Представление активных товаров', 1,
    'Создай представление `dbo.ActiveProducts` со столбцами `Sku`, `Name`, `Category` (название категории) и `Price` '
    'для товаров в продаже. Проверка добавит новый товар и снимет один с продажи, а потом прочитает представление: '
    'оно должно показать актуальные данные.',
    '''CREATE VIEW dbo.ActiveProducts AS
SELECT p.Sku, p.Name, c.Name AS Category, p.Price
FROM Products p
JOIN Categories c ON c.Id = p.CategoryId
WHERE p.IsActive = 1;''',
    '''SELECT p.Sku, p.Name, c.Name AS Category, p.Price
INTO ActiveProducts
FROM Products p
JOIN Categories c ON c.Id = p.CategoryId
WHERE p.IsActive = 1;''',
    alt='''CREATE OR ALTER VIEW dbo.ActiveProducts (Sku, Name, Category, Price) AS
SELECT p.Sku, p.Name, (SELECT c.Name FROM Categories c WHERE c.Id = p.CategoryId), p.Price
FROM dbo.Products AS p
WHERE p.IsActive <> 0;''',
    tests=((BASE, None, VIEW_CHECK),),
    hints=['`CREATE VIEW dbo.ActiveProducts AS SELECT ...`', 'Заготовка создает таблицу-копию, которая не видит новые товары.'])

FN_CHECK = '''SELECT Id, dbo.OrderTotal(Id) AS Total FROM Orders
UNION ALL
SELECT -1, dbo.OrderTotal(-1)
ORDER BY Id;'''
m.problem('order-total-fn', 'Скалярная функция суммы заказа', 2,
    'Создай функцию `dbo.OrderTotal(@OrderId INT)`, которая возвращает `DECIMAL(12, 2)`: сумму строк заказа '
    '(количество × цена). Для заказа без строк или несуществующего заказа функция возвращает `0`, а не `NULL`.',
    '''CREATE FUNCTION dbo.OrderTotal (@OrderId INT)
RETURNS DECIMAL(12, 2)
AS
BEGIN
    DECLARE @total DECIMAL(12, 2);
    SELECT @total = SUM(Quantity * UnitPrice) FROM OrderItems WHERE OrderId = @OrderId;
    RETURN ISNULL(@total, 0);
END;''',
    '''CREATE FUNCTION dbo.OrderTotal (@OrderId INT)
RETURNS DECIMAL(12, 2)
AS
BEGIN
    RETURN (SELECT SUM(Quantity * UnitPrice) FROM OrderItems WHERE OrderId = @OrderId);
END;''',
    alt='''CREATE OR ALTER FUNCTION dbo.OrderTotal (@OrderId INT)
RETURNS DECIMAL(12, 2)
WITH SCHEMABINDING
AS
BEGIN
    RETURN COALESCE((SELECT SUM(i.Quantity * i.UnitPrice) FROM dbo.OrderItems AS i WHERE i.OrderId = @OrderId), 0);
END;''',
    tests=((BASE, None, FN_CHECK), ('Заказ без строк', '''INSERT INTO Orders (CustomerId, WarehouseId, OrderDate, Status) VALUES (1, 1, '2026-01-01', N'new');''', FN_CHECK)),
    hints=['`SUM` по пустому набору дает `NULL`: оберни в `ISNULL(..., 0)` или `COALESCE`.'])

TVF_CHECK = '''SELECT 5 AS Threshold, WarehouseId, Sku, Quantity FROM dbo.LowStock(5)
UNION ALL
SELECT 30, WarehouseId, Sku, Quantity FROM dbo.LowStock(30)
ORDER BY Threshold, WarehouseId, Sku;'''
m.problem('low-stock-fn', 'Табличная функция малых остатков', 2,
    'Создай встроенную табличную функцию `dbo.LowStock(@Threshold INT)`, которая возвращает остатки **меньше** порога: '
    'столбцы `WarehouseId`, `Sku` (артикул товара) и `Quantity`. Товары, снятые с продажи, не показывать.',
    '''CREATE FUNCTION dbo.LowStock (@Threshold INT)
RETURNS TABLE
AS
RETURN (
    SELECT s.WarehouseId, p.Sku, s.Quantity
    FROM Stock s
    JOIN Products p ON p.Id = s.ProductId
    WHERE s.Quantity < @Threshold AND p.IsActive = 1
);''',
    '''CREATE FUNCTION dbo.LowStock (@Threshold INT)
RETURNS TABLE
AS
RETURN (
    SELECT WarehouseId, ProductId AS Sku, Quantity
    FROM Stock
    WHERE Quantity <= @Threshold
);''',
    alt='''CREATE OR ALTER FUNCTION dbo.LowStock (@Threshold INT)
RETURNS @r TABLE (WarehouseId INT, Sku NVARCHAR(20), Quantity INT)
AS
BEGIN
    INSERT INTO @r SELECT s.WarehouseId, p.Sku, s.Quantity FROM Stock s JOIN Products p ON p.Id = s.ProductId
    WHERE s.Quantity < @Threshold AND p.IsActive <> 0;
    RETURN;
END;''',
    tests=((BASE, None, TVF_CHECK),),
    hints=['Встроенная табличная функция: `RETURNS TABLE AS RETURN (SELECT ...)`.', 'Строго меньше порога: `<`.'])

RECEIVE_CHECK = '''EXEC dbo.ReceiveStock @WarehouseId = 1, @ProductId = 1, @Qty = 5;
EXEC dbo.ReceiveStock @WarehouseId = 2, @ProductId = 30, @Qty = 7;
DECLARE @err INT = 0;
BEGIN TRY EXEC dbo.ReceiveStock @WarehouseId = 1, @ProductId = 1, @Qty = 0; END TRY BEGIN CATCH SET @err = ERROR_NUMBER(); END CATCH;
SELECT (SELECT Quantity FROM Stock WHERE WarehouseId = 1 AND ProductId = 1) AS Stock1,
       (SELECT Quantity FROM Stock WHERE WarehouseId = 2 AND ProductId = 30) AS Stock2,
       @err AS ErrorNumber,
       (SELECT COUNT(*) FROM StockMovements WHERE Reason = N'receipt') AS Movements,
       (SELECT SUM(Delta) FROM StockMovements) AS TotalDelta;'''
m.problem('receive-proc', 'Процедура оприходования', 2,
    'Создай процедуру `dbo.ReceiveStock @WarehouseId INT, @ProductId INT, @Qty INT`:\n\n'
    '* если `@Qty <= 0`, бросает ошибку с номером **50001** (`THROW 50001, ...`) и ничего не меняет;\n'
    '* увеличивает остаток товара на складе, а если строки остатка нет, создает ее;\n'
    '* пишет в `StockMovements` строку с `Delta = @Qty` и `Reason = \'receipt\'`;\n'
    '* изменение остатка и запись в журнал выполняются в одной транзакции.',
    '''CREATE PROCEDURE dbo.ReceiveStock
    @WarehouseId INT,
    @ProductId INT,
    @Qty INT
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    IF @Qty <= 0
        THROW 50001, N'Количество должно быть больше нуля', 1;

    BEGIN TRANSACTION;
    UPDATE Stock SET Quantity = Quantity + @Qty
    WHERE WarehouseId = @WarehouseId AND ProductId = @ProductId;
    IF @@ROWCOUNT = 0
        INSERT INTO Stock (WarehouseId, ProductId, Quantity) VALUES (@WarehouseId, @ProductId, @Qty);
    INSERT INTO StockMovements (WarehouseId, ProductId, Delta, Reason) VALUES (@WarehouseId, @ProductId, @Qty, N'receipt');
    COMMIT;
END;''',
    '''CREATE PROCEDURE dbo.ReceiveStock
    @WarehouseId INT,
    @ProductId INT,
    @Qty INT
AS
BEGIN
    UPDATE Stock SET Quantity = Quantity + @Qty
    WHERE WarehouseId = @WarehouseId AND ProductId = @ProductId;
END;''',
    alt='''CREATE OR ALTER PROCEDURE dbo.ReceiveStock @WarehouseId INT, @ProductId INT, @Qty INT
AS
BEGIN
    SET NOCOUNT ON;
    IF @Qty < 1 BEGIN; THROW 50001, N'Неверное количество', 1; END;
    BEGIN TRY
        BEGIN TRAN;
        MERGE Stock AS t
        USING (SELECT @WarehouseId AS W, @ProductId AS P) AS s ON t.WarehouseId = s.W AND t.ProductId = s.P
        WHEN MATCHED THEN UPDATE SET Quantity = t.Quantity + @Qty
        WHEN NOT MATCHED THEN INSERT (WarehouseId, ProductId, Quantity) VALUES (@WarehouseId, @ProductId, @Qty);
        INSERT INTO StockMovements (WarehouseId, ProductId, Delta, Reason) VALUES (@WarehouseId, @ProductId, @Qty, N'receipt');
        COMMIT TRAN;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRAN;
        THROW;
    END CATCH;
END;''',
    tests=((BASE, 'DELETE FROM Stock WHERE WarehouseId = 2 AND ProductId = 30;\nUPDATE Stock SET Quantity = 10 WHERE WarehouseId = 1 AND ProductId = 1;', RECEIVE_CHECK),),
    hints=['`THROW 50001, N\'текст\', 1;` бросает ошибку с нужным номером.',
           'После `UPDATE` проверь `@@ROWCOUNT`: 0 значит, что строки остатка нет и ее надо вставить.',
           'Перед `THROW` внутри `IF` без `BEGIN ... END` предыдущая команда должна заканчиваться точкой с запятой.'])

STATS_CHECK = '''DECLARE @o INT, @s DECIMAL(12, 2);
DECLARE @r TABLE (CustomerId INT, Orders INT, Spent DECIMAL(12, 2));
EXEC dbo.CustomerStats @CustomerId = 1, @Orders = @o OUTPUT, @Spent = @s OUTPUT; INSERT INTO @r VALUES (1, @o, @s);
EXEC dbo.CustomerStats @CustomerId = 7, @Orders = @o OUTPUT, @Spent = @s OUTPUT; INSERT INTO @r VALUES (7, @o, @s);
EXEC dbo.CustomerStats @CustomerId = 14, @Orders = @o OUTPUT, @Spent = @s OUTPUT; INSERT INTO @r VALUES (14, @o, @s);
EXEC dbo.CustomerStats @CustomerId = 999, @Orders = @o OUTPUT, @Spent = @s OUTPUT; INSERT INTO @r VALUES (999, @o, @s);
SELECT CustomerId, Orders, Spent FROM @r ORDER BY CustomerId;'''
m.problem('stats-proc', 'Процедура с выходными параметрами', 2,
    'Создай процедуру `dbo.CustomerStats @CustomerId INT, @Orders INT OUTPUT, @Spent DECIMAL(12, 2) OUTPUT`, которая '
    'возвращает через параметры число **не отмененных** заказов клиента и их общую сумму. Для клиента без заказов '
    '(и для несуществующего) оба значения равны `0`.',
    '''CREATE PROCEDURE dbo.CustomerStats
    @CustomerId INT,
    @Orders INT OUTPUT,
    @Spent DECIMAL(12, 2) OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    SELECT @Orders = COUNT(*) FROM Orders WHERE CustomerId = @CustomerId AND Status <> N'cancelled';
    SELECT @Spent = ISNULL(SUM(i.Quantity * i.UnitPrice), 0)
    FROM Orders o
    JOIN OrderItems i ON i.OrderId = o.Id
    WHERE o.CustomerId = @CustomerId AND o.Status <> N'cancelled';
END;''',
    '''CREATE PROCEDURE dbo.CustomerStats
    @CustomerId INT,
    @Orders INT OUTPUT,
    @Spent DECIMAL(12, 2) OUTPUT
AS
BEGIN
    SELECT COUNT(*) AS Orders FROM Orders WHERE CustomerId = @CustomerId;
END;''',
    alt='''CREATE OR ALTER PROCEDURE dbo.CustomerStats @CustomerId INT, @Orders INT OUTPUT, @Spent DECIMAL(12, 2) OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    SET @Orders = (SELECT COUNT(*) FROM Orders WHERE CustomerId = @CustomerId AND Status IN (N'new', N'paid', N'shipped'));
    SET @Spent = COALESCE((SELECT SUM(i.Quantity * i.UnitPrice) FROM OrderItems i
                           WHERE i.OrderId IN (SELECT Id FROM Orders WHERE CustomerId = @CustomerId AND Status IN (N'new', N'paid', N'shipped'))), 0);
END;''',
    tests=((BASE, None, STATS_CHECK),),
    hints=['Значение в выходной параметр: `SELECT @Orders = COUNT(*) ...` или `SET @Orders = (SELECT ...)`.',
           'Сумма по пустому набору это `NULL`: оберни в `ISNULL(..., 0)`.',
           'Заказ без строк тоже заказ: считай заказы отдельно от суммы, иначе `JOIN` со строками его потеряет.'])

TRIGGER_CHECK = '''UPDATE Stock SET Quantity = Quantity + 5 WHERE WarehouseId = 1 AND ProductId = 1;
UPDATE Stock SET Quantity = Quantity - 1 WHERE ProductId = 2 AND Quantity > 0;
UPDATE Stock SET Quantity = Quantity WHERE ProductId = 3;
INSERT INTO Stock (WarehouseId, ProductId, Quantity) SELECT 3, 29, 4 WHERE NOT EXISTS (SELECT 1 FROM Stock WHERE WarehouseId = 3 AND ProductId = 29);
SELECT WarehouseId, ProductId, Delta, Reason FROM StockMovements ORDER BY WarehouseId, ProductId, Delta;'''
m.problem('stock-trigger', 'Триггер журнала остатков', 3,
    'Создай триггер на таблице `Stock`, который после **каждого изменения остатков** (`UPDATE`) пишет в `StockMovements` строку '
    'на каждую измененную строку остатка: `WarehouseId`, `ProductId`, `Delta` (новое количество минус старое) и `Reason = \'update\'`. '
    'Если количество не изменилось, запись не нужна. Вставка новых строк остатка в журнал не пишется.\n\n'
    'Проверка обновит одну строку, потом сразу несколько, потом "обновит" без изменения.',
    '''CREATE TRIGGER trg_Stock_Log
ON Stock
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    INSERT INTO StockMovements (WarehouseId, ProductId, Delta, Reason)
    SELECT i.WarehouseId, i.ProductId, i.Quantity - d.Quantity, N'update'
    FROM inserted i
    JOIN deleted d ON d.WarehouseId = i.WarehouseId AND d.ProductId = i.ProductId
    WHERE i.Quantity <> d.Quantity;
END;''',
    '''CREATE TRIGGER trg_Stock_Log
ON Stock
AFTER UPDATE
AS
BEGIN
    DECLARE @w INT, @p INT, @delta INT;
    SELECT @w = i.WarehouseId, @p = i.ProductId, @delta = i.Quantity - d.Quantity
    FROM inserted i
    JOIN deleted d ON d.WarehouseId = i.WarehouseId AND d.ProductId = i.ProductId;
    INSERT INTO StockMovements (WarehouseId, ProductId, Delta, Reason) VALUES (@w, @p, @delta, N'update');
END;''',
    alt='''CREATE OR ALTER TRIGGER dbo.trg_Stock_Log ON dbo.Stock
FOR UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    IF NOT UPDATE(Quantity) RETURN;
    INSERT INTO dbo.StockMovements (WarehouseId, ProductId, Delta, Reason)
    SELECT d.WarehouseId, d.ProductId, i.Quantity - d.Quantity, N'update'
    FROM deleted d
    JOIN inserted i ON i.WarehouseId = d.WarehouseId AND i.ProductId = d.ProductId
    WHERE i.Quantity - d.Quantity <> 0;
END;''',
    tests=((BASE, None, TRIGGER_CHECK),),
    hints=['Триггер срабатывает один раз на всю команду, даже если она изменила много строк.',
           'Пиши `INSERT INTO StockMovements (...) SELECT ... FROM inserted JOIN deleted ...` без переменных.',
           'Условие `WHERE i.Quantity <> d.Quantity` уберет строки без изменений.'])
