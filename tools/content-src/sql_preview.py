"""Предпросмотр запросов на SQLite с теми же данными (только для переносимого SQL, не T-SQL)."""
import sqlite3
from sql_db import ROWS, TABLES

COLS = {'Categories': ['Name', 'ParentId'], 'Suppliers': ['Name', 'City', 'Phone', 'Rating'],
        'Products': ['Sku', 'Name', 'CategoryId', 'SupplierId', 'Price', 'WeightKg', 'IsActive', 'CreatedAt'],
        'Warehouses': ['Name', 'City'], 'Stock': ['WarehouseId', 'ProductId', 'Quantity'],
        'Customers': ['Name', 'Email', 'City', 'RegisteredAt'], 'Orders': ['CustomerId', 'WarehouseId', 'OrderDate', 'Status'],
        'OrderItems': ['OrderId', 'ProductId', 'Quantity', 'UnitPrice']}

def connect():
    c = sqlite3.connect(':memory:')
    for t, _, cols in TABLES:
        c.execute(f'CREATE TABLE {t} (' + ', '.join(n for n, _, _ in cols) + ')')
    for t, rows in ROWS.items():
        cols = COLS[t]
        has_id = t not in ('Stock', 'OrderItems')
        for i, r in enumerate(rows, 1):
            vals = [float(v) if isinstance(v, str) and v.replace('.', '', 1).isdigit() and '.' in v else v for v in r]
            if has_id: c.execute(f'INSERT INTO {t} (Id, {", ".join(cols)}) VALUES ({", ".join("?" * (len(cols) + 1))})', [i] + vals)
            else: c.execute(f'INSERT INTO {t} ({", ".join(cols)}) VALUES ({", ".join("?" * len(cols))})', vals)
    return c

def show(sql, n=12):
    c = connect()
    cur = c.execute(sql)
    rows = cur.fetchall()
    print([d[0] for d in cur.description], len(rows), 'строк')
    for r in rows[:n]: print('  ', r)
