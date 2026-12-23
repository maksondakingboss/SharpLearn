from sqlfw import *
from s01_03 import PG, EXTRA_ORDERS, EXTRA_PRODUCTS

# =====================================================================
m = SqlModule(4, 'subqueries', 'Подзапросы и CTE', 'Подзапросы в WHERE и FROM, EXISTS, WITH и рекурсивные CTE')

m.lesson('l1', 'Подзапросы', r'''
Вопрос "какие товары дороже среднего?" состоит из двух вопросов: сначала "какая средняя цена?", потом "какие товары
дороже этого числа?". В SQL так и пишут: запрос внутри запроса, **подзапрос**.

## Скалярный подзапрос

Возвращает одно значение и может стоять там, где стоит число:

```sql
SELECT Sku, Name, Price
FROM Products
WHERE Price > (SELECT AVG(Price) FROM Products);
```

## Подзапрос со списком: IN

```sql
-- клиенты, у которых есть хоть один отмененный заказ
SELECT Name FROM Customers
WHERE Id IN (SELECT CustomerId FROM Orders WHERE Status = N'cancelled');
```

## EXISTS: есть ли хоть одна строка

```sql
SELECT Name FROM Customers AS c
WHERE EXISTS (SELECT 1 FROM Orders AS o WHERE o.CustomerId = c.Id AND o.Status = N'cancelled');
```

Внутренний запрос ссылается на `c.Id` из внешнего. Такой подзапрос называется **коррелированным**: он как бы
выполняется для каждой строки внешнего запроса (на деле оптимизатор часто превращает его в соединение).

## Подзапрос в FROM

Результат подзапроса можно использовать как таблицу, у него обязательно должен быть псевдоним:

```sql
SELECT t.CustomerId, t.Orders
FROM (SELECT CustomerId, COUNT(*) AS Orders FROM Orders GROUP BY CustomerId) AS t
WHERE t.Orders >= 3;
```

## Ловушка NOT IN и NULL

```sql
SELECT Name FROM Products WHERE SupplierId NOT IN (SELECT Id FROM Suppliers WHERE City = N'Одесса');
```

Если в списке подзапроса окажется хоть один `NULL`, `NOT IN` вернет **пустой результат**: сравнение с `NULL`
неизвестно. `NOT EXISTS` такой проблемы не имеет, поэтому для "нет пары" его используют чаще.

> **Частая ошибка новичка.** Скалярный подзапрос, который вернул несколько строк: `WHERE Price = (SELECT Price FROM ...)`
> упадет с ошибкой "Subquery returned more than 1 value". Используй `IN` или агрегат.

## Проверь себя

Чем `WHERE Id IN (SELECT ...)` отличается от `WHERE EXISTS (SELECT ...)` по смыслу?

<details><summary>Ответ</summary>

По результату часто ничем: оба оставляют строки, для которых нашлась пара. `IN` сравнивает значение со списком,
`EXISTS` проверяет, что подзапрос вернул хоть одну строку. Разница проявляется с `NOT` и `NULL`: `NOT EXISTS` надежнее.

</details>
''', links=[('Microsoft Learn: вложенные запросы', 'https://learn.microsoft.com/ru-ru/sql/relational-databases/performance/subqueries'),
            ('METANIT: подзапросы', f'{MT}/4.14.php')],
    starter='''SELECT Sku, Name, Price
FROM Products
WHERE Price > (SELECT AVG(Price) FROM Products)
ORDER BY Price DESC;''')

m.lesson('l2', 'CTE и рекурсивные запросы', r'''
Сложный запрос с подзапросами внутри подзапросов читать тяжело. **CTE** (common table expression, обобщенное
табличное выражение) позволяет дать промежуточному результату имя и написать запрос по шагам, сверху вниз.

```sql
WITH revenue AS (
    SELECT o.CustomerId, SUM(i.Quantity * i.UnitPrice) AS Spent
    FROM Orders o JOIN OrderItems i ON i.OrderId = o.Id
    WHERE o.Status <> N'cancelled'
    GROUP BY o.CustomerId
)
SELECT c.Name, r.Spent
FROM revenue r
JOIN Customers c ON c.Id = r.CustomerId
WHERE r.Spent > (SELECT AVG(Spent) FROM revenue)     -- CTE можно использовать несколько раз
ORDER BY r.Spent DESC;
```

Несколько CTE пишутся через запятую: `WITH a AS (...), b AS (... FROM a ...) SELECT ...`. CTE живет только
в пределах одного запроса.

## Рекурсивный CTE: обход дерева

Категории вложены друг в друга. Чтобы найти все подкатегории "Продуктов" на любой глубине, нужен запрос, который
ссылается сам на себя:

```sql
WITH tree AS (
    SELECT Id, Name, 0 AS Level            -- 1) начальная строка (якорь)
    FROM Categories WHERE Id = 1
    UNION ALL
    SELECT c.Id, c.Name, t.Level + 1       -- 2) дети уже найденных строк
    FROM Categories c
    JOIN tree t ON c.ParentId = t.Id
)
SELECT Name, Level FROM tree ORDER BY Level, Name;
```

База выполняет якорь, потом повторяет вторую часть для новых строк, пока они появляются. Так же обходят
оргструктуру (сотрудник и руководитель), маршруты и комментарии с ответами.

## Деление множеств: "во всех"

"Товары, которые есть на **всех** складах" решаются подсчетом: у товара столько складов с остатком, сколько складов всего.

```sql
SELECT ProductId
FROM Stock
WHERE Quantity > 0
GROUP BY ProductId
HAVING COUNT(DISTINCT WarehouseId) = (SELECT COUNT(*) FROM Warehouses);
```

''' + PG + r''' В PostgreSQL пишут `WITH RECURSIVE`, в T-SQL слово `RECURSIVE` не нужно (и не допускается).
> Перед `WITH` в T-SQL должна стоять точка с запятой, если это не первая команда в пакете: поэтому иногда пишут `;WITH`.

> **Частая ошибка новичка.** Рекурсия без условия остановки. Если в данных цикл (категория сама себе родитель), запрос
> упадет после 100 повторов. Это ограничение можно изменить через `OPTION (MAXRECURSION n)`.

## Проверь себя

Сколько раз выполнится якорная часть рекурсивного CTE?

<details><summary>Ответ</summary>

Один раз. Повторяется только рекурсивная часть, пока она находит новые строки.

</details>
''', links=[('Microsoft Learn: WITH (CTE)', f'{ML}/queries/with-common-table-expression-transact-sql'),
            ('METANIT: CTE', f'{MT}/4.17.php')],
    starter='''WITH tree AS (
    SELECT Id, Name, 0 AS Level FROM Categories WHERE ParentId IS NULL
    UNION ALL
    SELECT c.Id, c.Name, t.Level + 1 FROM Categories c JOIN tree t ON c.ParentId = t.Id
)
SELECT REPLICATE(N'    ', Level) + Name AS Tree, Level
FROM tree
ORDER BY Level, Name;''')

# ---------------------------------------------------------------- задачи s04
m.problem('above-average', 'Дороже среднего', 1,
    'Выведи товары **в продаже**, цена которых выше средней цены товаров **в продаже**. Столбцы `Sku`, `Name`, `Price`. '
    'Сортировка по убыванию цены, при равенстве по артикулу.',
    '''SELECT Sku, Name, Price
FROM Products
WHERE IsActive = 1
  AND Price > (SELECT AVG(Price) FROM Products WHERE IsActive = 1)
ORDER BY Price DESC, Sku;''',
    '''SELECT Sku, Name, Price
FROM Products
WHERE Price > 100
ORDER BY Price DESC, Sku;''',
    alt='''WITH a AS (SELECT AVG(Price) AS AvgPrice FROM Products WHERE IsActive = 1)
SELECT p.Sku, p.Name, p.Price
FROM Products p CROSS JOIN a
WHERE p.IsActive = 1 AND p.Price > a.AvgPrice
ORDER BY p.Price DESC, p.Sku;''',
    ordered=True,
    tests=((BASE, None, None), ('Очень дорогой неактивный товар', '''INSERT INTO Products (Sku, Name, CategoryId, SupplierId, Price, WeightKg, IsActive, CreatedAt)
VALUES (N'TST-990', N'Станок', 4, 5, 90000.00, 200.000, 0, '2025-06-01');''', None)),
    hints=['Среднее считается подзапросом: `(SELECT AVG(Price) FROM Products WHERE IsActive = 1)`.',
           'Условие "в продаже" нужно и во внешнем запросе, и в подзапросе.'])

m.problem('tools-buyers', 'Кто покупал инструменты', 2,
    'Найди клиентов, которые хоть раз заказывали товары поставщика **«МастерТул»** (учитывай любые статусы заказов). '
    'Выведи `Id` и `Name` клиента без повторов.',
    '''SELECT c.Id, c.Name
FROM Customers AS c
WHERE EXISTS (
    SELECT 1
    FROM Orders o
    JOIN OrderItems i ON i.OrderId = o.Id
    JOIN Products p ON p.Id = i.ProductId
    JOIN Suppliers s ON s.Id = p.SupplierId
    WHERE o.CustomerId = c.Id AND s.Name = N'МастерТул');''',
    '''SELECT c.Id, c.Name
FROM Customers AS c
JOIN Orders o ON o.CustomerId = c.Id
JOIN OrderItems i ON i.OrderId = o.Id
JOIN Products p ON p.Id = i.ProductId
WHERE p.SupplierId = 5;''',
    alt='''SELECT DISTINCT c.Id, c.Name
FROM Customers c
JOIN Orders o ON o.CustomerId = c.Id
JOIN OrderItems i ON i.OrderId = o.Id
WHERE i.ProductId IN (SELECT p.Id FROM Products p JOIN Suppliers s ON s.Id = p.SupplierId WHERE s.Name = N'МастерТул');''',
    tests=((BASE, None, None), ('Два инструмента в одном заказе', EXTRA_ORDERS + '''
INSERT INTO OrderItems (OrderId, ProductId, Quantity, UnitPrice) VALUES (@o, 25, 1, 245.00);''', None)),
    hints=['Если соединять все таблицы напрямую, клиент повторится столько раз, сколько у него таких строк. Нужен `DISTINCT` или `EXISTS`.',
           'Поставщика ищи по имени через таблицу `Suppliers`, а не по номеру.'])

m.problem('last-order', 'Последний заказ каждого клиента', 2,
    'Для каждого клиента с заказами выведи его **последний** заказ: `CustomerId`, `OrderId`, `OrderDate`. '
    'Последний значит с самой поздней датой, а если таких несколько, с большим `Id`.',
    '''SELECT o.CustomerId, o.Id AS OrderId, o.OrderDate
FROM Orders AS o
WHERE o.Id = (
    SELECT TOP 1 x.Id
    FROM Orders x
    WHERE x.CustomerId = o.CustomerId
    ORDER BY x.OrderDate DESC, x.Id DESC);''',
    '''SELECT CustomerId, MAX(Id) AS OrderId, MAX(OrderDate) AS OrderDate
FROM Orders
GROUP BY CustomerId;''',
    alt='''WITH r AS (
    SELECT CustomerId, Id, OrderDate, ROW_NUMBER() OVER (PARTITION BY CustomerId ORDER BY OrderDate DESC, Id DESC) AS rn
    FROM Orders)
SELECT CustomerId, Id AS OrderId, OrderDate FROM r WHERE rn = 1;''',
    tests=((BASE, None, None), ('Два заказа в один день и старый заказ с большим Id', '''INSERT INTO Orders (CustomerId, WarehouseId, OrderDate, Status) VALUES
(1, 1, '2026-02-01', N'new'), (1, 2, '2026-02-01', N'paid'), (2, 1, '2020-01-01', N'shipped');''', None)),
    hints=['`MAX(Id)` и `MAX(OrderDate)` по отдельности могут взять значения из разных заказов.',
           'Коррелированный подзапрос: для каждой строки найди `TOP 1 Id` заказов этого же клиента с нужной сортировкой.'])

m.problem('category-tree', 'Все подкатегории', 2,
    'Выведи категорию **«Продукты»** и все ее подкатегории на любой глубине с уровнем вложенности '
    '(у самих «Продуктов» уровень 0). Столбцы `Name` и `Level`, сортировка по уровню, потом по названию.',
    '''WITH tree AS (
    SELECT Id, Name, 0 AS Level FROM Categories WHERE Name = N'Продукты'
    UNION ALL
    SELECT c.Id, c.Name, t.Level + 1
    FROM Categories c
    JOIN tree t ON c.ParentId = t.Id
)
SELECT Name, Level
FROM tree
ORDER BY Level, Name;''',
    '''SELECT Name, 0 AS Level
FROM Categories
WHERE Name = N'Продукты' OR ParentId = 1
ORDER BY Level, Name;''',
    alt='''WITH tree (Id, Name, Level) AS (
    SELECT c.Id, c.Name, 0 FROM Categories c WHERE c.ParentId IS NULL AND c.Name = N'Продукты'
    UNION ALL
    SELECT c.Id, c.Name, tree.Level + 1 FROM tree JOIN Categories c ON c.ParentId = tree.Id
)
SELECT Name, Level FROM tree ORDER BY 2, 1;''',
    ordered=True,
    tests=((BASE, None, None), ('Глубокое дерево', '''INSERT INTO Categories (Name, ParentId) VALUES (N'Сыры', 5);
INSERT INTO Categories (Name, ParentId) VALUES (N'Твердые сыры', SCOPE_IDENTITY());
INSERT INTO Categories (Name, ParentId) VALUES (N'Пармезан', SCOPE_IDENTITY());''', None)),
    hints=['Нужен рекурсивный CTE: якорь это сами «Продукты», рекурсивная часть добавляет детей найденных категорий.',
           'Уровень ребенка на 1 больше уровня родителя: `t.Level + 1`.'])

m.problem('category-share', 'Доля категорий в выручке', 3,
    'Посчитай выручку по **корневым** категориям (выручка товара относится к корню его категории) по не отмененным заказам '
    'и долю каждой в общей выручке в процентах, округленную до двух знаков. '
    'Столбцы `Category`, `Revenue`, `SharePct`. Сортировка по убыванию выручки. Категории без продаж не выводи.',
    '''WITH roots AS (
    SELECT Id, Id AS RootId FROM Categories WHERE ParentId IS NULL
    UNION ALL
    SELECT c.Id, r.RootId FROM Categories c JOIN roots r ON c.ParentId = r.Id
), revenue AS (
    SELECT r.RootId, SUM(i.Quantity * i.UnitPrice) AS Revenue
    FROM OrderItems i
    JOIN Orders o ON o.Id = i.OrderId
    JOIN Products p ON p.Id = i.ProductId
    JOIN roots r ON r.Id = p.CategoryId
    WHERE o.Status <> N'cancelled'
    GROUP BY r.RootId
)
SELECT c.Name AS Category, v.Revenue,
       ROUND(v.Revenue * 100.0 / (SELECT SUM(Revenue) FROM revenue), 2) AS SharePct
FROM revenue v
JOIN Categories c ON c.Id = v.RootId
ORDER BY v.Revenue DESC;''',
    '''SELECT c.Name AS Category, SUM(i.Quantity * i.UnitPrice) AS Revenue
FROM OrderItems i
JOIN Products p ON p.Id = i.ProductId
JOIN Categories c ON c.Id = p.CategoryId
GROUP BY c.Name
ORDER BY Revenue DESC;''',
    alt='''WITH roots AS (
    SELECT Id, Id AS RootId FROM Categories WHERE ParentId IS NULL
    UNION ALL
    SELECT c.Id, r.RootId FROM Categories c JOIN roots r ON c.ParentId = r.Id
), sales AS (
    SELECT r.RootId, i.Quantity * i.UnitPrice AS Amount
    FROM OrderItems i JOIN Orders o ON o.Id = i.OrderId JOIN Products p ON p.Id = i.ProductId JOIN roots r ON r.Id = p.CategoryId
    WHERE o.Status IN (N'new', N'paid', N'shipped')
), total AS (SELECT SUM(Amount) AS T FROM sales)
SELECT c.Name AS Category, SUM(s.Amount) AS Revenue, ROUND(SUM(s.Amount) * 100.0 / MAX(t.T), 2) AS SharePct
FROM sales s JOIN Categories c ON c.Id = s.RootId CROSS JOIN total t
GROUP BY c.Name
ORDER BY 2 DESC;''',
    ordered=True,
    tests=((BASE, None, None), ('Большой заказ инструментов', EXTRA_ORDERS, None)),
    hints=['Сначала рекурсивным CTE сопоставь каждой категории ее корень: пары `(Id, RootId)`.',
           'Второй CTE считает выручку по корню, третий шаг делит на общую сумму.',
           'Умножай на `100.0`, а не на `100`, чтобы не получить целочисленное деление.'])

m.problem('everywhere', 'Есть на всех складах', 2,
    'Найди товары, которые есть **на всех складах** в количестве больше нуля. Выведи `Sku`, сортировка по артикулу.',
    '''SELECT p.Sku
FROM Products p
JOIN Stock s ON s.ProductId = p.Id
WHERE s.Quantity > 0
GROUP BY p.Id, p.Sku
HAVING COUNT(DISTINCT s.WarehouseId) = (SELECT COUNT(*) FROM Warehouses)
ORDER BY p.Sku;''',
    '''SELECT DISTINCT p.Sku
FROM Products p
JOIN Stock s ON s.ProductId = p.Id
WHERE s.Quantity > 0
ORDER BY p.Sku;''',
    alt='''SELECT p.Sku
FROM Products p
WHERE NOT EXISTS (
    SELECT 1 FROM Warehouses w
    WHERE NOT EXISTS (SELECT 1 FROM Stock s WHERE s.WarehouseId = w.Id AND s.ProductId = p.Id AND s.Quantity > 0))
ORDER BY p.Sku;''',
    ordered=True,
    tests=((BASE, None, None), ('Новый склад', '''INSERT INTO Warehouses (Name, City) VALUES (N'Северный', N'Харьков');
INSERT INTO Stock (WarehouseId, ProductId, Quantity) VALUES (SCOPE_IDENTITY(), 1, 5), (SCOPE_IDENTITY(), 2, 0);''', None)),
    hints=['Посчитай для каждого товара, на скольких складах он есть, и сравни с числом складов.',
           'Число складов берется подзапросом, а не числом 3: склады могут добавиться.'])

# =====================================================================
m = SqlModule(5, 'windows', 'Оконные функции', 'OVER, PARTITION BY, ROW_NUMBER, RANK, накопительные суммы, LAG и LEAD')

m.lesson('l1', 'OVER, PARTITION BY и ранжирование', r'''
`GROUP BY` сворачивает строки: из десяти товаров категории остается одна строка с суммой. А если нужно оставить все
товары, но рядом с каждым показать среднюю цену его категории или его место в рейтинге? Для этого есть
**оконные функции**: они считают по "окну" строк, но не сворачивают результат.

```sql
SELECT Name, CategoryId, Price,
       AVG(Price) OVER (PARTITION BY CategoryId) AS CategoryAvg,
       Price - AVG(Price) OVER (PARTITION BY CategoryId) AS Diff
FROM Products;
```

* `OVER (...)` превращает обычную функцию в оконную;
* `PARTITION BY` делит строки на группы-окна (как `GROUP BY`, но без сворачивания);
* пустое `OVER ()` значит "окно это весь результат".

## Нумерация и рейтинг

```sql
SELECT Name, CategoryId, Price,
       ROW_NUMBER() OVER (PARTITION BY CategoryId ORDER BY Price DESC) AS RowNum,
       RANK()       OVER (PARTITION BY CategoryId ORDER BY Price DESC) AS Rnk,
       DENSE_RANK() OVER (PARTITION BY CategoryId ORDER BY Price DESC) AS DenseRnk
FROM Products;
```

| Цены | ROW_NUMBER | RANK | DENSE_RANK |
|---|---|---|---|
| 300 | 1 | 1 | 1 |
| 200 | 2 | 2 | 2 |
| 200 | 3 | 2 | 2 |
| 100 | 4 | 4 | 3 |

`ROW_NUMBER` всегда разный, `RANK` дает равным одинаковое место и пропускает следующие, `DENSE_RANK` не пропускает.

## Топ N в каждой группе

Классическая задача собеседований: "два самых дорогих товара в каждой категории". Оконную функцию нельзя
писать в `WHERE` (окна считаются после него), поэтому нумеруем в CTE и фильтруем снаружи:

```sql
WITH r AS (
    SELECT CategoryId, Name, Price,
           ROW_NUMBER() OVER (PARTITION BY CategoryId ORDER BY Price DESC, Name) AS rn
    FROM Products
)
SELECT CategoryId, Name, Price FROM r WHERE rn <= 2;
```

## NTILE: деление на группы

`NTILE(4) OVER (ORDER BY Spent DESC)` раскладывает строки на 4 почти равные части (квартили): 1 для лучших 25% и так далее.

> **Частая ошибка новичка.** Писать `WHERE ROW_NUMBER() OVER (...) = 1`. Оконные функции разрешены только в `SELECT`
> и `ORDER BY`. Нужен CTE или подзапрос.

## Проверь себя

Какой будет `DENSE_RANK` у цен 50, 40, 40, 30 при сортировке по убыванию?

<details><summary>Ответ</summary>

1, 2, 2, 3.

</details>
''', links=[('Microsoft Learn: OVER', f'{ML}/queries/select-over-clause-transact-sql'),
            ('Microsoft Learn: ранжирующие функции', f'{ML}/functions/ranking-functions-transact-sql'),
            ('METANIT: оконные функции', f'{MT}/4.18.php')],
    starter='''SELECT Name, CategoryId, Price,
       AVG(Price) OVER (PARTITION BY CategoryId) AS CategoryAvg,
       DENSE_RANK() OVER (PARTITION BY CategoryId ORDER BY Price DESC) AS PlaceInCategory
FROM Products
ORDER BY CategoryId, PlaceInCategory;''')

m.lesson('l2', 'Накопительные суммы, LAG и LEAD', r'''
Бухгалтеру нужен отчет "выручка по дням и выручка с начала месяца нарастающим итогом". Нарастающий итог это сумма
текущей строки и всех предыдущих: окно, которое растет вместе с номером строки.

## Нарастающий итог

```sql
WITH daily AS (
    SELECT o.OrderDate, SUM(i.Quantity * i.UnitPrice) AS Revenue
    FROM Orders o JOIN OrderItems i ON i.OrderId = o.Id
    WHERE o.Status <> N'cancelled'
    GROUP BY o.OrderDate
)
SELECT OrderDate, Revenue,
       SUM(Revenue) OVER (ORDER BY OrderDate ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS RunningTotal
FROM daily
ORDER BY OrderDate;
```

`ORDER BY` внутри `OVER` задает порядок накопления. Рамка `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`
означает "от первой строки до текущей". Если рамку не указать, по умолчанию используется `RANGE`: строки с одинаковым
значением сортировки посчитаются вместе. Чтобы не путаться, указывай `ROWS` явно.

Рамку можно сузить: `ROWS BETWEEN 6 PRECEDING AND CURRENT ROW` дает скользящую сумму за 7 строк.

## LAG и LEAD: соседние строки

```sql
SELECT CustomerId, Id, OrderDate,
       LAG(OrderDate)  OVER (PARTITION BY CustomerId ORDER BY OrderDate, Id) AS PrevDate,
       LEAD(OrderDate) OVER (PARTITION BY CustomerId ORDER BY OrderDate, Id) AS NextDate
FROM Orders;
```

`LAG(x)` берет значение из предыдущей строки окна, `LEAD(x)` из следующей. У первой строки `LAG` дает `NULL`.
Есть вариант со сдвигом и значением по умолчанию: `LAG(x, 1, 0)`.

С ними легко считать "сколько дней прошло с прошлого заказа":

```sql
DATEDIFF(DAY, LAG(OrderDate) OVER (PARTITION BY CustomerId ORDER BY OrderDate, Id), OrderDate)
```

## FIRST_VALUE и LAST_VALUE

`FIRST_VALUE(Name) OVER (PARTITION BY CategoryId ORDER BY Price DESC)` возвращает название самого дорогого товара
категории в каждой строке.

''' + PG + r''' Оконные функции в T-SQL почти такие же, как в PostgreSQL. Нет только `FILTER (WHERE ...)`
> у агрегатов: вместо него пишут `SUM(CASE WHEN ... THEN x END)`.

> **Частая ошибка новичка.** Сначала посчитать окно, а потом фильтровать: `WHERE` в том же запросе выполнится раньше окна
> и уберет строки, нужные для накопления. Фильтруй во внешнем запросе.

## Проверь себя

Что вернет `LAG(Price) OVER (ORDER BY Price)` для самой дешевой строки?

<details><summary>Ответ</summary>

`NULL`: у первой строки окна нет предыдущей.

</details>
''', links=[('Microsoft Learn: LAG', f'{ML}/functions/lag-transact-sql'),
            ('Microsoft Learn: рамка окна ROWS', f'{ML}/queries/select-over-clause-transact-sql#rows-or-range')],
    starter='''SELECT CustomerId, Id AS OrderId, OrderDate,
       LAG(OrderDate) OVER (PARTITION BY CustomerId ORDER BY OrderDate, Id) AS PrevOrder
FROM Orders
ORDER BY CustomerId, OrderDate, Id;''')

# ---------------------------------------------------------------- задачи s05
m.problem('price-rank', 'Место товара в категории', 1,
    'Для каждого товара выведи `CategoryId`, `Name`, `Price` и `Place`: место по цене в своей категории, дорогие первые, '
    'равные цены делят одно место, места идут без пропусков. Сортировка по категории, месту, названию.',
    '''SELECT CategoryId, Name, Price,
       DENSE_RANK() OVER (PARTITION BY CategoryId ORDER BY Price DESC) AS Place
FROM Products
ORDER BY CategoryId, Place, Name;''',
    '''SELECT CategoryId, Name, Price,
       ROW_NUMBER() OVER (ORDER BY Price DESC) AS Place
FROM Products
ORDER BY CategoryId, Place, Name;''',
    alt='''SELECT p.CategoryId, p.Name, p.Price,
       (SELECT COUNT(DISTINCT x.Price) FROM Products x WHERE x.CategoryId = p.CategoryId AND x.Price > p.Price) + 1 AS Place
FROM Products p
ORDER BY 1, 4, 2;''',
    ordered=True,
    tests=((BASE, None, None), ('Одинаковые цены', '''INSERT INTO Products (Sku, Name, CategoryId, SupplierId, Price, WeightKg, IsActive, CreatedAt)
VALUES (N'TST-301', N'Сыр плавленый', 5, 1, 310.00, 0.200, 1, '2025-06-01'),
       (N'TST-302', N'Масло сливочное', 5, 1, 54.00, 0.200, 1, '2025-06-01');''', None)),
    hints=['"Равные делят место, без пропусков" это `DENSE_RANK`.', 'Окно по категории: `PARTITION BY CategoryId`.'])

m.problem('top2', 'Два самых дорогих в каждой категории', 2,
    'Для каждой категории выведи **два самых дорогих** товара в продаже (при равной цене выше тот, у кого название раньше по алфавиту). '
    'Столбцы `CategoryId`, `Name`, `Price`. Сортировка по категории, по убыванию цены, по названию.',
    '''WITH r AS (
    SELECT CategoryId, Name, Price,
           ROW_NUMBER() OVER (PARTITION BY CategoryId ORDER BY Price DESC, Name) AS rn
    FROM Products
    WHERE IsActive = 1
)
SELECT CategoryId, Name, Price
FROM r
WHERE rn <= 2
ORDER BY CategoryId, Price DESC, Name;''',
    '''SELECT TOP 2 CategoryId, Name, Price
FROM Products
ORDER BY Price DESC;''',
    alt='''SELECT p.CategoryId, p.Name, p.Price
FROM Products p
WHERE p.IsActive = 1
  AND (SELECT COUNT(*) FROM Products x
       WHERE x.CategoryId = p.CategoryId AND x.IsActive = 1
         AND (x.Price > p.Price OR (x.Price = p.Price AND x.Name < p.Name))) < 2
ORDER BY 1, 3 DESC, 2;''',
    ordered=True,
    tests=((BASE, None, None), ('Ничьи по цене', '''INSERT INTO Products (Sku, Name, CategoryId, SupplierId, Price, WeightKg, IsActive, CreatedAt)
VALUES (N'TST-311', N'Бри', 5, 1, 310.00, 0.200, 1, '2025-06-01'),
       (N'TST-312', N'Камамбер', 5, 1, 310.00, 0.200, 1, '2025-06-01'),
       (N'TST-313', N'Элитный сыр', 5, 1, 900.00, 0.200, 0, '2025-06-01');''', None)),
    hints=['Пронумеруй товары внутри категории `ROW_NUMBER() OVER (PARTITION BY ... ORDER BY Price DESC, Name)`.',
           'Фильтр `rn <= 2` делается во внешнем запросе.'])

m.problem('running-total', 'Нарастающий итог выручки', 2,
    'Посчитай выручку по дням (по не отмененным заказам) и нарастающий итог. Столбцы `OrderDate`, `Revenue`, `RunningTotal`. '
    'Сортировка по дате.',
    '''WITH daily AS (
    SELECT o.OrderDate, SUM(i.Quantity * i.UnitPrice) AS Revenue
    FROM Orders o
    JOIN OrderItems i ON i.OrderId = o.Id
    WHERE o.Status <> N'cancelled'
    GROUP BY o.OrderDate
)
SELECT OrderDate, Revenue,
       SUM(Revenue) OVER (ORDER BY OrderDate ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS RunningTotal
FROM daily
ORDER BY OrderDate;''',
    '''SELECT o.OrderDate, SUM(i.Quantity * i.UnitPrice) AS Revenue
FROM Orders o
JOIN OrderItems i ON i.OrderId = o.Id
GROUP BY o.OrderDate
ORDER BY o.OrderDate;''',
    alt='''WITH daily AS (
    SELECT o.OrderDate, SUM(i.Quantity * i.UnitPrice) AS Revenue
    FROM Orders o JOIN OrderItems i ON i.OrderId = o.Id
    WHERE o.Status IN (N'new', N'paid', N'shipped')
    GROUP BY o.OrderDate
)
SELECT d.OrderDate, d.Revenue, (SELECT SUM(x.Revenue) FROM daily x WHERE x.OrderDate <= d.OrderDate) AS RunningTotal
FROM daily d
ORDER BY 1;''',
    ordered=True,
    tests=((BASE, None, None), ('Новый день с заказом', EXTRA_ORDERS, None)),
    hints=['Сначала сверни выручку по дням (CTE), потом считай окно по уже свернутым строкам.',
           '`SUM(Revenue) OVER (ORDER BY OrderDate ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)`.'])

m.problem('days-between', 'Дни между заказами', 2,
    'Для каждого заказа выведи, сколько дней прошло с **предыдущего заказа того же клиента** (для первого заказа `NULL`). '
    'Порядок заказов клиента: по дате, при равной дате по `Id`. Столбцы `CustomerId`, `OrderId`, `OrderDate`, `DaysSincePrev`. '
    'Сортировка по клиенту, дате, `Id`.',
    '''SELECT CustomerId, Id AS OrderId, OrderDate,
       DATEDIFF(DAY, LAG(OrderDate) OVER (PARTITION BY CustomerId ORDER BY OrderDate, Id), OrderDate) AS DaysSincePrev
FROM Orders
ORDER BY CustomerId, OrderDate, Id;''',
    '''SELECT CustomerId, Id AS OrderId, OrderDate,
       DATEDIFF(DAY, LAG(OrderDate) OVER (ORDER BY OrderDate), OrderDate) AS DaysSincePrev
FROM Orders
ORDER BY CustomerId, OrderDate, Id;''',
    alt='''SELECT o.CustomerId, o.Id AS OrderId, o.OrderDate,
       DATEDIFF(DAY, (SELECT TOP 1 x.OrderDate FROM Orders x
                      WHERE x.CustomerId = o.CustomerId AND (x.OrderDate < o.OrderDate OR (x.OrderDate = o.OrderDate AND x.Id < o.Id))
                      ORDER BY x.OrderDate DESC, x.Id DESC), o.OrderDate) AS DaysSincePrev
FROM Orders o
ORDER BY 1, 3, 2;''',
    ordered=True,
    tests=((BASE, None, None), ('Два заказа в один день', '''INSERT INTO Orders (CustomerId, WarehouseId, OrderDate, Status) VALUES
(3, 1, '2026-01-10', N'new'), (3, 1, '2026-01-10', N'new'), (3, 2, '2026-01-20', N'paid');''', None)),
    hints=['`LAG(OrderDate) OVER (PARTITION BY CustomerId ORDER BY OrderDate, Id)` дает дату предыдущего заказа клиента.',
           '`DATEDIFF(DAY, предыдущая, текущая)` с `NULL` вернет `NULL`, это и нужно для первого заказа.'])

m.problem('above-category-avg', 'Дороже среднего по своей категории', 2,
    'Выведи товары, которые дороже **средней цены своей категории** (по всем товарам категории). '
    'Столбцы `CategoryId`, `Name`, `Price`, `CategoryAvg` (средняя, округленная до двух знаков). Сортировка по категории и названию.',
    '''WITH t AS (
    SELECT CategoryId, Name, Price, AVG(Price) OVER (PARTITION BY CategoryId) AS a
    FROM Products
)
SELECT CategoryId, Name, Price, ROUND(a, 2) AS CategoryAvg
FROM t
WHERE Price > a
ORDER BY CategoryId, Name;''',
    '''SELECT CategoryId, Name, Price, ROUND(AVG(Price) OVER (), 2) AS CategoryAvg
FROM Products
ORDER BY CategoryId, Name;''',
    alt='''SELECT p.CategoryId, p.Name, p.Price, ROUND(c.a, 2) AS CategoryAvg
FROM Products p
JOIN (SELECT CategoryId, AVG(Price) AS a FROM Products GROUP BY CategoryId) c ON c.CategoryId = p.CategoryId
WHERE p.Price > c.a
ORDER BY 1, 2;''',
    ordered=True,
    tests=((BASE, None, None), ('Категория из одного товара', '''INSERT INTO Categories (Name, ParentId) VALUES (N'Подарки', NULL);
INSERT INTO Products (Sku, Name, CategoryId, SupplierId, Price, WeightKg, IsActive, CreatedAt)
VALUES (N'GFT-001', N'Подарочная карта', SCOPE_IDENTITY(), NULL, 500.00, NULL, 1, '2025-06-01');''', None)),
    hints=['Среднее по категории рядом с каждой строкой: `AVG(Price) OVER (PARTITION BY CategoryId)`.',
           'Сравнивать с оконным значением можно только во внешнем запросе.'])

m.problem('quartiles', 'Квартили клиентов по тратам', 3,
    'Раздели клиентов, у которых есть **не отмененные** заказы, на 4 группы по сумме покупок (1 у тех, кто тратит больше всех). '
    'При равных суммах выше тот, у кого `Id` меньше. Столбцы `CustomerId`, `Spent`, `Quartile`. '
    'Сортировка по убыванию суммы, потом по `CustomerId`.',
    '''WITH s AS (
    SELECT o.CustomerId, SUM(i.Quantity * i.UnitPrice) AS Spent
    FROM Orders o
    JOIN OrderItems i ON i.OrderId = o.Id
    WHERE o.Status <> N'cancelled'
    GROUP BY o.CustomerId
)
SELECT CustomerId, Spent, NTILE(4) OVER (ORDER BY Spent DESC, CustomerId) AS Quartile
FROM s
ORDER BY Spent DESC, CustomerId;''',
    '''SELECT o.CustomerId, SUM(i.Quantity * i.UnitPrice) AS Spent, 1 AS Quartile
FROM Orders o
JOIN OrderItems i ON i.OrderId = o.Id
GROUP BY o.CustomerId
ORDER BY Spent DESC, o.CustomerId;''',
    alt='''WITH s AS (
    SELECT o.CustomerId, SUM(i.Quantity * i.UnitPrice) AS Spent
    FROM Orders o JOIN OrderItems i ON i.OrderId = o.Id
    WHERE o.Status IN (N'new', N'paid', N'shipped')
    GROUP BY o.CustomerId
), n AS (
    SELECT CustomerId, Spent, ROW_NUMBER() OVER (ORDER BY Spent DESC, CustomerId) - 1 AS i, COUNT(*) OVER () AS cnt FROM s
)
SELECT CustomerId, Spent,
       CASE WHEN i < (cnt / 4 + IIF(cnt % 4 > 0, 1, 0)) * 1 THEN 1
            WHEN i < (cnt / 4) * 2 + IIF(cnt % 4 > 0, 1, 0) + IIF(cnt % 4 > 1, 1, 0) THEN 2
            WHEN i < (cnt / 4) * 3 + IIF(cnt % 4 > 0, 1, 0) + IIF(cnt % 4 > 1, 1, 0) + IIF(cnt % 4 > 2, 1, 0) THEN 3
            ELSE 4 END AS Quartile
FROM n
ORDER BY 2 DESC, 1;''',
    ordered=True,
    tests=((BASE, None, None), ('Новый клиент с большим заказом', EXTRA_ORDERS, None)),
    hints=['Сначала сумма по клиенту (CTE), потом `NTILE(4) OVER (ORDER BY Spent DESC, CustomerId)`.',
           'Если строк не делится на 4, первые группы получают на одну строку больше.'])

# =====================================================================
m = SqlModule(6, 'dml-ddl', 'Изменение данных и таблицы', 'INSERT, UPDATE, DELETE, CREATE TABLE, ключи и ограничения')

m.lesson('l1', 'INSERT, UPDATE и DELETE', r'''
До сих пор мы только читали. Теперь будем менять данные: принимать товар, менять цены, удалять ошибки.
Здесь цена ошибки выше: неправильный `SELECT` просто покажет не то, а `UPDATE` без условия испортит всю таблицу.
(В SharpLearn каждый запуск идет на свежей копии базы, так что ошибаться можно спокойно.)

## INSERT

```sql
INSERT INTO Suppliers (Name, City, Phone, Rating)
VALUES (N'Свежие овощи', N'Днепр', NULL, 5);

SELECT SCOPE_IDENTITY() AS NewId;     -- Id, который выдала база только что
```

* перечисляй столбцы явно: так запрос не сломается, если в таблицу добавят новый столбец;
* `Id` с `IDENTITY` база заполняет сама, его не указывают;
* можно вставить несколько строк одним `VALUES (...), (...)` или результат запроса: `INSERT INTO t (...) SELECT ...`.

## UPDATE

```sql
UPDATE Products
SET Price = ROUND(Price * 1.10, 2)
WHERE SupplierId = 5;
```

**Без `WHERE` обновятся все строки таблицы.** Хорошая привычка: сначала написать `SELECT` с тем же `WHERE`,
посмотреть, какие строки попадут, и только потом заменить его на `UPDATE`.

Обновление с соединением (T-SQL):

```sql
UPDATE p
SET p.Price = p.Price * 1.1
FROM Products p
JOIN Suppliers s ON s.Id = p.SupplierId
WHERE s.Name = N'МастерТул';
```

## DELETE

```sql
DELETE FROM OrderItems WHERE OrderId IN (SELECT Id FROM Orders WHERE Status = N'cancelled');
DELETE FROM Orders WHERE Status = N'cancelled';
```

Порядок важен: строки заказа ссылаются на заказ (внешний ключ). Если сначала удалить заказ, база не даст:
"The DELETE statement conflicted with the REFERENCE constraint". Сначала удаляются **дочерние** строки, потом родительские.

## OUTPUT: что изменилось

```sql
UPDATE Stock SET Quantity = Quantity - 5
OUTPUT deleted.Quantity AS Was, inserted.Quantity AS Now
WHERE WarehouseId = 1 AND ProductId = 1;
```

`deleted` содержит строки до изменения, `inserted` после. Те же псевдотаблицы используются в триггерах (модуль 9).

## Удаление дубликатов

Частая практическая задача: оставить одну запись из одинаковых. Окно нумерует дубликаты, и из CTE можно удалять:

```sql
WITH d AS (
    SELECT Id, ROW_NUMBER() OVER (PARTITION BY Email ORDER BY Id) AS rn
    FROM Customers
    WHERE Email IS NOT NULL
)
DELETE FROM d WHERE rn > 1;
```

''' + PG + r''' Вместо `RETURNING` в T-SQL `OUTPUT inserted.*`. `INSERT ... ON CONFLICT` нет, вместо него
> пишут проверку `IF EXISTS` или `MERGE`.

> **Частая ошибка новичка.** `UPDATE` или `DELETE` без `WHERE`. В рабочей базе это авария. Проверяй условие через `SELECT`.

## Проверь себя

В каком порядке удалять заказ и его строки и почему?

<details><summary>Ответ</summary>

Сначала строки (`OrderItems`), потом заказ: строки ссылаются на заказ внешним ключом, и пока они есть, заказ удалить нельзя.

</details>
''', links=[('Microsoft Learn: INSERT', f'{ML}/statements/insert-transact-sql'),
            ('Microsoft Learn: UPDATE', f'{ML}/queries/update-transact-sql'),
            ('Microsoft Learn: OUTPUT', f'{ML}/queries/output-clause-transact-sql'),
            ('METANIT: добавление, изменение и удаление', f'{MT}/3.1.php')],
    starter='''UPDATE Stock SET Quantity = Quantity - 5
OUTPUT inserted.WarehouseId, inserted.ProductId, deleted.Quantity AS Was, inserted.Quantity AS Now
WHERE WarehouseId = 1 AND ProductId = 1;''')

m.lesson('l2', 'CREATE TABLE: типы, ключи и ограничения', r'''
Таблица это не просто "лист с колонками". Хорошая таблица сама **не дает записать неправильные данные**:
отрицательный остаток, отзыв на несуществующий товар, два одинаковых артикула. Эти правила называются **ограничениями**.

```sql
CREATE TABLE Reviews (
    Id INT IDENTITY(1,1) PRIMARY KEY,
    ProductId INT NOT NULL REFERENCES Products(Id),
    CustomerId INT NOT NULL REFERENCES Customers(Id),
    Rating TINYINT NOT NULL CHECK (Rating BETWEEN 1 AND 5),
    Comment NVARCHAR(500) NULL,
    CreatedAt DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    CONSTRAINT UQ_Reviews_Product_Customer UNIQUE (ProductId, CustomerId)
);
```

## Типы данных

| Нужно хранить | Тип |
|---|---|
| целое число | `INT` (до 2 млрд), `BIGINT`, `SMALLINT`, `TINYINT` (0-255) |
| деньги, точные дроби | `DECIMAL(p, s)`: `DECIMAL(10,2)` это 8 цифр до точки и 2 после |
| приблизительное число | `FLOAT` (для денег не используют) |
| текст | `NVARCHAR(n)` с Unicode, `NVARCHAR(MAX)` для длинного |
| да/нет | `BIT` |
| дата, дата и время | `DATE`, `DATETIME2` |
| уникальный идентификатор | `UNIQUEIDENTIFIER` (GUID) |

`VARCHAR` без `N` хранит текст в однобайтовой кодировке, и русские буквы могут превратиться в вопросы. Для текста от пользователей бери `NVARCHAR`.

## Ограничения

| Ограничение | Что гарантирует |
|---|---|
| `PRIMARY KEY` | значение есть и не повторяется, по нему ищут строку |
| `FOREIGN KEY ... REFERENCES` | ссылка указывает на существующую строку |
| `UNIQUE` | значение не повторяется |
| `CHECK (условие)` | условие выполняется |
| `NOT NULL` | значение обязательно |
| `DEFAULT` | значение, если при вставке его не указали |

Ограничениям удобно давать имена (`CONSTRAINT UQ_...`): тогда в сообщении об ошибке сразу видно, какое правило нарушено.

## Изменение таблицы

```sql
ALTER TABLE Products ADD MinStock INT NOT NULL CONSTRAINT DF_Products_MinStock DEFAULT 10;
ALTER TABLE Products ADD CONSTRAINT CK_Products_MinStock CHECK (MinStock >= 0);
ALTER TABLE Products DROP CONSTRAINT CK_Products_MinStock;
DROP TABLE Reviews;
```

Добавить `NOT NULL` столбец в непустую таблицу можно только с `DEFAULT`: иначе непонятно, что записать в старые строки.

## Нормализация в двух словах

Каждый факт хранится в одном месте: название категории в `Categories`, а в товаре только ее номер. Если в строке
появляются повторяющиеся группы (`Phone1`, `Phone2`, `Phone3`) или данные, зависящие не от ключа, это сигнал
вынести их в отдельную таблицу.

''' + PG + r''' Вместо `SERIAL` и `GENERATED AS IDENTITY` в T-SQL `IDENTITY(1,1)`. Вместо `TEXT` пишут
> `NVARCHAR(MAX)`, вместо `BOOLEAN` пишут `BIT`, вместо `TIMESTAMP` пишут `DATETIME2`, а вместо `now()` пишут `SYSDATETIME()`.

> **Частая ошибка новичка.** `UNIQUE` на столбце, где часто бывает `NULL`. В SQL Server `UNIQUE` разрешает только **один**
> `NULL`. Для "уникально среди заполненных" нужен фильтрованный индекс (модуль 7).

## Проверь себя

Почему `DECIMAL(10,2)`, а не `FLOAT` для цены?

<details><summary>Ответ</summary>

`FLOAT` хранит числа приближенно в двоичном виде, и копейки могут "уплыть" (0.1 + 0.2 не равно 0.3).
`DECIMAL` хранит десятичные дроби точно.

</details>
''', links=[('Microsoft Learn: CREATE TABLE', f'{ML}/statements/create-table-transact-sql'),
            ('Microsoft Learn: типы данных', f'{ML}/data-types/data-types-transact-sql'),
            ('METANIT: ограничения столбцов', f'{MT}/2.5.php')],
    starter='''CREATE TABLE Reviews (
    Id INT IDENTITY(1,1) PRIMARY KEY,
    ProductId INT NOT NULL REFERENCES Products(Id),
    Rating TINYINT NOT NULL CHECK (Rating BETWEEN 1 AND 5)
);

INSERT INTO Reviews (ProductId, Rating) VALUES (1, 5), (2, 4);
SELECT * FROM Reviews;''')

# ---------------------------------------------------------------- задачи s06
m.problem('new-supplier', 'Новый поставщик и его товары', 1,
    'Добавь поставщика и два его товара:\n\n'
    '| Поставщик | Город | Телефон | Рейтинг |\n|---|---|---|---|\n| Свежие овощи | Днепр | нет (NULL) | 5 |\n\n'
    '| Sku | Name | CategoryId | Price | WeightKg | IsActive | CreatedAt |\n|---|---|---|---|---|---|---|\n'
    '| VEG-001 | Картофель | 7 | 18.50 | 1.000 | 1 | 2026-01-15 |\n| VEG-002 | Морковь | 7 | 22.00 | 1.000 | 1 | 2026-01-15 |\n\n'
    'У товаров `SupplierId` должен указывать на нового поставщика. Номер поставщика заранее неизвестен: '
    'возьми его после вставки (например, через `SCOPE_IDENTITY()`).',
    '''INSERT INTO Suppliers (Name, City, Phone, Rating)
VALUES (N'Свежие овощи', N'Днепр', NULL, 5);

DECLARE @sid INT = SCOPE_IDENTITY();

INSERT INTO Products (Sku, Name, CategoryId, SupplierId, Price, WeightKg, IsActive, CreatedAt) VALUES
(N'VEG-001', N'Картофель', 7, @sid, 18.50, 1.000, 1, '2026-01-15'),
(N'VEG-002', N'Морковь', 7, @sid, 22.00, 1.000, 1, '2026-01-15');''',
    '''INSERT INTO Suppliers (Name, City, Phone, Rating)
VALUES (N'Свежие овощи', N'Днепр', NULL, 5);''',
    alt='''INSERT INTO Suppliers (Name, City, Rating) VALUES (N'Свежие овощи', N'Днепр', 5);
INSERT INTO Products (Sku, Name, CategoryId, SupplierId, Price, WeightKg, IsActive, CreatedAt)
SELECT v.Sku, v.Name, 7, s.Id, v.Price, 1.000, 1, '2026-01-15'
FROM (VALUES (N'VEG-001', N'Картофель', 18.50), (N'VEG-002', N'Морковь', 22.00)) AS v (Sku, Name, Price)
CROSS JOIN (SELECT MAX(Id) AS Id FROM Suppliers WHERE Name = N'Свежие овощи') AS s;''',
    tests=((BASE, None, '''SELECT s.Name, s.City, s.Phone, s.Rating, p.Sku, p.Name AS Product, p.CategoryId, p.Price, p.WeightKg, p.IsActive, p.CreatedAt
FROM Products p
JOIN Suppliers s ON s.Id = p.SupplierId
WHERE p.Sku LIKE N'VEG-%'
ORDER BY p.Sku;'''),
           ('Поставщик с таким же именем уже был', '''INSERT INTO Suppliers (Name, City, Phone, Rating) VALUES (N'Свежие овощи', N'Херсон', NULL, 3);''',
            '''SELECT s.City, p.Sku, (SELECT COUNT(*) FROM Suppliers) AS Suppliers
FROM Products p JOIN Suppliers s ON s.Id = p.SupplierId
WHERE p.Sku LIKE N'VEG-%' ORDER BY p.Sku;''')),
    hints=['После `INSERT` поставщика запомни его номер: `DECLARE @sid INT = SCOPE_IDENTITY();`.',
           'Не ищи поставщика по имени: поставщик с таким именем мог уже существовать.'])

m.problem('raise-prices', 'Поставщик поднял цены', 1,
    'Поставщик **«МастерТул»** поднял цены на 10%. Обнови цены **только его** товаров, округлив до копеек.',
    '''UPDATE Products
SET Price = ROUND(Price * 1.10, 2)
WHERE SupplierId = (SELECT Id FROM Suppliers WHERE Name = N'МастерТул');''',
    '''UPDATE Products
SET Price = Price * 1.10;''',
    alt='''UPDATE p
SET p.Price = CAST(p.Price * 1.1 AS DECIMAL(10,2))
FROM Products p
JOIN Suppliers s ON s.Id = p.SupplierId
WHERE s.Name = N'МастерТул';''',
    tests=((BASE, None, 'SELECT Sku, Price FROM Products ORDER BY Sku;'),
           ('Цена с округлением', '''UPDATE Products SET Price = 99.95 WHERE Sku = N'TLS-002';''', 'SELECT Sku, Price FROM Products ORDER BY Sku;')),
    hints=['Без `WHERE` подорожает весь склад.', 'Номер поставщика найди по имени подзапросом или через `JOIN`.'])

m.problem('purge-cancelled', 'Удалить отмененные заказы', 2,
    'Удали все **отмененные** заказы вместе с их строками. Остальные заказы трогать нельзя.',
    '''DELETE FROM OrderItems
WHERE OrderId IN (SELECT Id FROM Orders WHERE Status = N'cancelled');

DELETE FROM Orders
WHERE Status = N'cancelled';''',
    '''DELETE FROM Orders
WHERE Status = N'cancelled';''',
    alt='''DELETE i FROM OrderItems i JOIN Orders o ON o.Id = i.OrderId WHERE o.Status = N'cancelled';
DELETE o FROM Orders o WHERE o.Status = N'cancelled';''',
    tests=((BASE, None, '''SELECT (SELECT COUNT(*) FROM Orders) AS Orders,
       (SELECT COUNT(*) FROM OrderItems) AS Items,
       (SELECT COUNT(*) FROM Orders WHERE Status = N'cancelled') AS Cancelled,
       (SELECT COUNT(*) FROM OrderItems i WHERE NOT EXISTS (SELECT 1 FROM Orders o WHERE o.Id = i.OrderId)) AS Orphans;'''),),
    hints=['Заготовка падает с ошибкой внешнего ключа. Почему?', 'Сначала удаляются строки заказов, потом сами заказы.'])

m.problem('dedupe', 'Дубликаты клиентов', 2,
    'При импорте некоторые клиенты задвоились: у них одинаковая почта. Удали дубликаты, оставив у каждой почты клиента '
    'с **наименьшим** `Id`. Клиенты **без почты** дубликатами не считаются, их удалять нельзя.\n\n'
    'В учебных данных дубликатов нет, они добавляются во втором тесте (у них нет заказов).',
    '''WITH d AS (
    SELECT Id, ROW_NUMBER() OVER (PARTITION BY Email ORDER BY Id) AS rn
    FROM Customers
    WHERE Email IS NOT NULL
)
DELETE FROM d
WHERE rn > 1;''',
    '''WITH d AS (
    SELECT Id, ROW_NUMBER() OVER (PARTITION BY Email ORDER BY Id) AS rn
    FROM Customers
)
DELETE FROM d
WHERE rn > 1;''',
    alt='''DELETE c
FROM Customers c
WHERE c.Email IS NOT NULL
  AND EXISTS (SELECT 1 FROM Customers x WHERE x.Email = c.Email AND x.Id < c.Id);''',
    tests=((BASE, None, 'SELECT Id, Name, Email FROM Customers ORDER BY Id;'),
           ('Дубликаты и клиенты без почты', '''INSERT INTO Customers (Name, Email, City, RegisteredAt) VALUES
(N'Иван П.', N'client1@mail.ua', N'Киев', '2025-10-01'),
(N'Ольга К.', N'client2@mail.ua', NULL, '2025-10-02'),
(N'Иван Петренко', N'client1@mail.ua', N'Киев', '2025-10-03'),
(N'Без почты 1', NULL, N'Львов', '2025-10-04'),
(N'Без почты 2', NULL, N'Львов', '2025-10-05');''', 'SELECT Id, Name, Email FROM Customers ORDER BY Id;')),
    hints=['Пронумеруй клиентов внутри одной почты: `ROW_NUMBER() OVER (PARTITION BY Email ORDER BY Id)`.',
           'Из CTE можно удалять: `DELETE FROM d WHERE rn > 1`.',
           'Все `NULL` попадут в одну группу окна. Исключи их через `WHERE Email IS NOT NULL`.'])

REVIEWS_CHECK = '''DECLARE @r TABLE (N INT, CaseName NVARCHAR(100), Result NVARCHAR(20));
BEGIN TRY INSERT INTO Reviews (ProductId, CustomerId, Rating, Comment) VALUES (1, 1, 5, N'Отлично'); INSERT INTO @r VALUES (1, N'обычный отзыв', N'принят'); END TRY
BEGIN CATCH INSERT INTO @r VALUES (1, N'обычный отзыв', N'отклонен'); END CATCH;
BEGIN TRY INSERT INTO Reviews (ProductId, CustomerId, Rating) VALUES (2, 1, 4); INSERT INTO @r VALUES (2, N'без комментария', N'принят'); END TRY
BEGIN CATCH INSERT INTO @r VALUES (2, N'без комментария', N'отклонен'); END CATCH;
BEGIN TRY INSERT INTO Reviews (ProductId, CustomerId, Rating) VALUES (3, 1, 6); INSERT INTO @r VALUES (3, N'оценка 6', N'принят'); END TRY
BEGIN CATCH INSERT INTO @r VALUES (3, N'оценка 6', N'отклонен'); END CATCH;
BEGIN TRY INSERT INTO Reviews (ProductId, CustomerId, Rating) VALUES (4, 1, 0); INSERT INTO @r VALUES (4, N'оценка 0', N'принят'); END TRY
BEGIN CATCH INSERT INTO @r VALUES (4, N'оценка 0', N'отклонен'); END CATCH;
BEGIN TRY INSERT INTO Reviews (ProductId, CustomerId, Rating) VALUES (1, 1, 3); INSERT INTO @r VALUES (5, N'второй отзыв того же клиента на товар', N'принят'); END TRY
BEGIN CATCH INSERT INTO @r VALUES (5, N'второй отзыв того же клиента на товар', N'отклонен'); END CATCH;
BEGIN TRY INSERT INTO Reviews (ProductId, CustomerId, Rating) VALUES (1, 2, 3); INSERT INTO @r VALUES (6, N'отзыв другого клиента на тот же товар', N'принят'); END TRY
BEGIN CATCH INSERT INTO @r VALUES (6, N'отзыв другого клиента на тот же товар', N'отклонен'); END CATCH;
BEGIN TRY INSERT INTO Reviews (ProductId, CustomerId, Rating) VALUES (99999, 1, 5); INSERT INTO @r VALUES (7, N'несуществующий товар', N'принят'); END TRY
BEGIN CATCH INSERT INTO @r VALUES (7, N'несуществующий товар', N'отклонен'); END CATCH;
BEGIN TRY INSERT INTO Reviews (ProductId, CustomerId, Rating) VALUES (5, 99999, 5); INSERT INTO @r VALUES (8, N'несуществующий клиент', N'принят'); END TRY
BEGIN CATCH INSERT INTO @r VALUES (8, N'несуществующий клиент', N'отклонен'); END CATCH;
BEGIN TRY INSERT INTO Reviews (ProductId, CustomerId, Rating) VALUES (6, 1, NULL); INSERT INTO @r VALUES (9, N'без оценки', N'принят'); END TRY
BEGIN CATCH INSERT INTO @r VALUES (9, N'без оценки', N'отклонен'); END CATCH;
BEGIN TRY INSERT INTO Reviews (ProductId, CustomerId, Rating, Comment) VALUES (7, 1, 5, REPLICATE(N'я', 501)); INSERT INTO @r VALUES (10, N'комментарий 501 символ', N'принят'); END TRY
BEGIN CATCH INSERT INTO @r VALUES (10, N'комментарий 501 символ', N'отклонен'); END CATCH;
INSERT INTO @r SELECT 11, N'дата заполнилась сама',
    CASE WHEN NOT EXISTS (SELECT 1 FROM Reviews WHERE CreatedAt IS NULL) AND EXISTS (SELECT 1 FROM Reviews) THEN N'да' ELSE N'нет' END;
INSERT INTO @r SELECT 12, N'Id выдается автоматически', CASE WHEN COLUMNPROPERTY(OBJECT_ID(N'Reviews'), N'Id', 'IsIdentity') = 1 THEN N'да' ELSE N'нет' END;
SELECT N, CaseName, Result FROM @r ORDER BY N;'''

m.problem('reviews-table', 'Таблица отзывов', 2,
    'Создай таблицу `Reviews` для отзывов покупателей:\n\n'
    '| Столбец | Правило |\n|---|---|\n'
    '| `Id` | целое, первичный ключ, выдается автоматически |\n'
    '| `ProductId` | обязательный, ссылается на `Products` |\n'
    '| `CustomerId` | обязательный, ссылается на `Customers` |\n'
    '| `Rating` | обязательный, целое от 1 до 5 |\n'
    '| `Comment` | необязательный текст до 500 символов (русские буквы тоже) |\n'
    '| `CreatedAt` | дата и время, если не указано, ставится текущее |\n\n'
    'Один клиент может оставить на товар только **один** отзыв. Проверка вставит в таблицу правильные и неправильные отзывы '
    'и посмотрит, какие база примет.',
    '''CREATE TABLE Reviews (
    Id INT IDENTITY(1,1) PRIMARY KEY,
    ProductId INT NOT NULL REFERENCES Products(Id),
    CustomerId INT NOT NULL REFERENCES Customers(Id),
    Rating TINYINT NOT NULL CHECK (Rating BETWEEN 1 AND 5),
    Comment NVARCHAR(500) NULL,
    CreatedAt DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    CONSTRAINT UQ_Reviews_Product_Customer UNIQUE (ProductId, CustomerId)
);''',
    '''CREATE TABLE Reviews (
    Id INT IDENTITY(1,1) PRIMARY KEY,
    ProductId INT,
    CustomerId INT,
    Rating INT,
    Comment NVARCHAR(MAX),
    CreatedAt DATETIME2
);''',
    alt='''CREATE TABLE Reviews (
    Id INT NOT NULL IDENTITY(1,1),
    ProductId INT NOT NULL,
    CustomerId INT NOT NULL,
    Rating INT NOT NULL,
    Comment NVARCHAR(500),
    CreatedAt DATETIME2 NOT NULL CONSTRAINT DF_Reviews_CreatedAt DEFAULT (GETDATE()),
    CONSTRAINT PK_Reviews PRIMARY KEY (Id),
    CONSTRAINT FK_Reviews_Products FOREIGN KEY (ProductId) REFERENCES Products (Id),
    CONSTRAINT FK_Reviews_Customers FOREIGN KEY (CustomerId) REFERENCES Customers (Id),
    CONSTRAINT CK_Reviews_Rating CHECK (Rating >= 1 AND Rating <= 5)
);
CREATE UNIQUE INDEX UX_Reviews_Product_Customer ON Reviews (ProductId, CustomerId);''',
    tests=((BASE, None, REVIEWS_CHECK),),
    hints=['Ссылка на другую таблицу: `ProductId INT NOT NULL REFERENCES Products(Id)`.',
           'Диапазон оценки: `CHECK (Rating BETWEEN 1 AND 5)`.',
           '"Один отзыв клиента на товар" это `UNIQUE (ProductId, CustomerId)` на два столбца сразу.',
           'Текущее время по умолчанию: `DEFAULT SYSDATETIME()`.'])

MINSTOCK_CHECK = '''DECLARE @r TABLE (N INT, CaseName NVARCHAR(100), Result NVARCHAR(50));
INSERT INTO @r SELECT 1, N'у старых товаров 10', CASE WHEN NOT EXISTS (SELECT 1 FROM Products WHERE MinStock <> 10 OR MinStock IS NULL) THEN N'да' ELSE N'нет' END;
BEGIN TRY
    INSERT INTO Products (Sku, Name, CategoryId, Price, CreatedAt) VALUES (N'CHK-1', N'Проверка', 7, 1, '2026-01-01');
    INSERT INTO @r SELECT 2, N'новый товар без MinStock', CONCAT(N'принят, MinStock = ', MinStock) FROM Products WHERE Sku = N'CHK-1';
END TRY BEGIN CATCH INSERT INTO @r VALUES (2, N'новый товар без MinStock', N'отклонен'); END CATCH;
BEGIN TRY
    INSERT INTO Products (Sku, Name, CategoryId, Price, CreatedAt, MinStock) VALUES (N'CHK-2', N'Проверка', 7, 1, '2026-01-01', -1);
    INSERT INTO @r VALUES (3, N'MinStock = -1', N'принят');
END TRY BEGIN CATCH INSERT INTO @r VALUES (3, N'MinStock = -1', N'отклонен'); END CATCH;
BEGIN TRY
    INSERT INTO Products (Sku, Name, CategoryId, Price, CreatedAt, MinStock) VALUES (N'CHK-3', N'Проверка', 7, 1, '2026-01-01', NULL);
    INSERT INTO @r VALUES (4, N'MinStock = NULL', N'принят');
END TRY BEGIN CATCH INSERT INTO @r VALUES (4, N'MinStock = NULL', N'отклонен'); END CATCH;
BEGIN TRY
    UPDATE Products SET MinStock = 0 WHERE Sku = N'MLK-001';
    INSERT INTO @r VALUES (5, N'MinStock = 0', N'принят');
END TRY BEGIN CATCH INSERT INTO @r VALUES (5, N'MinStock = 0', N'отклонен'); END CATCH;
SELECT N, CaseName, Result FROM @r ORDER BY N;'''

m.problem('min-stock', 'Новый столбец в таблице', 2,
    'Складу нужен минимальный остаток для каждого товара. Добавь в `Products` столбец `MinStock`: целое, обязательное, '
    'по умолчанию 10 (и у уже существующих товаров тоже 10), не может быть отрицательным.',
    '''ALTER TABLE Products
ADD MinStock INT NOT NULL CONSTRAINT DF_Products_MinStock DEFAULT 10;
GO

ALTER TABLE Products
ADD CONSTRAINT CK_Products_MinStock CHECK (MinStock >= 0);''',
    '''ALTER TABLE Products
ADD MinStock INT NULL;''',
    alt='''ALTER TABLE Products ADD MinStock INT NOT NULL DEFAULT (10) CHECK (MinStock >= 0);''',
    tests=((BASE, None, MINSTOCK_CHECK),),
    hints=['`ALTER TABLE Products ADD MinStock INT NOT NULL DEFAULT 10`: для обязательного столбца в непустой таблице нужен `DEFAULT`.',
           'Проверку добавь отдельной командой `ALTER TABLE ... ADD CONSTRAINT ... CHECK (...)` или прямо в объявлении столбца.',
           'Если вторая команда ссылается на только что добавленный столбец, раздели их строкой `GO`: SQL Server разбирает весь пакет до выполнения.'])
