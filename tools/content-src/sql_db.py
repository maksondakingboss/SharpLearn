"""Учебная база склада для раздела SQL: схема (T-SQL), данные и описание таблиц. Пишет Sql/database.json."""
import json, os, random
from datetime import date, timedelta

R = random.Random(2026)

# (таблица, описание, [(столбец, тип, описание)])
TABLES = [
    ('Categories', 'Категории товаров, могут быть вложенными', [
        ('Id', 'INT', 'первичный ключ'), ('Name', 'NVARCHAR(50)', 'название, уникальное'),
        ('ParentId', 'INT NULL', 'родительская категория (Categories.Id) или NULL')]),
    ('Suppliers', 'Поставщики', [
        ('Id', 'INT', 'первичный ключ'), ('Name', 'NVARCHAR(100)', 'название'), ('City', 'NVARCHAR(50)', 'город'),
        ('Phone', 'NVARCHAR(20) NULL', 'телефон, может отсутствовать'), ('Rating', 'TINYINT NULL', 'оценка 1-5 или NULL')]),
    ('Products', 'Товары', [
        ('Id', 'INT', 'первичный ключ'), ('Sku', 'NVARCHAR(20)', 'артикул, уникальный'), ('Name', 'NVARCHAR(100)', 'название'),
        ('CategoryId', 'INT', 'категория (Categories.Id)'), ('SupplierId', 'INT NULL', 'поставщик (Suppliers.Id) или NULL'),
        ('Price', 'DECIMAL(10,2)', 'цена за штуку, грн'), ('WeightKg', 'DECIMAL(8,3) NULL', 'вес одной штуки'),
        ('IsActive', 'BIT', '1 продается, 0 снят с продажи'), ('CreatedAt', 'DATE', 'дата добавления')]),
    ('Warehouses', 'Склады', [
        ('Id', 'INT', 'первичный ключ'), ('Name', 'NVARCHAR(50)', 'название'), ('City', 'NVARCHAR(50)', 'город')]),
    ('Stock', 'Остатки: сколько штук товара лежит на складе', [
        ('WarehouseId', 'INT', 'склад (Warehouses.Id)'), ('ProductId', 'INT', 'товар (Products.Id)'),
        ('Quantity', 'INT', 'количество, не меньше 0')]),
    ('Customers', 'Клиенты', [
        ('Id', 'INT', 'первичный ключ'), ('Name', 'NVARCHAR(100)', 'имя'), ('Email', 'NVARCHAR(100) NULL', 'почта или NULL'),
        ('City', 'NVARCHAR(50) NULL', 'город или NULL'), ('RegisteredAt', 'DATE', 'дата регистрации')]),
    ('Orders', 'Заказы', [
        ('Id', 'INT', 'первичный ключ'), ('CustomerId', 'INT', 'клиент (Customers.Id)'), ('WarehouseId', 'INT', 'склад отгрузки'),
        ('OrderDate', 'DATE', 'дата заказа'), ('Status', 'NVARCHAR(20)', "new, paid, shipped или cancelled")]),
    ('OrderItems', 'Строки заказов', [
        ('OrderId', 'INT', 'заказ (Orders.Id)'), ('ProductId', 'INT', 'товар (Products.Id)'),
        ('Quantity', 'INT', 'количество, больше 0'), ('UnitPrice', 'DECIMAL(10,2)', 'цена за штуку на момент заказа')]),
    ('StockMovements', 'Журнал движения товара (заполняется в задачах про триггеры и процедуры)', [
        ('Id', 'INT', 'первичный ключ'), ('WarehouseId', 'INT', 'склад'), ('ProductId', 'INT', 'товар'),
        ('Delta', 'INT', 'изменение остатка: + приход, - расход'), ('Reason', 'NVARCHAR(30)', 'причина'),
        ('MovedAt', 'DATETIME2', 'когда')]),
]

SCHEMA = r'''
CREATE TABLE Categories (
    Id INT IDENTITY(1,1) PRIMARY KEY,
    Name NVARCHAR(50) NOT NULL UNIQUE,
    ParentId INT NULL REFERENCES Categories(Id)
);

CREATE TABLE Suppliers (
    Id INT IDENTITY(1,1) PRIMARY KEY,
    Name NVARCHAR(100) NOT NULL,
    City NVARCHAR(50) NOT NULL,
    Phone NVARCHAR(20) NULL,
    Rating TINYINT NULL CHECK (Rating BETWEEN 1 AND 5)
);

CREATE TABLE Products (
    Id INT IDENTITY(1,1) PRIMARY KEY,
    Sku NVARCHAR(20) NOT NULL UNIQUE,
    Name NVARCHAR(100) NOT NULL,
    CategoryId INT NOT NULL REFERENCES Categories(Id),
    SupplierId INT NULL REFERENCES Suppliers(Id),
    Price DECIMAL(10,2) NOT NULL CHECK (Price >= 0),
    WeightKg DECIMAL(8,3) NULL,
    IsActive BIT NOT NULL DEFAULT 1,
    CreatedAt DATE NOT NULL
);

CREATE TABLE Warehouses (
    Id INT IDENTITY(1,1) PRIMARY KEY,
    Name NVARCHAR(50) NOT NULL,
    City NVARCHAR(50) NOT NULL
);

CREATE TABLE Stock (
    WarehouseId INT NOT NULL REFERENCES Warehouses(Id),
    ProductId INT NOT NULL REFERENCES Products(Id),
    Quantity INT NOT NULL CHECK (Quantity >= 0),
    PRIMARY KEY (WarehouseId, ProductId)
);

CREATE TABLE Customers (
    Id INT IDENTITY(1,1) PRIMARY KEY,
    Name NVARCHAR(100) NOT NULL,
    Email NVARCHAR(100) NULL,
    City NVARCHAR(50) NULL,
    RegisteredAt DATE NOT NULL
);

CREATE TABLE Orders (
    Id INT IDENTITY(1,1) PRIMARY KEY,
    CustomerId INT NOT NULL REFERENCES Customers(Id),
    WarehouseId INT NOT NULL REFERENCES Warehouses(Id),
    OrderDate DATE NOT NULL,
    Status NVARCHAR(20) NOT NULL CHECK (Status IN (N'new', N'paid', N'shipped', N'cancelled'))
);

CREATE TABLE OrderItems (
    OrderId INT NOT NULL REFERENCES Orders(Id),
    ProductId INT NOT NULL REFERENCES Products(Id),
    Quantity INT NOT NULL CHECK (Quantity > 0),
    UnitPrice DECIMAL(10,2) NOT NULL,
    PRIMARY KEY (OrderId, ProductId)
);

CREATE TABLE StockMovements (
    Id INT IDENTITY(1,1) PRIMARY KEY,
    WarehouseId INT NOT NULL,
    ProductId INT NOT NULL,
    Delta INT NOT NULL,
    Reason NVARCHAR(30) NOT NULL,
    MovedAt DATETIME2 NOT NULL DEFAULT SYSDATETIME()
);
'''.strip()


def q(s):
    return 'NULL' if s is None else "N'" + str(s).replace("'", "''") + "'"


def build():
    rows = {}
    # Категории: 4 корневые и 5 вложенных
    cats = [('Продукты', None), ('Напитки', None), ('Бытовая химия', None), ('Инструменты', None),
            ('Молочные', 1), ('Хлеб и выпечка', 1), ('Бакалея', 1), ('Соки', 2), ('Ручной инструмент', 4)]
    rows['Categories'] = cats
    sups = [('Молочный край', 'Киев', '+380441112233', 5), ('Хлебодар', 'Львов', '+380322223344', 4),
            ('ЗерноТрейд', 'Днепр', None, 3), ('Чистый дом', 'Одесса', '+380487776655', 4),
            ('МастерТул', 'Харьков', '+380573334455', None), ('Сады Юга', 'Одесса', None, 2)]
    rows['Suppliers'] = sups
    # (Sku, Name, CategoryId, SupplierId, Price, WeightKg, IsActive)
    prods = [
        ('MLK-001', 'Молоко 2.5%', 5, 1, '42.50', '1.030', 1), ('MLK-002', 'Кефир 1%', 5, 1, '38.90', '1.020', 1),
        ('MLK-003', 'Сыр твердый', 5, 1, '310.00', '0.300', 1), ('MLK-004', 'Сметана 20%', 5, 1, '54.00', '0.400', 1),
        ('MLK-005', 'Йогурт клубничный', 5, None, '29.90', '0.250', 0),
        ('BRD-001', 'Хлеб белый', 6, 2, '24.00', '0.500', 1), ('BRD-002', 'Батон нарезной', 6, 2, '27.50', '0.400', 1),
        ('BRD-003', 'Круассан', 6, 2, '35.00', '0.080', 1),
        ('GRC-001', 'Гречка', 7, 3, '64.00', '1.000', 1), ('GRC-002', 'Рис длиннозерный', 7, 3, '72.00', '1.000', 1),
        ('GRC-003', 'Мука пшеничная', 7, 3, '31.00', '2.000', 1), ('GRC-004', 'Сахар', 7, 3, '36.50', '1.000', 1),
        ('GRC-005', 'Соль', 7, None, '12.00', '1.000', 1), ('GRC-006', 'Макароны', 7, 3, '45.00', '0.500', 0),
        ('JUC-001', 'Сок яблочный', 8, 6, '58.00', '1.050', 1), ('JUC-002', 'Сок апельсиновый', 8, 6, '76.00', '1.050', 1),
        ('JUC-003', 'Нектар персиковый', 8, 6, '49.50', '1.050', 1),
        ('DRK-001', 'Вода минеральная', 2, None, '18.00', '1.500', 1), ('DRK-002', 'Чай черный', 2, 3, '89.00', '0.100', 1),
        ('DRK-003', 'Кофе молотый', 2, None, '215.00', '0.250', 1),
        ('CHM-001', 'Средство для посуды', 3, 4, '67.00', '0.500', 1), ('CHM-002', 'Стиральный порошок', 3, 4, '189.00', '3.000', 1),
        ('CHM-003', 'Мыло хозяйственное', 3, 4, '22.00', '0.200', 1), ('CHM-004', 'Отбеливатель', 3, None, '41.00', '1.000', 0),
        ('TLS-001', 'Молоток', 9, 5, '245.00', '0.600', 1), ('TLS-002', 'Отвертка крестовая', 9, 5, '98.00', '0.150', 1),
        ('TLS-003', 'Рулетка 5 м', 9, 5, '159.00', '0.200', 1), ('TLS-004', 'Плоскогубцы', 9, 5, '187.00', '0.300', 1),
        ('TLS-005', 'Дрель', 4, 5, '1890.00', '1.800', 1), ('TLS-006', 'Набор бит', 4, None, '310.00', None, 1),
    ]
    base = date(2025, 1, 10)
    rows['Products'] = [p + ((base + timedelta(days=R.randint(0, 400))).isoformat(),) for p in prods]
    whs = [('Центральный', 'Киев'), ('Западный', 'Львов'), ('Южный', 'Одесса')]
    rows['Warehouses'] = whs
    stock = []
    for pid in range(1, len(prods) + 1):
        for wid in (1, 2, 3):
            if wid == 1 or R.random() < 0.6:
                qty = 0 if R.random() < 0.08 else R.randint(1, 150)
                stock.append((wid, pid, qty))
    rows['Stock'] = stock
    names = ['Иван Петренко', 'Ольга Коваль', 'Андрей Шевчук', 'Марина Бондаренко', 'Сергей Ткаченко', 'Анна Кравец',
             'Дмитрий Олейник', 'Наталья Мельник', 'Павел Лысенко', 'Ирина Савченко', 'Олег Руденко', 'Юлия Марченко',
             'Виктор Гончар', 'Елена Пономаренко', 'Максим Захарченко']
    cities = ['Киев', 'Львов', 'Одесса', 'Днепр', 'Харьков', None]
    custs = []
    for i, n in enumerate(names):
        email = None if i in (4, 9, 13) else f'client{i + 1}@mail.ua'
        custs.append((n, email, cities[i % len(cities)], (date(2024, 6, 1) + timedelta(days=R.randint(0, 500))).isoformat()))
    rows['Customers'] = custs
    orders, items = [], []
    statuses = ['new', 'paid', 'shipped', 'shipped', 'shipped', 'cancelled']
    for oid in range(1, 41):
        cid = R.randint(1, len(custs) - 2)          # последние два клиента без заказов
        d = date(2025, 9, 1) + timedelta(days=R.randint(0, 120))
        orders.append((cid, R.choice([1, 1, 2, 3]), d.isoformat(), R.choice(statuses)))
        for pid in R.sample(range(1, len(prods) + 1), R.randint(1, 4)):
            price = prods[pid - 1][4]
            items.append((oid, pid, R.randint(1, 6), price))
    rows['Orders'] = orders
    rows['OrderItems'] = items

    cols = {
        'Categories': ['Name', 'ParentId'], 'Suppliers': ['Name', 'City', 'Phone', 'Rating'],
        'Products': ['Sku', 'Name', 'CategoryId', 'SupplierId', 'Price', 'WeightKg', 'IsActive', 'CreatedAt'],
        'Warehouses': ['Name', 'City'], 'Stock': ['WarehouseId', 'ProductId', 'Quantity'],
        'Customers': ['Name', 'Email', 'City', 'RegisteredAt'], 'Orders': ['CustomerId', 'WarehouseId', 'OrderDate', 'Status'],
        'OrderItems': ['OrderId', 'ProductId', 'Quantity', 'UnitPrice'],
    }

    def lit(v):
        if v is None: return 'NULL'
        if isinstance(v, int): return str(v)
        if isinstance(v, str) and v.replace('.', '', 1).isdigit() and '.' in v: return v
        return q(v)

    seed = []
    for t in ['Categories', 'Suppliers', 'Products', 'Warehouses', 'Stock', 'Customers', 'Orders', 'OrderItems']:
        vals = ',\n'.join('(' + ', '.join(lit(v) for v in r) + ')' for r in rows[t])
        seed.append(f'INSERT INTO {t} ({", ".join(cols[t])}) VALUES\n{vals};')
    return '\n\n'.join(seed), rows


DIAGRAM = r'''
Учебная база это склад интернет-магазина. Связи между таблицами:

```text
Categories (Id) <── Products.CategoryId          Categories.ParentId ──> Categories.Id
Suppliers  (Id) <── Products.SupplierId (может быть NULL)
Products   (Id) <── Stock.ProductId ──> Warehouses (Id)        остаток товара на складе
Customers  (Id) <── Orders.CustomerId
Warehouses (Id) <── Orders.WarehouseId
Orders     (Id) <── OrderItems.OrderId ──> Products (Id)       строки заказа
```

Каждый запуск запроса и каждый тест получают **свежую копию** базы: можно смело делать `INSERT`, `DELETE` и даже `DROP TABLE`,
на следующий запуск ничего не повлияет.
'''.strip()


SEED, ROWS = build()


def main():
    seed, rows = SEED, ROWS
    out = dict(schema=SCHEMA, seed=seed, diagram=DIAGRAM, tables=[
        dict(name=t, note=note, columns=[dict(name=c, type=ty, note=n) for c, ty, n in cs]) for t, note, cs in TABLES])
    path = os.path.join(os.path.dirname(__file__), '..', '..', 'Sql', 'database.json')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(out, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('database.json:', {k: len(v) for k, v in rows.items()})
    return rows


if __name__ == '__main__':
    main()
