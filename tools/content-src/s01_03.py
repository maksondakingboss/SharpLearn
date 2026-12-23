from sqlfw import *

PG = '> **Если помнишь PostgreSQL.**'

# =====================================================================
m = SqlModule(1, 'select', 'SELECT: выборка данных', 'SELECT, WHERE, ORDER BY, TOP, NULL, выражения и CASE')

m.lesson('l1', 'SELECT, WHERE и ORDER BY', r'''
Представь склад с картотекой: тысячи карточек товаров. Ты просишь кладовщика: "дай мне артикулы и цены всех молочных
товаров дешевле 50 гривен, от дешевых к дорогим". Кладовщик не меняет картотеку, он только **выбирает** нужные
карточки и выписывает нужные поля. Это и есть `SELECT`.

База данных хранит данные в **таблицах**: строки это записи (один товар), столбцы это поля (артикул, цена).
Язык запросов называется **SQL**, а у Microsoft SQL Server свой диалект **T-SQL**.

## Самый простой запрос

```sql
SELECT Sku, Name, Price
FROM Products;
```

* `SELECT` перечисляет **столбцы**, которые нужны (`*` значит все, но в рабочем коде так не делают);
* `FROM` говорит, из какой таблицы;
* точка с запятой в конце не обязательна, но это хорошая привычка.

## WHERE: фильтр строк

```sql
SELECT Sku, Name, Price
FROM Products
WHERE IsActive = 1 AND Price < 50;
```

| Условие | Пример |
|---|---|
| сравнение | `Price >= 100`, `Status <> N'cancelled'` |
| и / или / не | `A AND B`, `A OR B`, `NOT A` |
| диапазон (включительно) | `Price BETWEEN 30 AND 60` |
| список | `CategoryId IN (5, 6, 7)` |
| шаблон | `Name LIKE N'Сок%'` (`%` любые символы, `_` один символ) |
| пусто | `SupplierId IS NULL`, `Email IS NOT NULL` |

Строки пишут в одинарных кавычках. Для русских букв перед кавычкой ставят `N`: `N'Киев'`, так строка будет в Unicode.

## NULL: значения нет

`NULL` значит "неизвестно". С ним нельзя сравнивать через `=`: результат сравнения с `NULL` тоже неизвестен,
и строка не попадет в выборку.

```sql
SELECT Name FROM Products WHERE SupplierId = NULL;    -- всегда пусто!
SELECT Name FROM Products WHERE SupplierId IS NULL;   -- правильно
```

## ORDER BY: сортировка

```sql
SELECT Name, Price
FROM Products
ORDER BY Price DESC, Name;     -- по убыванию цены, при равной цене по названию
```

**Без `ORDER BY` порядок строк не гарантирован.** Сегодня строки пришли по порядку, завтра после добавления индекса
по-другому. Если порядок важен, пиши `ORDER BY` всегда. Хорошая привычка: добавлять второй столбец сортировки
("при равной цене по артикулу"), чтобы порядок был однозначным.

## TOP и DISTINCT

```sql
SELECT TOP 5 Name, Price FROM Products ORDER BY Price DESC;   -- 5 самых дорогих
SELECT DISTINCT City FROM Suppliers;                          -- города без повторов
```

## Псевдонимы

`AS` дает столбцу или таблице другое имя в результате:

```sql
SELECT Sku AS Артикул, Price AS Цена FROM Products AS p;
```

## Порядок выполнения

Пишем `SELECT ... FROM ... WHERE ... ORDER BY`, но база выполняет в другом порядке: сначала `FROM`, потом `WHERE`,
потом `SELECT`, и в конце `ORDER BY`. Поэтому псевдоним из `SELECT` можно использовать в `ORDER BY`, но **нельзя в `WHERE`**.

''' + PG + r''' В T-SQL нет `LIMIT`: вместо `LIMIT 5` пишут `TOP 5` после `SELECT` или `OFFSET 0 ROWS FETCH NEXT 5 ROWS ONLY`
> после `ORDER BY`. Нет `ILIKE`: сравнение строк обычно и так без учета регистра (это настройка базы, collation).
> Логический тип называется `BIT` и хранит `1` и `0`, а не `true` и `false`.

> **Частая ошибка новичка.** Писать `WHERE Email = NULL` и удивляться пустому результату. Только `IS NULL`.

## Проверь себя

Почему запрос `SELECT Name AS N FROM Products WHERE N LIKE N'М%'` не сработает?

<details><summary>Ответ</summary>

`WHERE` выполняется раньше `SELECT`, и псевдонима `N` в этот момент еще нет. Нужно писать `WHERE Name LIKE N'М%'`.

</details>
''', links=[('Microsoft Learn: SELECT', f'{ML}/queries/select-transact-sql'),
            ('Microsoft Learn: WHERE', f'{ML}/queries/where-transact-sql'),
            ('METANIT: выборка данных', f'{MT}/4.1.php')],
    starter='''-- Учебная база склада. Ctrl+Enter выполняет запрос.
SELECT Sku, Name, Price
FROM Products
WHERE IsActive = 1 AND Price < 50
ORDER BY Price, Sku;''')

m.lesson('l2', 'Выражения, функции и CASE', r'''
В `SELECT` можно не только брать столбцы, но и **вычислять**: как в Excel, где в ячейке формула от других ячеек.

## Арифметика и округление

```sql
SELECT Sku, Price, Price * 1.2 AS PriceWithVat, ROUND(Price * 1.2, 2) AS Rounded
FROM Products;
```

Тип результата зависит от типов операндов. Деление двух целых чисел целочисленное: `7 / 2` это `3`.
Чтобы получить `3.5`, хотя бы одно число должно быть дробным: `7 / 2.0` или `CAST(7 AS DECIMAL(10,2)) / 2`.

## Строки

| Функция | Что делает | Пример |
|---|---|---|
| `LEN(s)` | длина | `LEN(Name)` |
| `UPPER`, `LOWER` | регистр | `UPPER(Sku)` |
| `LEFT(s, n)`, `RIGHT(s, n)` | первые / последние n символов | `LEFT(Sku, 3)` |
| `SUBSTRING(s, start, len)` | часть строки (нумерация с 1) | `SUBSTRING(Sku, 5, 3)` |
| `CONCAT(a, b, ...)` или `a + b` | склейка | `CONCAT(Name, N' (', Sku, N')')` |
| `REPLACE(s, a, b)` | замена | `REPLACE(Phone, N'+380', N'0')` |
| `TRIM(s)` | убрать пробелы по краям | `TRIM(Name)` |

`CONCAT` превращает `NULL` в пустую строку, а `+` с `NULL` дает `NULL`.

## Даты

```sql
SELECT OrderDate,
       YEAR(OrderDate) AS Y, MONTH(OrderDate) AS M,
       DATEADD(DAY, 7, OrderDate) AS PlusWeek,
       DATEDIFF(DAY, OrderDate, '2026-01-01') AS DaysToNewYear
FROM Orders;
```

`GETDATE()` возвращает текущие дату и время. Даты в тексте пиши в формате `'2025-12-31'`: он понимается одинаково на любом сервере.

## NULL в выражениях

Любая арифметика с `NULL` дает `NULL`. Подставить значение по умолчанию помогает `COALESCE` (первое не `NULL`
значение из списка) или `ISNULL` (только T-SQL, два аргумента):

```sql
SELECT Name, COALESCE(Phone, N'нет телефона') AS Phone FROM Suppliers;
```

## CASE: если-то в запросе

```sql
SELECT ProductId, Quantity,
       CASE
           WHEN Quantity = 0 THEN N'нет'
           WHEN Quantity < 20 THEN N'мало'
           ELSE N'достаточно'
       END AS Status
FROM Stock;
```

Условия проверяются сверху вниз, срабатывает первое подходящее. Без `ELSE` для остальных строк будет `NULL`.

## Постраничный вывод: OFFSET и FETCH

```sql
SELECT Name FROM Products
ORDER BY Name, Id
OFFSET 10 ROWS FETCH NEXT 10 ROWS ONLY;    -- вторая страница по 10
```

`OFFSET` работает только вместе с `ORDER BY`. Так делают пагинацию в веб-приложениях, и именно такой SQL
генерирует EF Core для `.Skip(10).Take(10)`.

''' + PG + r''' Склейка строк в PostgreSQL это `||`, в T-SQL `+` или `CONCAT`. Вместо `EXTRACT(YEAR FROM d)`
> есть `YEAR(d)` и `DATEPART(YEAR, d)`, а вместо `d + INTERVAL '7 days'` пишут `DATEADD(DAY, 7, d)`.

> **Частая ошибка новичка.** `AVG` и деление целых: `SUM(Quantity) / COUNT(*)` для целых столбцов отбросит дробную часть.

## Проверь себя

Что вернет `SELECT CONCAT(N'Тел: ', NULL), N'Тел: ' + NULL`?

<details><summary>Ответ</summary>

`Тел: ` и `NULL`: `CONCAT` считает `NULL` пустой строкой, а `+` с `NULL` дает `NULL`.

</details>
''', links=[('Microsoft Learn: CASE', f'{ML}/language-elements/case-transact-sql'),
            ('Microsoft Learn: функции даты', f'{ML}/functions/date-and-time-data-types-and-functions-transact-sql'),
            ('METANIT: функции для работы со строками', f'{MT}/5.1.php')],
    starter='''SELECT Name,
       Price,
       ROUND(Price * 1.2, 2) AS PriceWithVat,
       CASE WHEN Price >= 100 THEN N'дорого' ELSE N'недорого' END AS Segment
FROM Products
ORDER BY Price DESC;''')

# ---------------------------------------------------------------- задачи s01
EXTRA_PRODUCTS = '''INSERT INTO Products (Sku, Name, CategoryId, SupplierId, Price, WeightKg, IsActive, CreatedAt) VALUES
(N'TST-001', N'Тестовый товар дешевый', 7, NULL, 10.00, NULL, 1, '2025-06-01'),
(N'TST-002', N'Снятый с продажи дешевый', 7, 3, 5.00, 0.100, 0, '2025-06-01'),
(N'TST-003', N'Сок томатный', 8, 6, 49.99, 1.000, 1, '2025-06-01'),
(N'TST-004', N'Граница цены', 7, 3, 50.00, 1.000, 1, '2025-06-01');'''

m.problem('cheap-active', 'Недорогие товары в продаже', 1,
    'Выведи артикул (`Sku`), название (`Name`) и цену (`Price`) товаров, которые **в продаже** (`IsActive = 1`) '
    'и стоят **меньше 50** гривен. Отсортируй по цене, при равной цене по артикулу.',
    '''SELECT Sku, Name, Price
FROM Products
WHERE IsActive = 1 AND Price < 50
ORDER BY Price, Sku;''',
    '''-- Выведи Sku, Name, Price дешевых товаров в продаже
SELECT Sku, Name, Price
FROM Products;''',
    alt='''SELECT TOP 100 PERCENT Sku, Name, Price
FROM Products
WHERE NOT (IsActive = 0 OR Price >= 50)
ORDER BY Price ASC, Sku ASC;''',
    ordered=True,
    tests=((BASE, None, None), ('Граничные цены и снятые с продажи', EXTRA_PRODUCTS, None)),
    hints=['Два условия соединяются через `AND`.', 'Сортировка по двум столбцам: `ORDER BY Price, Sku`.',
           'Товар ровно за 50 не подходит: нужно строгое `<`.'])

m.problem('no-supplier', 'Товары без поставщика', 1,
    'У некоторых товаров поставщик не указан (`SupplierId` пустой). Выведи их артикулы и названия.',
    '''SELECT Sku, Name
FROM Products
WHERE SupplierId IS NULL;''',
    '''SELECT Sku, Name
FROM Products
WHERE SupplierId = NULL;''',
    alt='''SELECT Sku, Name
FROM Products
WHERE ISNULL(SupplierId, -1) = -1;''',
    tests=((BASE, None, None), ('Новые товары без поставщика', EXTRA_PRODUCTS, None)),
    hints=['Заготовка "работает", но всегда возвращает пустой результат. Почему?', 'Проверка на пустое значение: `IS NULL`.'])

m.problem('top-expensive', 'Пять самых дорогих', 1,
    'Выведи название и цену **пяти самых дорогих товаров, которые в продаже**. Сортировка по убыванию цены, '
    'при равной цене по названию.',
    '''SELECT TOP 5 Name, Price
FROM Products
WHERE IsActive = 1
ORDER BY Price DESC, Name;''',
    '''SELECT Name, Price
FROM Products
ORDER BY Price;''',
    alt='''SELECT Name, Price
FROM Products
WHERE IsActive = 1
ORDER BY Price DESC, Name
OFFSET 0 ROWS FETCH NEXT 5 ROWS ONLY;''',
    ordered=True,
    tests=((BASE, None, None),
           ('Дорогой товар снят с продажи', '''INSERT INTO Products (Sku, Name, CategoryId, SupplierId, Price, WeightKg, IsActive, CreatedAt)
VALUES (N'TST-900', N'Генератор', 4, 5, 25000.00, 30.000, 0, '2025-06-01'),
       (N'TST-901', N'Бензопила', 4, 5, 6100.00, 5.000, 1, '2025-06-01');''', None)),
    hints=['`TOP 5` ставится сразу после `SELECT`.', 'Без `ORDER BY ... DESC` "первые пять" будут случайными.'])

m.problem('juices', 'Поиск по шаблону', 1,
    'Найди товары, в названии которых встречается слово **«сок»** в любом месте и в любом регистре '
    '(«Сок яблочный» подходит). Выведи `Sku` и `Name`, отсортируй по артикулу.',
    '''SELECT Sku, Name
FROM Products
WHERE Name LIKE N'%сок%'
ORDER BY Sku;''',
    '''SELECT Sku, Name
FROM Products
WHERE Name = N'сок'
ORDER BY Sku;''',
    alt='''SELECT Sku, Name
FROM Products
WHERE CHARINDEX(N'сок', LOWER(Name)) > 0
ORDER BY Sku;''',
    ordered=True,
    tests=((BASE, None, None), ('Слово в середине названия', EXTRA_PRODUCTS + '''
INSERT INTO Products (Sku, Name, CategoryId, SupplierId, Price, WeightKg, IsActive, CreatedAt)
VALUES (N'TST-010', N'Березовый СОК', 8, 6, 40.00, 1.000, 1, '2025-06-01');''', None)),
    hints=['`%` в шаблоне `LIKE` означает "любые символы, в том числе ни одного".',
           'Регистр в этой базе при сравнении не учитывается, `LOWER` не обязателен.',
           'Русская строка пишется с префиксом: `N\'%сок%\'`.'])

m.problem('price-with-vat', 'Цена с НДС', 1,
    'Для **молочных** товаров (`CategoryId = 5`) выведи артикул, цену и цену с НДС 20%, округленную до копеек. '
    'Назови столбцы `Sku`, `Price`, `PriceWithVat`. Сортировка по артикулу.',
    '''SELECT Sku, Price, ROUND(Price * 1.2, 2) AS PriceWithVat
FROM Products
WHERE CategoryId = 5
ORDER BY Sku;''',
    '''SELECT Sku, Price
FROM Products
WHERE CategoryId = 5
ORDER BY Sku;''',
    alt='''SELECT Sku, Price, CAST(Price * 1.2 AS DECIMAL(12,2)) AS PriceWithVat
FROM Products
WHERE CategoryId IN (5)
ORDER BY Sku;''',
    ordered=True,
    tests=((BASE, None, None), ('Цена с половиной копейки', '''INSERT INTO Products (Sku, Name, CategoryId, SupplierId, Price, WeightKg, IsActive, CreatedAt)
VALUES (N'MLK-777', N'Ряженка', 5, 1, 33.33, 0.500, 1, '2025-06-01'),
       (N'MLK-778', N'Творог', 5, 1, 41.27, 0.300, 1, '2025-06-01');''', None)),
    hints=['Вычисляемый столбец получает имя через `AS`.', '`ROUND(x, 2)` округляет до двух знаков после точки.'])

m.problem('stock-status', 'Статус остатка через CASE', 2,
    'Для центрального склада (`WarehouseId = 1`) выведи `ProductId`, `Quantity` и столбец `Status`: '
    '`нет`, если количество 0; `мало`, если меньше 20; иначе `достаточно`. Сортировка по `ProductId`.',
    '''SELECT ProductId, Quantity,
       CASE
           WHEN Quantity = 0 THEN N'нет'
           WHEN Quantity < 20 THEN N'мало'
           ELSE N'достаточно'
       END AS Status
FROM Stock
WHERE WarehouseId = 1
ORDER BY ProductId;''',
    '''SELECT ProductId, Quantity
FROM Stock
WHERE WarehouseId = 1
ORDER BY ProductId;''',
    alt='''SELECT ProductId, Quantity,
       IIF(Quantity = 0, N'нет', IIF(Quantity < 20, N'мало', N'достаточно')) AS Status
FROM Stock
WHERE WarehouseId = 1
ORDER BY ProductId;''',
    ordered=True,
    tests=((BASE, None, None), ('Границы 0, 19 и 20', '''UPDATE Stock SET Quantity = 19 WHERE WarehouseId = 1 AND ProductId = 1;
UPDATE Stock SET Quantity = 20 WHERE WarehouseId = 1 AND ProductId = 2;
UPDATE Stock SET Quantity = 0 WHERE WarehouseId = 1 AND ProductId = 3;''', None)),
    hints=['`CASE WHEN условие THEN значение ... ELSE значение END AS Имя`.',
           'Условия проверяются по порядку: сначала 0, потом "меньше 20".'])

m.problem('second-page', 'Вторая страница каталога', 2,
    'Каталог показывает товары по 10 на страницу, отсортированные по названию (при равных названиях по `Id`). '
    'Выведи `Id` и `Name` товаров **второй** страницы.',
    '''SELECT Id, Name
FROM Products
ORDER BY Name, Id
OFFSET 10 ROWS FETCH NEXT 10 ROWS ONLY;''',
    '''SELECT TOP 10 Id, Name
FROM Products
ORDER BY Name, Id;''',
    alt='''SELECT TOP 10 Id, Name
FROM Products
WHERE Id NOT IN (SELECT TOP 10 Id FROM Products ORDER BY Name, Id)
ORDER BY Name, Id;''',
    ordered=True,
    tests=((BASE, None, None), ('Одинаковые названия', '''INSERT INTO Products (Sku, Name, CategoryId, SupplierId, Price, WeightKg, IsActive, CreatedAt)
VALUES (N'TST-201', N'Гречка', 7, 3, 60.00, 1.000, 1, '2025-06-01'),
       (N'TST-202', N'Батон нарезной', 6, 2, 26.00, 0.400, 1, '2025-06-01'),
       (N'TST-203', N'Вода минеральная', 2, NULL, 17.00, 1.500, 1, '2025-06-01');''', None)),
    hints=['Пропустить 10 строк и взять 10: `OFFSET 10 ROWS FETCH NEXT 10 ROWS ONLY`.', '`OFFSET` работает только после `ORDER BY`.'])

# =====================================================================
m = SqlModule(2, 'aggregates', 'Агрегаты и GROUP BY', 'COUNT, SUM, AVG, MIN, MAX, группировка, HAVING')

m.lesson('l1', 'Агрегатные функции', r'''
Директор спрашивает не "покажи все заказы", а "сколько у нас заказов", "на какую сумму", "какой средний чек".
Ответ это **одно число по многим строкам**. Для этого есть агрегатные функции.

| Функция | Что считает |
|---|---|
| `COUNT(*)` | количество строк |
| `COUNT(столбец)` | количество строк, где столбец **не NULL** |
| `COUNT(DISTINCT столбец)` | количество разных значений |
| `SUM(x)`, `AVG(x)` | сумма, среднее |
| `MIN(x)`, `MAX(x)` | минимум, максимум (работают и для строк, и для дат) |

```sql
SELECT COUNT(*) AS Products,
       COUNT(SupplierId) AS WithSupplier,
       MIN(Price) AS MinPrice,
       MAX(Price) AS MaxPrice,
       AVG(Price) AS AvgPrice
FROM Products
WHERE IsActive = 1;
```

## NULL и агрегаты

Все агрегаты, кроме `COUNT(*)`, **пропускают NULL**. `AVG(Rating)` считает среднее только по поставщикам,
у которых рейтинг есть. Если нужно считать пустой рейтинг нулем, пиши `AVG(COALESCE(Rating, 0))`, это другой ответ.

## Целочисленное среднее

`AVG` от целого столбца возвращает **целое**: среднее от 1 и 2 будет 1, а не 1.5.

```sql
SELECT AVG(Quantity) FROM Stock;                         -- целое, дробь отброшена
SELECT AVG(CAST(Quantity AS DECIMAL(10,2))) FROM Stock;  -- правильно
SELECT AVG(Quantity * 1.0) FROM Stock;                   -- тоже работает
```

## Сумма выражения

Агрегат принимает любое выражение:

```sql
SELECT SUM(Quantity * UnitPrice) AS Revenue
FROM OrderItems;
```

> **Частая ошибка новичка.** Смешивать агрегат и обычный столбец: `SELECT Name, MAX(Price) FROM Products`
> выдаст ошибку. База не знает, какое `Name` показать рядом с одним числом. Для этого нужна группировка (следующий урок)
> или подзапрос (модуль 4).

## Проверь себя

Чем отличаются `COUNT(*)` и `COUNT(Email)` в таблице `Customers`?

<details><summary>Ответ</summary>

`COUNT(*)` считает всех клиентов, `COUNT(Email)` только тех, у кого почта указана (не `NULL`).

</details>
''', links=[('Microsoft Learn: агрегатные функции', f'{ML}/functions/aggregate-functions-transact-sql'),
            ('METANIT: агрегатные функции', f'{MT}/4.7.php')],
    starter='''SELECT COUNT(*) AS Customers,
       COUNT(Email) AS WithEmail,
       COUNT(DISTINCT City) AS Cities
FROM Customers;''')

m.lesson('l2', 'GROUP BY и HAVING', r'''
Теперь директор хочет не одно число, а таблицу: "сколько заказов в каждом статусе". Нужно разложить заказы
по стопкам (по статусу) и посчитать каждую стопку. Стопки это **группы**.

```sql
SELECT Status, COUNT(*) AS Orders
FROM Orders
GROUP BY Status;
```

Правило: в `SELECT` при группировке можно писать только **столбцы из `GROUP BY`** и **агрегаты**.

## Группировка по нескольким столбцам

```sql
SELECT WarehouseId, Status, COUNT(*) AS Orders
FROM Orders
GROUP BY WarehouseId, Status
ORDER BY WarehouseId, Status;
```

Можно группировать и по выражению, например по году и месяцу:

```sql
SELECT YEAR(OrderDate) AS Y, MONTH(OrderDate) AS M, COUNT(*) AS Orders
FROM Orders
GROUP BY YEAR(OrderDate), MONTH(OrderDate)
ORDER BY Y, M;
```

## WHERE или HAVING

* `WHERE` фильтрует **строки до** группировки;
* `HAVING` фильтрует **группы после** группировки, в нем можно использовать агрегаты.

```sql
SELECT ProductId, SUM(Quantity) AS Total
FROM Stock
WHERE WarehouseId <> 3            -- не учитываем южный склад
GROUP BY ProductId
HAVING SUM(Quantity) >= 100       -- оставляем только товары, которых много
ORDER BY Total DESC;
```

## Полный порядок выполнения

`FROM` → `WHERE` → `GROUP BY` → `HAVING` → `SELECT` → `ORDER BY`. Отсюда два правила:
агрегат нельзя писать в `WHERE`, а псевдоним из `SELECT` нельзя использовать в `HAVING` (в T-SQL), но можно в `ORDER BY`.

''' + PG + r''' В PostgreSQL можно `GROUP BY 1` (номер столбца) и иногда ссылаться на псевдоним в `GROUP BY`.
> В T-SQL так нельзя: повторяй выражение целиком.

> **Частая ошибка новичка.** Писать `WHERE COUNT(*) > 5`. Агрегаты фильтруются только в `HAVING`.

## Проверь себя

Какая часть запроса отбросит отмененные заказы до подсчета, а какая уберет статусы, где меньше 3 заказов?

<details><summary>Ответ</summary>

Отмененные отбрасывает `WHERE Status <> N'cancelled'` (до группировки), а маленькие группы убирает `HAVING COUNT(*) >= 3`.

</details>
''', links=[('Microsoft Learn: GROUP BY', f'{ML}/queries/select-group-by-transact-sql'),
            ('Microsoft Learn: HAVING', f'{ML}/queries/select-having-transact-sql'),
            ('METANIT: GROUP BY и HAVING', f'{MT}/4.8.php')],
    starter='''SELECT Status, COUNT(*) AS Orders
FROM Orders
GROUP BY Status
ORDER BY Orders DESC;''')

# ---------------------------------------------------------------- задачи s02
EXTRA_ORDERS = '''INSERT INTO Customers (Name, Email, City, RegisteredAt) VALUES (N'Тест Клиент', NULL, NULL, '2025-01-01');
DECLARE @c INT = SCOPE_IDENTITY();
INSERT INTO Orders (CustomerId, WarehouseId, OrderDate, Status) VALUES (@c, 2, '2025-12-31', N'paid');
DECLARE @o INT = SCOPE_IDENTITY();
INSERT INTO OrderItems (OrderId, ProductId, Quantity, UnitPrice) VALUES (@o, 29, 2, 1890.00), (@o, 1, 3, 42.50);'''

m.problem('orders-by-status', 'Заказы по статусам', 1,
    'Посчитай, сколько заказов в каждом статусе. Столбцы: `Status` и `Orders`.',
    '''SELECT Status, COUNT(*) AS Orders
FROM Orders
GROUP BY Status;''',
    '''SELECT Status
FROM Orders;''',
    alt='''SELECT DISTINCT o.Status, (SELECT COUNT(*) FROM Orders x WHERE x.Status = o.Status) AS Orders
FROM Orders o;''',
    tests=((BASE, None, None), ('Новый оплаченный заказ', EXTRA_ORDERS, None)),
    hints=['Группировка по статусу: `GROUP BY Status`, а в `SELECT` статус и `COUNT(*)`.'])

m.problem('category-prices', 'Цены по категориям', 2,
    'Для каждой категории (по `CategoryId`) среди товаров **в продаже** выведи количество товаров и среднюю цену, '
    'округленную до двух знаков. Столбцы: `CategoryId`, `Products`, `AvgPrice`.',
    '''SELECT CategoryId, COUNT(*) AS Products, ROUND(AVG(Price), 2) AS AvgPrice
FROM Products
WHERE IsActive = 1
GROUP BY CategoryId;''',
    '''SELECT CategoryId, COUNT(*) AS Products
FROM Products
GROUP BY CategoryId;''',
    alt='''SELECT CategoryId, COUNT(Id) AS Products, CAST(ROUND(SUM(Price) / COUNT(*), 2) AS DECIMAL(12,2)) AS AvgPrice
FROM Products
WHERE IsActive <> 0
GROUP BY CategoryId;''',
    tests=((BASE, None, None), ('Дорогой неактивный товар', '''INSERT INTO Products (Sku, Name, CategoryId, SupplierId, Price, WeightKg, IsActive, CreatedAt)
VALUES (N'TST-500', N'Сыр выдержанный', 5, 1, 999.00, 0.300, 0, '2025-06-01'),
       (N'TST-501', N'Сыр молодой', 5, 1, 99.99, 0.300, 1, '2025-06-01');''', None)),
    hints=['Неактивные товары отбрасываются в `WHERE` до группировки.', '`ROUND(AVG(Price), 2)`.'])

m.problem('big-stock', 'Много товара на складах', 2,
    'Для каждого товара посчитай общий остаток на всех складах и выведи только те товары, у которых он **не меньше 200**. '
    'Столбцы `ProductId` и `Total`, сортировка по убыванию `Total`, при равенстве по `ProductId`.',
    '''SELECT ProductId, SUM(Quantity) AS Total
FROM Stock
GROUP BY ProductId
HAVING SUM(Quantity) >= 200
ORDER BY Total DESC, ProductId;''',
    '''SELECT ProductId, SUM(Quantity) AS Total
FROM Stock
GROUP BY ProductId
ORDER BY Total DESC, ProductId;''',
    alt='''SELECT ProductId, Total
FROM (SELECT ProductId, SUM(Quantity) AS Total FROM Stock GROUP BY ProductId) AS t
WHERE Total >= 200
ORDER BY Total DESC, ProductId;''',
    ordered=True,
    tests=((BASE, None, None), ('Ровно 200', '''DELETE FROM Stock WHERE ProductId = 5;
INSERT INTO Stock (WarehouseId, ProductId, Quantity) VALUES (1, 5, 120), (2, 5, 80);''', None)),
    hints=['Фильтр по сумме это `HAVING SUM(Quantity) >= 200`, не `WHERE`.'])

m.problem('emails', 'Клиенты с почтой и без', 1,
    'Одной строкой выведи общее число клиентов, число клиентов с указанной почтой и без нее. '
    'Столбцы: `Total`, `WithEmail`, `WithoutEmail`.',
    '''SELECT COUNT(*) AS Total,
       COUNT(Email) AS WithEmail,
       COUNT(*) - COUNT(Email) AS WithoutEmail
FROM Customers;''',
    '''SELECT COUNT(*) AS Total
FROM Customers;''',
    alt='''SELECT COUNT(*) AS Total,
       SUM(CASE WHEN Email IS NOT NULL THEN 1 ELSE 0 END) AS WithEmail,
       SUM(CASE WHEN Email IS NULL THEN 1 ELSE 0 END) AS WithoutEmail
FROM Customers;''',
    tests=((BASE, None, None), ('Еще клиенты', '''INSERT INTO Customers (Name, Email, City, RegisteredAt) VALUES
(N'Без почты', NULL, N'Киев', '2025-01-01'), (N'С почтой', N'x@y.ua', NULL, '2025-01-01');''', None)),
    hints=['`COUNT(столбец)` не считает строки, где в столбце `NULL`.'])

m.problem('big-orders', 'Крупные заказы', 2,
    'Посчитай сумму каждого заказа по его строкам (количество × цена) и выведи заказы на сумму **больше 1000**. '
    'Столбцы `OrderId` и `Total`, сортировка по убыванию суммы, при равенстве по `OrderId`.',
    '''SELECT OrderId, SUM(Quantity * UnitPrice) AS Total
FROM OrderItems
GROUP BY OrderId
HAVING SUM(Quantity * UnitPrice) > 1000
ORDER BY Total DESC, OrderId;''',
    '''SELECT OrderId, Quantity * UnitPrice AS Total
FROM OrderItems
WHERE Quantity * UnitPrice > 1000;''',
    alt='''WITH t AS (SELECT OrderId, SUM(Quantity * UnitPrice) AS Total FROM OrderItems GROUP BY OrderId)
SELECT OrderId, Total FROM t WHERE Total > 1000 ORDER BY 2 DESC, 1;''',
    ordered=True,
    tests=((BASE, None, None), ('Заказ из нескольких строк', EXTRA_ORDERS, None)),
    hints=['Сумма строки это `Quantity * UnitPrice`, сумма заказа это `SUM(...)` по группе `OrderId`.'])

m.problem('orders-by-month', 'Заказы по месяцам', 2,
    'Посчитай **не отмененные** заказы по месяцам. Столбцы: `Y` (год), `M` (номер месяца), `Orders`. '
    'Сортировка по году и месяцу.',
    '''SELECT YEAR(OrderDate) AS Y, MONTH(OrderDate) AS M, COUNT(*) AS Orders
FROM Orders
WHERE Status <> N'cancelled'
GROUP BY YEAR(OrderDate), MONTH(OrderDate)
ORDER BY Y, M;''',
    '''SELECT YEAR(OrderDate) AS Y, MONTH(OrderDate) AS M, COUNT(*) AS Orders
FROM Orders
GROUP BY YEAR(OrderDate), MONTH(OrderDate);''',
    alt='''SELECT DATEPART(YEAR, OrderDate) AS Y, DATEPART(MONTH, OrderDate) AS M, COUNT(Id) AS Orders
FROM Orders
WHERE Status IN (N'new', N'paid', N'shipped')
GROUP BY DATEPART(YEAR, OrderDate), DATEPART(MONTH, OrderDate)
ORDER BY 1, 2;''',
    ordered=True,
    tests=((BASE, None, None), ('Заказ в новом году', EXTRA_ORDERS + '''
INSERT INTO Orders (CustomerId, WarehouseId, OrderDate, Status) VALUES (1, 1, '2026-01-02', N'new'), (2, 1, '2026-01-05', N'cancelled');''', None)),
    hints=['Группируй по двум выражениям: `YEAR(OrderDate), MONTH(OrderDate)`.', 'Отмененные убираются в `WHERE`.'])

# =====================================================================
m = SqlModule(3, 'joins', 'JOIN: соединение таблиц', 'INNER JOIN, LEFT JOIN, соединение с собой, несколько таблиц')

m.lesson('l1', 'INNER JOIN', r'''
В таблице `Products` у товара хранится не название категории, а только ее номер `CategoryId`. Это как в накладной,
где вместо адреса поставщика написан его код, а адреса лежат в отдельном справочнике. Чтобы увидеть товар
вместе с названием категории, нужно **соединить** две таблицы по совпадающему номеру.

```sql
SELECT p.Sku, p.Name, c.Name AS Category
FROM Products AS p
JOIN Categories AS c ON c.Id = p.CategoryId;
```

* `JOIN` (полностью `INNER JOIN`) берет пары строк, для которых условие `ON` истинно;
* псевдонимы таблиц `p` и `c` сокращают запрос и нужны, когда в двух таблицах есть столбцы с одинаковым именем (`Name`, `Id`);
* строки, для которых пары не нашлось, в результат **не попадают**.

## Почему данные разнесены по таблицам

Если хранить название категории прямо в каждом товаре, то при переименовании категории придется менять тысячи
строк, и где-нибудь останется старое название. Хранение каждого факта в одном месте называется **нормализацией**,
а связь через номер называется **внешним ключом** (`FOREIGN KEY`): `Products.CategoryId` ссылается на `Categories.Id`.

## Несколько таблиц

Соединения можно выстраивать цепочкой:

```sql
SELECT o.Id, c.Name AS Customer, p.Name AS Product, i.Quantity
FROM Orders AS o
JOIN Customers AS c ON c.Id = o.CustomerId
JOIN OrderItems AS i ON i.OrderId = o.Id
JOIN Products AS p ON p.Id = i.ProductId
WHERE o.Status = N'shipped';
```

## Соединение и группировка

После соединения можно группировать, как обычную таблицу:

```sql
SELECT w.Name, SUM(s.Quantity * p.Price) AS StockValue
FROM Stock AS s
JOIN Warehouses AS w ON w.Id = s.WarehouseId
JOIN Products AS p ON p.Id = s.ProductId
GROUP BY w.Name;
```

> **Частая ошибка новичка.** Забыть условие `ON` или указать не те столбцы (`ON c.Id = p.Id`). Запрос выполнится,
> но результат будет бессмысленным. Связывай **внешний ключ** с **первичным ключом**: `p.CategoryId = c.Id`.

## Проверь себя

Товар с `CategoryId = 99`, которой нет в `Categories`, попадет в результат `INNER JOIN`?

<details><summary>Ответ</summary>

Нет: для него нет пары. (На самом деле такой товар нельзя даже добавить: внешний ключ не даст.)

</details>
''', links=[('Microsoft Learn: соединения', 'https://learn.microsoft.com/ru-ru/sql/relational-databases/performance/joins'),
            ('METANIT: INNER JOIN', f'{MT}/4.12.php')],
    starter='''SELECT p.Sku, p.Name, c.Name AS Category
FROM Products AS p
JOIN Categories AS c ON c.Id = p.CategoryId
ORDER BY c.Name, p.Name;''')

m.lesson('l2', 'LEFT JOIN, соединение с собой и другие', r'''
`INNER JOIN` выбрасывает строки без пары. Но часто нужны **все** записи слева, даже если справа ничего нет:
все клиенты, в том числе те, у кого еще нет заказов.

## LEFT JOIN

```sql
SELECT c.Name, o.Id AS OrderId
FROM Customers AS c
LEFT JOIN Orders AS o ON o.CustomerId = c.Id;
```

Клиент без заказов появится один раз, а в столбцах из `Orders` у него будет `NULL`. Отсюда классический прием
"найти тех, у кого нет пары":

```sql
SELECT c.Name
FROM Customers AS c
LEFT JOIN Orders AS o ON o.CustomerId = c.Id
WHERE o.Id IS NULL;           -- пары не нашлось
```

## Где писать условие: ON или WHERE

Для `LEFT JOIN` это важно:

```sql
-- все клиенты, а рядом только их оплаченные заказы (у остальных NULL)
SELECT c.Name, o.Id FROM Customers c LEFT JOIN Orders o ON o.CustomerId = c.Id AND o.Status = N'paid';

-- только клиенты с оплаченными заказами: WHERE выбросил строки с NULL, LEFT превратился в INNER
SELECT c.Name, o.Id FROM Customers c LEFT JOIN Orders o ON o.CustomerId = c.Id WHERE o.Status = N'paid';
```

## Другие виды

| Вид | Что вернет |
|---|---|
| `RIGHT JOIN` | все строки справа (то же, что LEFT, если поменять таблицы местами; используют редко) |
| `FULL JOIN` | все строки с обеих сторон, без пары с `NULL` |
| `CROSS JOIN` | все комбинации (каждый склад с каждым товаром) |

## Соединение таблицы с самой собой

У категории есть родитель из той же таблицы (`ParentId`). Чтобы показать категорию рядом с родителем, таблицу
подключают дважды под разными псевдонимами:

```sql
SELECT c.Name AS Category, parent.Name AS Parent
FROM Categories AS c
LEFT JOIN Categories AS parent ON parent.Id = c.ParentId;
```

Тут нужен `LEFT`: у корневых категорий родителя нет.

## COUNT после LEFT JOIN

```sql
SELECT c.Name, COUNT(o.Id) AS Orders     -- COUNT(o.Id), а не COUNT(*)!
FROM Customers c LEFT JOIN Orders o ON o.CustomerId = c.Id
GROUP BY c.Id, c.Name;
```

`COUNT(*)` посчитал бы строку клиента без заказов как 1, а `COUNT(o.Id)` правильно даст 0.

> **Частая ошибка новичка.** Группировать только по `c.Name`: у двух разных клиентов может быть одинаковое имя,
> и они слипнутся в одну группу. Группируй по ключу (`c.Id`) и добавляй имя для показа.

## Проверь себя

Сколько строк вернет `CROSS JOIN` трех складов и тридцати товаров?

<details><summary>Ответ</summary>

90: каждая строка слева с каждой строкой справа.

</details>
''', links=[('Microsoft Learn: FROM и JOIN', f'{ML}/queries/from-transact-sql'),
            ('METANIT: OUTER JOIN', f'{MT}/4.13.php')],
    starter='''SELECT c.Name, COUNT(o.Id) AS Orders
FROM Customers AS c
LEFT JOIN Orders AS o ON o.CustomerId = c.Id
GROUP BY c.Id, c.Name
ORDER BY Orders DESC, c.Name;''')

# ---------------------------------------------------------------- задачи s03
m.problem('product-category', 'Товар и категория', 1,
    'Выведи артикул товара, его название и название категории. Столбцы: `Sku`, `Product`, `Category`. Сортировка по артикулу.',
    '''SELECT p.Sku, p.Name AS Product, c.Name AS Category
FROM Products AS p
JOIN Categories AS c ON c.Id = p.CategoryId
ORDER BY p.Sku;''',
    '''SELECT Sku, Name AS Product, CategoryId AS Category
FROM Products
ORDER BY Sku;''',
    alt='''SELECT p.Sku, p.Name AS Product, (SELECT c.Name FROM Categories c WHERE c.Id = p.CategoryId) AS Category
FROM Products p
ORDER BY 1;''',
    ordered=True,
    tests=((BASE, None, None), ('Новая категория', '''INSERT INTO Categories (Name, ParentId) VALUES (N'Сладости', 1);
INSERT INTO Products (Sku, Name, CategoryId, SupplierId, Price, WeightKg, IsActive, CreatedAt)
VALUES (N'SWT-001', N'Шоколад', SCOPE_IDENTITY(), NULL, 55.00, 0.100, 1, '2025-06-01');''', None)),
    hints=['`JOIN Categories AS c ON c.Id = p.CategoryId`.', 'У обеих таблиц есть столбец `Name`: укажи, из какой брать, и дай псевдоним.'])

m.problem('no-orders', 'Клиенты без заказов', 1,
    'Найди клиентов, у которых нет ни одного заказа. Выведи их `Id` и `Name`.',
    '''SELECT c.Id, c.Name
FROM Customers AS c
LEFT JOIN Orders AS o ON o.CustomerId = c.Id
WHERE o.Id IS NULL;''',
    '''SELECT c.Id, c.Name
FROM Customers AS c
JOIN Orders AS o ON o.CustomerId = c.Id;''',
    alt='''SELECT Id, Name
FROM Customers c
WHERE NOT EXISTS (SELECT 1 FROM Orders o WHERE o.CustomerId = c.Id);''',
    tests=((BASE, None, None), ('Новый клиент и новый заказ', EXTRA_ORDERS + '''
INSERT INTO Customers (Name, Email, City, RegisteredAt) VALUES (N'Еще без заказов', NULL, N'Львов', '2025-11-11');''', None)),
    hints=['`LEFT JOIN` оставит всех клиентов, а у клиентов без заказов столбцы `Orders` будут `NULL`.'])

m.problem('stock-value', 'Стоимость товара на складах', 2,
    'Для каждого склада посчитай стоимость лежащего на нем товара: сумма количества × цена товара. '
    'Столбцы `Warehouse` (название склада) и `Value`. Сортировка по убыванию стоимости.',
    '''SELECT w.Name AS Warehouse, SUM(s.Quantity * p.Price) AS Value
FROM Stock AS s
JOIN Warehouses AS w ON w.Id = s.WarehouseId
JOIN Products AS p ON p.Id = s.ProductId
GROUP BY w.Id, w.Name
ORDER BY Value DESC;''',
    '''SELECT WarehouseId AS Warehouse, SUM(Quantity) AS Value
FROM Stock
GROUP BY WarehouseId;''',
    alt='''SELECT w.Name AS Warehouse,
       (SELECT SUM(s.Quantity * p.Price) FROM Stock s JOIN Products p ON p.Id = s.ProductId WHERE s.WarehouseId = w.Id) AS Value
FROM Warehouses w
ORDER BY 2 DESC;''',
    ordered=True,
    tests=((BASE, None, None), ('Дрели на западный склад', '''UPDATE Stock SET Quantity = Quantity + 100 WHERE WarehouseId = 2 AND ProductId = 1;
INSERT INTO Stock (WarehouseId, ProductId, Quantity)
SELECT 2, 29, 50 WHERE NOT EXISTS (SELECT 1 FROM Stock WHERE WarehouseId = 2 AND ProductId = 29);''', None)),
    hints=['Нужны три таблицы: остатки, склады (название) и товары (цена).', 'Группируй по складу.'])

m.problem('category-parent', 'Категория и родитель', 2,
    'Выведи каждую категорию и название ее родительской категории (для корневых `NULL`). '
    'Столбцы `Category` и `Parent`, сортировка по `Id` категории.',
    '''SELECT c.Name AS Category, parent.Name AS Parent
FROM Categories AS c
LEFT JOIN Categories AS parent ON parent.Id = c.ParentId
ORDER BY c.Id;''',
    '''SELECT c.Name AS Category, parent.Name AS Parent
FROM Categories AS c
JOIN Categories AS parent ON parent.Id = c.ParentId
ORDER BY c.Id;''',
    alt='''SELECT Name AS Category, (SELECT p.Name FROM Categories p WHERE p.Id = c.ParentId) AS Parent
FROM Categories c
ORDER BY Id;''',
    ordered=True,
    tests=((BASE, None, None), ('Третий уровень вложенности', '''INSERT INTO Categories (Name, ParentId) VALUES (N'Сыры', 5), (N'Электроинструмент', 4);''', None)),
    hints=['Подключи `Categories` второй раз под другим псевдонимом.', 'Корневые категории пропадут при обычном `JOIN`: нужен `LEFT JOIN`.'])

m.problem('customer-spend', 'Сколько потратил каждый клиент', 2,
    'Для каждого клиента, у которого есть **не отмененные** заказы, посчитай общую сумму этих заказов '
    '(количество × цена по строкам). Столбцы `Customer` (имя) и `Spent`. '
    'Сортировка по убыванию суммы, при равенстве по имени.',
    '''SELECT c.Name AS Customer, SUM(i.Quantity * i.UnitPrice) AS Spent
FROM Customers AS c
JOIN Orders AS o ON o.CustomerId = c.Id
JOIN OrderItems AS i ON i.OrderId = o.Id
WHERE o.Status <> N'cancelled'
GROUP BY c.Id, c.Name
ORDER BY Spent DESC, Customer;''',
    '''SELECT c.Name AS Customer, SUM(i.Quantity * i.UnitPrice) AS Spent
FROM Customers AS c
JOIN Orders AS o ON o.CustomerId = c.Id
JOIN OrderItems AS i ON i.OrderId = o.Id
GROUP BY c.Id, c.Name
ORDER BY Spent DESC, Customer;''',
    alt='''WITH spent AS (
    SELECT o.CustomerId, SUM(i.Quantity * i.UnitPrice) AS Spent
    FROM Orders o JOIN OrderItems i ON i.OrderId = o.Id
    WHERE o.Status IN (N'new', N'paid', N'shipped')
    GROUP BY o.CustomerId)
SELECT c.Name AS Customer, s.Spent
FROM spent s JOIN Customers c ON c.Id = s.CustomerId
ORDER BY 2 DESC, 1;''',
    ordered=True,
    tests=((BASE, None, None), ('Тезки и новый заказ', EXTRA_ORDERS + '''
INSERT INTO Customers (Name, Email, City, RegisteredAt) VALUES (N'Иван Петренко', NULL, N'Днепр', '2025-02-02');
DECLARE @c2 INT = SCOPE_IDENTITY();
INSERT INTO Orders (CustomerId, WarehouseId, OrderDate, Status) VALUES (@c2, 1, '2025-12-01', N'shipped');
INSERT INTO OrderItems (OrderId, ProductId, Quantity, UnitPrice) VALUES (SCOPE_IDENTITY(), 3, 1, 310.00);''', None)),
    hints=['Цепочка: клиенты → заказы → строки заказов.', 'Отмененные заказы убери в `WHERE`.',
           'Группируй по `c.Id, c.Name`: в базе могут быть тезки.'])

m.problem('never-sold', 'Товары, которые ни разу не заказывали', 2,
    'Найди товары, которых нет ни в одной строке заказа. Выведи `Sku` и `Name`, сортировка по артикулу.',
    '''SELECT p.Sku, p.Name
FROM Products AS p
LEFT JOIN OrderItems AS i ON i.ProductId = p.Id
WHERE i.OrderId IS NULL
ORDER BY p.Sku;''',
    '''SELECT p.Sku, p.Name
FROM Products AS p
ORDER BY p.Sku;''',
    alt='''SELECT Sku, Name
FROM Products
WHERE Id NOT IN (SELECT ProductId FROM OrderItems)
ORDER BY Sku;''',
    ordered=True,
    tests=((BASE, None, None), ('Новый товар', EXTRA_PRODUCTS, None)),
    hints=['Тот же прием, что с клиентами без заказов: `LEFT JOIN` и проверка на `NULL`.'])
