from sqlfw import *
from s01_03 import PG

ADO = 'https://learn.microsoft.com/ru-ru/sql/connect/ado-net'
EF = 'https://learn.microsoft.com/ru-ru/ef/core'
MT_ADO = 'https://metanit.com/sharp/adonetcore'
MT_EF = 'https://metanit.com/sharp/efcore'

DATA_NOTE = ('Решение проверяется юнит-тестами на **свежей копии учебной базы**. Строку подключения тесты передают '
             'параметром `connectionString`, код тестов открыт под условием.')

# Помощник для тестов: прямой доступ к копии базы, чтобы подготовить данные и проверить результат
TESTDB = r'''
static class TestDb
{
    public static string Cs => Environment.GetEnvironmentVariable("SL_DB");

    public static object Scalar(string sql)
    {
        using var conn = new SqlConnection(Cs);
        conn.Open();
        using var cmd = new SqlCommand(sql, conn);
        var r = cmd.ExecuteScalar();
        return r is DBNull ? null : r;
    }

    public static void Exec(string sql)
    {
        using var conn = new SqlConnection(Cs);
        conn.Open();
        using var cmd = new SqlCommand(sql, conn);
        cmd.ExecuteNonQuery();
    }

    public static int Int(string sql) => Convert.ToInt32(Scalar(sql));
}
'''

def tests(body):
    return 'using Microsoft.Data.SqlClient;\n\n' + body.strip() + '\n' + TESTDB


# =====================================================================
m = SqlModule(10, 'adonet', 'ADO.NET: SQL из C#', 'SqlConnection, SqlCommand, SqlDataReader, параметры, транзакции, async')

m.lesson('l1', 'Подключение и чтение данных', r'''
До сих пор запросы ты запускал руками. Настоящее приложение (сайт склада, бот, Web API) отправляет их само:
открывает соединение с сервером, передает текст запроса и получает строки. В .NET базовый способ это **ADO.NET**,
а для SQL Server его реализует библиотека **Microsoft.Data.SqlClient**. EF Core, который будет дальше, работает
поверх того же ADO.NET, поэтому основу стоит понять.

## Три главных класса

| Класс | Что делает | Аналогия |
|---|---|---|
| `SqlConnection` | соединение с базой | телефонный звонок на склад |
| `SqlCommand` | один запрос (текст плюс параметры) | то, что ты говоришь в трубку |
| `SqlDataReader` | поток строк результата, по одной | ответ, который ты записываешь построчно |

```csharp
using Microsoft.Data.SqlClient;

string cs = Environment.GetEnvironmentVariable("SL_DB");   // строка подключения

using var conn = new SqlConnection(cs);
conn.Open();

using var cmd = new SqlCommand("SELECT Sku, Name, Price FROM Products WHERE IsActive = 1 ORDER BY Price", conn);
using var reader = cmd.ExecuteReader();
while (reader.Read())                       // false, когда строки кончились
{
    string sku = reader.GetString(0);       // по номеру столбца
    string name = reader.GetString(reader.GetOrdinal("Name"));   // или по имени
    decimal price = reader.GetDecimal(2);
    Console.WriteLine($"{sku} {name} {price}");
}
```

## Строка подключения

Это настройки в одной строке: `Server=(localdb)\MSSQLLocalDB;Database=Warehouse;Integrated Security=True;TrustServerCertificate=True`.
В SharpLearn она приходит в переменной окружения `SL_DB` и указывает на свежую копию учебной базы. В реальном проекте
ее хранят в `appsettings.json` или секретах, но **никогда** не пишут в коде с паролем внутри.

## using обязателен

Соединение это ресурс сервера. `using` закрывает его, даже если случилось исключение. Закрытое соединение
возвращается в **пул**, поэтому `Open` в следующий раз почти бесплатный: открывай соединение на каждую операцию
и сразу закрывай, а не держи одно на все приложение.

## Одно значение: ExecuteScalar

```csharp
using var cmd = new SqlCommand("SELECT COUNT(*) FROM Orders", conn);
int count = (int)cmd.ExecuteScalar();          // первый столбец первой строки
```

`COUNT(*)` возвращает `int`, `SUM` по `DECIMAL` вернет `decimal`, а если строк нет, `SUM` даст `NULL`,
который в ADO.NET приходит как `DBNull.Value`, а не `null`.

## NULL при чтении

```csharp
string email = reader.IsDBNull(2) ? null : reader.GetString(2);
```

`GetString` на `NULL` бросит исключение. Проверяй `IsDBNull` для столбцов, которые могут быть пустыми.

## Соответствие типов

| SQL Server | C# | метод |
|---|---|---|
| `INT` | `int` | `GetInt32` |
| `BIGINT` | `long` | `GetInt64` |
| `DECIMAL` | `decimal` | `GetDecimal` |
| `NVARCHAR` | `string` | `GetString` |
| `BIT` | `bool` | `GetBoolean` |
| `DATE`, `DATETIME2` | `DateTime` | `GetDateTime` |
| `TINYINT` | `byte` | `GetByte` |

''' + PG + r''' Для PostgreSQL все то же самое с библиотекой **Npgsql**: `NpgsqlConnection`, `NpgsqlCommand`,
> `NpgsqlDataReader`. Код почти не меняется, потому что все провайдеры реализуют общие классы `DbConnection`, `DbCommand`.

> **Частая ошибка новичка.** Забыть `using` у соединения. Пока сборщик мусора до него не добрался, соединение занято,
> пул быстро заканчивается, и приложение начинает падать с таймаутом.

## Проверь себя

Что вернет `ExecuteScalar` для запроса `SELECT SUM(Quantity) FROM Stock WHERE ProductId = -1`?

<details><summary>Ответ</summary>

`DBNull.Value`: `SUM` по пустому набору дает `NULL`. Приведение `(int)` здесь упадет, сначала проверь `is DBNull`
(или пиши в SQL `ISNULL(SUM(...), 0)`).

</details>
''', links=[('Microsoft Learn: Microsoft.Data.SqlClient', f'{ADO}/sql/'),
            ('Microsoft Learn: получение данных с помощью DataReader', 'https://learn.microsoft.com/ru-ru/dotnet/framework/data/adonet/retrieving-data-using-a-datareader'),
            ('METANIT: ADO.NET', f'{MT_ADO}/')],
    lang='csharp',
    starter=r'''using Microsoft.Data.SqlClient;

string cs = Environment.GetEnvironmentVariable("SL_DB");

using var conn = new SqlConnection(cs);
conn.Open();

using (var cmd = new SqlCommand("SELECT COUNT(*) FROM Products", conn))
    Console.WriteLine($"Товаров в базе: {(int)cmd.ExecuteScalar()}");

using var top = new SqlCommand("SELECT TOP 5 Sku, Name, Price FROM Products ORDER BY Price DESC", conn);
using var reader = top.ExecuteReader();
while (reader.Read())
    Console.WriteLine($"{reader.GetString(0),-8} {reader.GetString(1),-22} {reader.GetDecimal(2),8}");
''')

m.lesson('l2', 'Параметры, изменения, транзакции, async', r'''
Пользователь ищет товар по названию. Первое, что приходит в голову, склеить запрос из строки:

```csharp
// НИКОГДА ТАК НЕ ДЕЛАЙ
var sql = "SELECT Sku FROM Products WHERE Name LIKE N'%" + text + "%'";
```

Если пользователь введет `' OR 1=1 --`, запрос превратится в `... LIKE N'%' OR 1=1 --%'`: условие всегда истинно,
остальное закомментировано. Это **SQL-инъекция**, одна из самых частых уязвимостей в мире. Вместо `OR 1=1`
можно дописать `; DROP TABLE Orders`.

## Параметры

```csharp
using var cmd = new SqlCommand("SELECT Sku FROM Products WHERE Name LIKE @pattern", conn);
cmd.Parameters.Add("@pattern", SqlDbType.NVarChar, 100).Value = "%" + text + "%";
```

Значение параметра уходит на сервер **отдельно** от текста запроса и никогда не выполняется как код. Заодно
не надо думать о кавычках (`O'Brien`), формате дат и десятичной точке. Правило: **любое значение извне только параметром**.

`cmd.Parameters.AddWithValue("@p", value)` короче, но тип угадывается по значению C#: для `string` это `nvarchar(длина строки)`.
Явный тип (`Add` с `SqlDbType`) надежнее.

`null` в параметр передавать нельзя, нужен `DBNull.Value`:

```csharp
cmd.Parameters.Add("@phone", SqlDbType.NVarChar, 20).Value = (object)phone ?? DBNull.Value;
```

## Изменение данных: ExecuteNonQuery

```csharp
using var cmd = new SqlCommand("UPDATE Products SET Price = Price * 1.1 WHERE CategoryId = @cat", conn);
cmd.Parameters.Add("@cat", SqlDbType.Int).Value = 5;
int changed = cmd.ExecuteNonQuery();      // сколько строк изменено
```

Получить номер новой строки удобно через `OUTPUT`:

```csharp
using var cmd = new SqlCommand(
    "INSERT INTO Warehouses (Name, City) OUTPUT INSERTED.Id VALUES (@name, @city)", conn);
cmd.Parameters.Add("@name", SqlDbType.NVarChar, 50).Value = "Северный";
cmd.Parameters.Add("@city", SqlDbType.NVarChar, 50).Value = "Харьков";
int id = (int)cmd.ExecuteScalar();
```

## Транзакция из C#

```csharp
using var conn = new SqlConnection(cs);
conn.Open();
using var tx = conn.BeginTransaction();
try
{
    using var a = new SqlCommand("UPDATE ... списание ...", conn, tx);   // команда в транзакции
    a.ExecuteNonQuery();
    using var b = new SqlCommand("UPDATE ... приход ...", conn, tx);
    b.ExecuteNonQuery();
    tx.Commit();
}
catch
{
    tx.Rollback();
    throw;          // или вернуть false
}
```

Каждой команде внутри транзакции нужно передать `tx`, иначе SqlClient бросит исключение. Если не вызвать `Commit`,
`using` откатит транзакцию сам.

## async

В Web API поток, который ждет ответа базы, мог бы обслуживать других пользователей. Поэтому там используют
асинхронные версии: `OpenAsync`, `ExecuteReaderAsync`, `ReadAsync`, `ExecuteScalarAsync`, `ExecuteNonQueryAsync`.

```csharp
await using var conn = new SqlConnection(cs);
await conn.OpenAsync();
await using var cmd = new SqlCommand("SELECT Name FROM Warehouses", conn);
await using var reader = await cmd.ExecuteReaderAsync();
while (await reader.ReadAsync())
    Console.WriteLine(reader.GetString(0));
```

> **Частая ошибка новичка.** Защищаться от инъекций "экранированием" кавычек вручную (`text.Replace("'", "''")`).
> Это ломается на краевых случаях и забывается в одном месте из ста. Параметры решают проблему целиком.

## Проверь себя

Почему запрос с параметром безопасен, даже если в параметре `'; DROP TABLE Orders; --`?

<details><summary>Ответ</summary>

Текст запроса и значения параметров передаются на сервер раздельно. Сервер сначала разбирает запрос, а значение
подставляет уже как данные (строку для сравнения), и выполнить его как SQL невозможно.

</details>
''', links=[('Microsoft Learn: параметры команд', 'https://learn.microsoft.com/ru-ru/dotnet/framework/data/adonet/configuring-parameters-and-parameter-data-types'),
            ('Microsoft Learn: локальные транзакции', 'https://learn.microsoft.com/ru-ru/dotnet/framework/data/adonet/local-transactions'),
            ('OWASP: SQL Injection', 'https://owasp.org/www-community/attacks/SQL_Injection')],
    lang='csharp',
    starter=r'''using System.Data;
using Microsoft.Data.SqlClient;

string cs = Environment.GetEnvironmentVariable("SL_DB");
string text = "' OR 1=1 --";        // "хитрый" ввод пользователя

using var conn = new SqlConnection(cs);
conn.Open();

// 1) Склейка строк: инъекция срабатывает
var bad = new SqlCommand("SELECT COUNT(*) FROM Products WHERE Name LIKE N'%" + text + "%'", conn);
Console.WriteLine($"Склейка: найдено {bad.ExecuteScalar()}");

// 2) Параметр: ввод остается просто текстом
var good = new SqlCommand("SELECT COUNT(*) FROM Products WHERE Name LIKE @p", conn);
good.Parameters.Add("@p", SqlDbType.NVarChar, 100).Value = "%" + text + "%";
Console.WriteLine($"Параметр: найдено {good.ExecuteScalar()}");
''')

# ---------------------------------------------------------------- задачи s10
m.csproblem('count-active', 'Сколько товаров в продаже', 1,
    'Реализуй метод `ProductStats.CountActive(connectionString)`: число товаров в продаже (`IsActive = 1`). '
    'Используй `SqlConnection`, `SqlCommand` и `ExecuteScalar`.\n\n' + DATA_NOTE,
    tests(r'''
public class CountActiveTests
{
    [Fact]
    public void Counts_active_products()
    {
        Assert.Equal(27, ProductStats.CountActive(TestDb.Cs));
    }

    [Fact]
    public void New_active_product_is_counted_inactive_is_not()
    {
        TestDb.Exec("INSERT INTO Products (Sku, Name, CategoryId, Price, IsActive, CreatedAt) VALUES (N'T-A', N'Тест 1', 7, 1, 1, '2026-01-01'), (N'T-B', N'Тест 2', 7, 1, 0, '2026-01-01')");
        Assert.Equal(28, ProductStats.CountActive(TestDb.Cs));
    }
}
'''),
    r'''using Microsoft.Data.SqlClient;

public static class ProductStats
{
    public static int CountActive(string connectionString)
    {
        using var conn = new SqlConnection(connectionString);
        conn.Open();
        using var cmd = new SqlCommand("SELECT COUNT(*) FROM Products WHERE IsActive = 1", conn);
        return (int)cmd.ExecuteScalar();
    }
}''',
    r'''using Microsoft.Data.SqlClient;

public static class ProductStats
{
    public static int CountActive(string connectionString)
    {
        throw new NotImplementedException();
    }
}''',
    alt=r'''using Microsoft.Data.SqlClient;

public static class ProductStats
{
    public static int CountActive(string connectionString)
    {
        using var conn = new SqlConnection(connectionString);
        conn.Open();
        using var cmd = new SqlCommand("SELECT IsActive FROM Products", conn);
        using var reader = cmd.ExecuteReader();
        int count = 0;
        while (reader.Read())
            if (reader.GetBoolean(0)) count++;
        return count;
    }
}''',
    hints=['`using var conn = new SqlConnection(connectionString); conn.Open();`',
           '`COUNT(*)` возвращает `int`: `(int)cmd.ExecuteScalar()`.'])

PRODUCT_RECORD = 'public record Product(string Sku, string Name, decimal Price);'
m.csproblem('cheap-products', 'Недорогие товары', 1,
    'Реализуй `Catalog.Cheaper(connectionString, maxPrice)`: товары в продаже с ценой **не больше** `maxPrice`, '
    'отсортированные по цене, при равной цене по артикулу. Каждую строку верни как `Product(Sku, Name, Price)`. '
    '`maxPrice` передай в запрос параметром.\n\n' + DATA_NOTE,
    tests(r'''
public class CheaperTests
{
    [Fact]
    public void Up_to_30()
    {
        var expected = new List<Product>
        {
            new("GRC-005", "Соль", 12.00m),
            new("DRK-001", "Вода минеральная", 18.00m),
            new("CHM-003", "Мыло хозяйственное", 22.00m),
            new("BRD-001", "Хлеб белый", 24.00m),
            new("BRD-002", "Батон нарезной", 27.50m),
        };
        Assert.Equal(expected, Catalog.Cheaper(TestDb.Cs, 30m));
    }

    [Fact]
    public void Boundary_price_is_included()
    {
        var result = Catalog.Cheaper(TestDb.Cs, 24m);
        Assert.Equal(4, result.Count);
        Assert.Equal("BRD-001", result[3].Sku);
    }

    [Fact]
    public void Nothing_is_that_cheap()
    {
        Assert.Empty(Catalog.Cheaper(TestDb.Cs, 5m));
    }

    [Fact]
    public void Inactive_products_are_skipped()
    {
        Assert.DoesNotContain(Catalog.Cheaper(TestDb.Cs, 100m), p => p.Sku == "MLK-005");
    }
}
'''),
    r'''using System.Data;
using Microsoft.Data.SqlClient;

''' + PRODUCT_RECORD + r'''

public static class Catalog
{
    public static List<Product> Cheaper(string connectionString, decimal maxPrice)
    {
        using var conn = new SqlConnection(connectionString);
        conn.Open();
        using var cmd = new SqlCommand(
            "SELECT Sku, Name, Price FROM Products WHERE IsActive = 1 AND Price <= @max ORDER BY Price, Sku", conn);
        cmd.Parameters.Add("@max", SqlDbType.Decimal).Value = maxPrice;

        var list = new List<Product>();
        using var reader = cmd.ExecuteReader();
        while (reader.Read())
            list.Add(new Product(reader.GetString(0), reader.GetString(1), reader.GetDecimal(2)));
        return list;
    }
}''',
    r'''using System.Data;
using Microsoft.Data.SqlClient;

''' + PRODUCT_RECORD + r'''

public static class Catalog
{
    public static List<Product> Cheaper(string connectionString, decimal maxPrice)
    {
        var list = new List<Product>();
        // открой соединение, выполни запрос с параметром @max и прочитай строки
        return list;
    }
}''',
    alt=r'''using Microsoft.Data.SqlClient;

''' + PRODUCT_RECORD + r'''

public static class Catalog
{
    public static List<Product> Cheaper(string connectionString, decimal maxPrice)
    {
        using var conn = new SqlConnection(connectionString);
        conn.Open();
        using var cmd = conn.CreateCommand();
        cmd.CommandText = "SELECT Sku, Name, Price FROM Products WHERE IsActive = 1 AND Price <= @max";
        cmd.Parameters.AddWithValue("@max", maxPrice);
        var list = new List<Product>();
        using (var r = cmd.ExecuteReader())
            while (r.Read())
                list.Add(new Product((string)r["Sku"], (string)r["Name"], (decimal)r["Price"]));
        return list.OrderBy(p => p.Price).ThenBy(p => p.Sku, StringComparer.Ordinal).ToList();
    }
}''',
    hints=['Параметр: `cmd.Parameters.Add("@max", SqlDbType.Decimal).Value = maxPrice;`',
           'Строки: `while (reader.Read()) list.Add(new Product(reader.GetString(0), reader.GetString(1), reader.GetDecimal(2)));`'])

m.csproblem('search', 'Поиск по названию без инъекций', 2,
    'Реализуй `Search.Skus(connectionString, namePart)`: артикулы товаров (любых, и снятых с продажи), в названии которых '
    'встречается `namePart` (без учета регистра), по возрастанию артикула. Строка приходит от пользователя, поэтому '
    'тесты проверят и "хитрый" ввод: решение со склейкой строк их не пройдет.\n\n' + DATA_NOTE,
    tests(r'''
public class SearchTests
{
    [Fact]
    public void Finds_juices_ignoring_case()
    {
        Assert.Equal(new List<string> { "JUC-001", "JUC-002" }, Search.Skus(TestDb.Cs, "сок"));
    }

    [Fact]
    public void Finds_milk_not_hammer()
    {
        Assert.Equal(new List<string> { "MLK-001" }, Search.Skus(TestDb.Cs, "Молок"));
    }

    [Fact]
    public void Injection_finds_nothing()
    {
        Assert.Empty(Search.Skus(TestDb.Cs, "' OR 1=1 --"));
    }

    [Fact]
    public void Apostrophe_does_not_break_query()
    {
        Assert.Empty(Search.Skus(TestDb.Cs, "д'Артаньян"));
    }
}
'''),
    r'''using System.Data;
using Microsoft.Data.SqlClient;

public static class Search
{
    public static List<string> Skus(string connectionString, string namePart)
    {
        using var conn = new SqlConnection(connectionString);
        conn.Open();
        using var cmd = new SqlCommand("SELECT Sku FROM Products WHERE Name LIKE @pattern ORDER BY Sku", conn);
        cmd.Parameters.Add("@pattern", SqlDbType.NVarChar, 120).Value = "%" + namePart + "%";

        var list = new List<string>();
        using var reader = cmd.ExecuteReader();
        while (reader.Read()) list.Add(reader.GetString(0));
        return list;
    }
}''',
    r'''using System.Data;
using Microsoft.Data.SqlClient;

public static class Search
{
    public static List<string> Skus(string connectionString, string namePart)
    {
        using var conn = new SqlConnection(connectionString);
        conn.Open();
        // Так писать нельзя: исправь на параметр
        using var cmd = new SqlCommand("SELECT Sku FROM Products WHERE Name LIKE N'%" + namePart + "%' ORDER BY Sku", conn);

        var list = new List<string>();
        using var reader = cmd.ExecuteReader();
        while (reader.Read()) list.Add(reader.GetString(0));
        return list;
    }
}''',
    alt=r'''using Microsoft.Data.SqlClient;

public static class Search
{
    public static List<string> Skus(string connectionString, string namePart)
    {
        using var conn = new SqlConnection(connectionString);
        conn.Open();
        using var cmd = new SqlCommand("SELECT Sku FROM Products WHERE CHARINDEX(@part, Name) > 0 ORDER BY Sku", conn);
        cmd.Parameters.AddWithValue("@part", namePart);
        var list = new List<string>();
        using var reader = cmd.ExecuteReader();
        while (reader.Read()) list.Add(reader.GetString(reader.GetOrdinal("Sku")));
        return list;
    }
}''',
    hints=['В тексте запроса оставь только `LIKE @pattern`, а проценты добавь к значению: `"%" + namePart + "%"`.',
           'Регистр учитывать не надо: учебная база сравнивает строки без учета регистра (collation `..._CI_...`).'])

m.csproblem('add-supplier', 'Новый поставщик', 2,
    'Реализуй `Suppliers.Add(connectionString, name, city, phone)`: вставляет поставщика в таблицу `Suppliers` '
    '(рейтинг не задается) и возвращает его `Id`. Телефон может быть `null`: тогда в базе должен оказаться `NULL`. '
    'Все значения передай параметрами.\n\n' + DATA_NOTE,
    tests(r'''
public class AddSupplierTests
{
    [Fact]
    public void Returns_new_id_and_saves_row()
    {
        int id = Suppliers.Add(TestDb.Cs, "Северный опт", "Харьков", "+380571112233");
        Assert.True(id > 6, "Id нового поставщика должен быть больше 6");
        Assert.Equal("Северный опт", TestDb.Scalar($"SELECT Name FROM Suppliers WHERE Id = {id}"));
        Assert.Equal("Харьков", TestDb.Scalar($"SELECT City FROM Suppliers WHERE Id = {id}"));
        Assert.Equal("+380571112233", TestDb.Scalar($"SELECT Phone FROM Suppliers WHERE Id = {id}"));
    }

    [Fact]
    public void Null_phone_becomes_NULL()
    {
        int id = Suppliers.Add(TestDb.Cs, "Без телефона", "Киев", null);
        Assert.Equal(1, TestDb.Int($"SELECT COUNT(*) FROM Suppliers WHERE Id = {id} AND Phone IS NULL"));
    }

    [Fact]
    public void Apostrophe_in_name_is_saved_as_is()
    {
        int id = Suppliers.Add(TestDb.Cs, "O'Brien Tools", "Одеса", null);
        Assert.Equal("O'Brien Tools", TestDb.Scalar($"SELECT Name FROM Suppliers WHERE Id = {id}"));
    }

    [Fact]
    public void Each_call_gets_its_own_id()
    {
        int a = Suppliers.Add(TestDb.Cs, "Первый", "Киев", null);
        int b = Suppliers.Add(TestDb.Cs, "Второй", "Киев", null);
        Assert.NotEqual(a, b);
    }
}
'''),
    r'''using System.Data;
using Microsoft.Data.SqlClient;

public static class Suppliers
{
    public static int Add(string connectionString, string name, string city, string phone)
    {
        using var conn = new SqlConnection(connectionString);
        conn.Open();
        using var cmd = new SqlCommand(
            "INSERT INTO Suppliers (Name, City, Phone) OUTPUT INSERTED.Id VALUES (@name, @city, @phone)", conn);
        cmd.Parameters.Add("@name", SqlDbType.NVarChar, 100).Value = name;
        cmd.Parameters.Add("@city", SqlDbType.NVarChar, 50).Value = city;
        cmd.Parameters.Add("@phone", SqlDbType.NVarChar, 20).Value = (object)phone ?? DBNull.Value;
        return (int)cmd.ExecuteScalar();
    }
}''',
    r'''using System.Data;
using Microsoft.Data.SqlClient;

public static class Suppliers
{
    public static int Add(string connectionString, string name, string city, string phone)
    {
        throw new NotImplementedException();
    }
}''',
    alt=r'''using Microsoft.Data.SqlClient;

public static class Suppliers
{
    public static int Add(string connectionString, string name, string city, string phone)
    {
        using var conn = new SqlConnection(connectionString);
        conn.Open();
        using var cmd = new SqlCommand("INSERT INTO Suppliers (Name, City, Phone) VALUES (@n, @c, @p); SELECT CAST(SCOPE_IDENTITY() AS INT);", conn);
        cmd.Parameters.AddWithValue("@n", name);
        cmd.Parameters.AddWithValue("@c", city);
        cmd.Parameters.AddWithValue("@p", phone == null ? DBNull.Value : phone);
        return Convert.ToInt32(cmd.ExecuteScalar());
    }
}''',
    hints=['Номер новой строки: `INSERT ... OUTPUT INSERTED.Id VALUES (...)` и `ExecuteScalar`.',
           '`null` в параметр не передается: `(object)phone ?? DBNull.Value`.'])

m.csproblem('transfer', 'Перемещение товара: транзакция из C#', 3,
    'Реализуй `Warehouse.Transfer(connectionString, fromWarehouse, toWarehouse, productId, qty)`: перемещает `qty` штук товара '
    'между складами и возвращает `true`. Требования:\n\n'
    '* списание и приход в **одной транзакции** (`SqlTransaction`);\n'
    '* если на складе-источнике меньше `qty`, ничего не меняется, метод возвращает `false`;\n'
    '* если на складе-получателе нет строки остатка, она создается;\n'
    '* если операция не удалась по любой другой причине (например, склада-получателя не существует), '
    'транзакция откатывается и метод возвращает `false`.\n\n' + DATA_NOTE,
    tests(r'''
public class TransferTests
{
    static int Qty(int w, int p) => TestDb.Int($"SELECT ISNULL((SELECT Quantity FROM Stock WHERE WarehouseId = {w} AND ProductId = {p}), -1)");

    [Fact]
    public void Moves_to_new_row()
    {
        TestDb.Exec("UPDATE Stock SET Quantity = 50 WHERE WarehouseId = 1 AND ProductId = 1; DELETE FROM Stock WHERE WarehouseId = 2 AND ProductId = 1;");
        Assert.True(Warehouse.Transfer(TestDb.Cs, 1, 2, 1, 10));
        Assert.Equal(40, Qty(1, 1));
        Assert.Equal(10, Qty(2, 1));
    }

    [Fact]
    public void Adds_to_existing_row()
    {
        TestDb.Exec("UPDATE Stock SET Quantity = 30 WHERE WarehouseId = 1 AND ProductId = 3; DELETE FROM Stock WHERE WarehouseId = 3 AND ProductId = 3; INSERT INTO Stock (WarehouseId, ProductId, Quantity) VALUES (3, 3, 7);");
        Assert.True(Warehouse.Transfer(TestDb.Cs, 1, 3, 3, 5));
        Assert.Equal(25, Qty(1, 3));
        Assert.Equal(12, Qty(3, 3));
    }

    [Fact]
    public void Not_enough_changes_nothing()
    {
        TestDb.Exec("UPDATE Stock SET Quantity = 5 WHERE WarehouseId = 1 AND ProductId = 2; DELETE FROM Stock WHERE WarehouseId = 2 AND ProductId = 2;");
        Assert.False(Warehouse.Transfer(TestDb.Cs, 1, 2, 2, 10));
        Assert.Equal(5, Qty(1, 2));
        Assert.Equal(-1, Qty(2, 2));
    }

    [Fact]
    public void Failure_rolls_back_write_off()
    {
        TestDb.Exec("UPDATE Stock SET Quantity = 20 WHERE WarehouseId = 1 AND ProductId = 4;");
        Assert.False(Warehouse.Transfer(TestDb.Cs, 1, 99, 4, 5));
        Assert.Equal(20, Qty(1, 4));
    }
}
'''),
    r'''using System.Data;
using Microsoft.Data.SqlClient;

public static class Warehouse
{
    public static bool Transfer(string connectionString, int fromWarehouse, int toWarehouse, int productId, int qty)
    {
        using var conn = new SqlConnection(connectionString);
        conn.Open();
        using var tx = conn.BeginTransaction();
        try
        {
            using var take = new SqlCommand(
                "UPDATE Stock SET Quantity = Quantity - @qty WHERE WarehouseId = @from AND ProductId = @product AND Quantity >= @qty",
                conn, tx);
            take.Parameters.Add("@qty", SqlDbType.Int).Value = qty;
            take.Parameters.Add("@from", SqlDbType.Int).Value = fromWarehouse;
            take.Parameters.Add("@product", SqlDbType.Int).Value = productId;
            if (take.ExecuteNonQuery() == 0)
            {
                tx.Rollback();
                return false;
            }

            using var put = new SqlCommand(
                "UPDATE Stock SET Quantity = Quantity + @qty WHERE WarehouseId = @to AND ProductId = @product; " +
                "IF @@ROWCOUNT = 0 INSERT INTO Stock (WarehouseId, ProductId, Quantity) VALUES (@to, @product, @qty);",
                conn, tx);
            put.Parameters.Add("@qty", SqlDbType.Int).Value = qty;
            put.Parameters.Add("@to", SqlDbType.Int).Value = toWarehouse;
            put.Parameters.Add("@product", SqlDbType.Int).Value = productId;
            put.ExecuteNonQuery();

            tx.Commit();
            return true;
        }
        catch (SqlException)
        {
            tx.Rollback();
            return false;
        }
    }
}''',
    r'''using System.Data;
using Microsoft.Data.SqlClient;

public static class Warehouse
{
    public static bool Transfer(string connectionString, int fromWarehouse, int toWarehouse, int productId, int qty)
    {
        using var conn = new SqlConnection(connectionString);
        conn.Open();

        var take = new SqlCommand($"UPDATE Stock SET Quantity = Quantity - {qty} WHERE WarehouseId = {fromWarehouse} AND ProductId = {productId}", conn);
        take.ExecuteNonQuery();
        var put = new SqlCommand($"UPDATE Stock SET Quantity = Quantity + {qty} WHERE WarehouseId = {toWarehouse} AND ProductId = {productId}", conn);
        put.ExecuteNonQuery();
        return true;
    }
}''',
    alt=r'''using Microsoft.Data.SqlClient;

public static class Warehouse
{
    static int Exec(SqlConnection c, SqlTransaction tx, string sql, int from, int to, int product, int qty)
    {
        using var cmd = new SqlCommand(sql, c, tx);
        cmd.Parameters.AddWithValue("@from", from);
        cmd.Parameters.AddWithValue("@to", to);
        cmd.Parameters.AddWithValue("@product", product);
        cmd.Parameters.AddWithValue("@qty", qty);
        return Convert.ToInt32(cmd.ExecuteScalar() ?? 0);
    }

    public static bool Transfer(string connectionString, int fromWarehouse, int toWarehouse, int productId, int qty)
    {
        using var conn = new SqlConnection(connectionString);
        conn.Open();
        using var tx = conn.BeginTransaction(System.Data.IsolationLevel.Serializable);
        try
        {
            int have = Exec(conn, tx, "SELECT ISNULL((SELECT Quantity FROM Stock WITH (UPDLOCK) WHERE WarehouseId = @from AND ProductId = @product), 0)", fromWarehouse, toWarehouse, productId, qty);
            if (have < qty) return false;   // using откатит транзакцию
            Exec(conn, tx, "UPDATE Stock SET Quantity = Quantity - @qty WHERE WarehouseId = @from AND ProductId = @product", fromWarehouse, toWarehouse, productId, qty);
            int exists = Exec(conn, tx, "SELECT COUNT(*) FROM Stock WHERE WarehouseId = @to AND ProductId = @product", fromWarehouse, toWarehouse, productId, qty);
            Exec(conn, tx, exists > 0
                ? "UPDATE Stock SET Quantity = Quantity + @qty WHERE WarehouseId = @to AND ProductId = @product"
                : "INSERT INTO Stock (WarehouseId, ProductId, Quantity) VALUES (@to, @product, @qty)", fromWarehouse, toWarehouse, productId, qty);
            tx.Commit();
            return true;
        }
        catch (Exception)
        {
            return false;
        }
    }
}''',
    hints=['`using var tx = conn.BeginTransaction();` и передавай `tx` третьим аргументом в каждый `new SqlCommand(sql, conn, tx)`.',
           'Списание с условием `AND Quantity >= @qty`: если `ExecuteNonQuery()` вернул 0, товара не хватает.',
           'Ошибку внешнего ключа (склада 99 нет) поймай в `catch (SqlException)`, откати и верни `false`.'])

m.csproblem('revenue-async', 'Выручка по городам: async', 2,
    'Реализуй асинхронный метод `Reports.RevenueByCityAsync(connectionString)`: словарь "город клиента -> сумма его '
    'не отмененных заказов" (количество × цена по строкам заказов). Клиенты без города не учитываются. '
    'Используй асинхронные методы: `OpenAsync`, `ExecuteReaderAsync`, `ReadAsync`.\n\n' + DATA_NOTE,
    tests(r'''
public class RevenueTests
{
    [Fact]
    public async Task Revenue_by_city()
    {
        var d = await Reports.RevenueByCityAsync(TestDb.Cs);
        Assert.Equal(5, d.Count);
        Assert.Equal(17815.90m, d["Киев"]);
        Assert.Equal(2174.00m, d["Львов"]);
        Assert.Equal(5246.80m, d["Одесса"]);
        Assert.Equal(880.20m, d["Днепр"]);
        Assert.Equal(4024.80m, d["Харьков"]);
    }

    [Fact]
    public async Task Cancelled_orders_are_ignored()
    {
        TestDb.Exec("INSERT INTO Orders (CustomerId, WarehouseId, OrderDate, Status) VALUES (1, 1, '2026-01-10', N'cancelled'); INSERT INTO OrderItems (OrderId, ProductId, Quantity, UnitPrice) VALUES (SCOPE_IDENTITY(), 1, 100, 10);");
        var d = await Reports.RevenueByCityAsync(TestDb.Cs);
        Assert.Equal(17815.90m, d["Киев"]);
    }
}
'''),
    r'''using Microsoft.Data.SqlClient;

public static class Reports
{
    public static async Task<Dictionary<string, decimal>> RevenueByCityAsync(string connectionString)
    {
        const string sql = @"
            SELECT c.City, SUM(i.Quantity * i.UnitPrice)
            FROM Orders o
            JOIN Customers c ON c.Id = o.CustomerId
            JOIN OrderItems i ON i.OrderId = o.Id
            WHERE o.Status <> N'cancelled' AND c.City IS NOT NULL
            GROUP BY c.City";

        await using var conn = new SqlConnection(connectionString);
        await conn.OpenAsync();
        await using var cmd = new SqlCommand(sql, conn);
        await using var reader = await cmd.ExecuteReaderAsync();

        var result = new Dictionary<string, decimal>();
        while (await reader.ReadAsync())
            result[reader.GetString(0)] = reader.GetDecimal(1);
        return result;
    }
}''',
    r'''using Microsoft.Data.SqlClient;

public static class Reports
{
    public static async Task<Dictionary<string, decimal>> RevenueByCityAsync(string connectionString)
    {
        var result = new Dictionary<string, decimal>();
        // await conn.OpenAsync(); await cmd.ExecuteReaderAsync(); while (await reader.ReadAsync()) ...
        return result;
    }
}''',
    alt=r'''using Microsoft.Data.SqlClient;

public static class Reports
{
    public static async Task<Dictionary<string, decimal>> RevenueByCityAsync(string connectionString)
    {
        await using var conn = new SqlConnection(connectionString);
        await conn.OpenAsync();
        await using var cmd = new SqlCommand(@"
            SELECT c.City, i.Quantity, i.UnitPrice
            FROM OrderItems i JOIN Orders o ON o.Id = i.OrderId JOIN Customers c ON c.Id = o.CustomerId
            WHERE o.Status IN (N'new', N'paid', N'shipped')", conn);
        await using var r = await cmd.ExecuteReaderAsync();
        var d = new Dictionary<string, decimal>();
        while (await r.ReadAsync())
        {
            if (await r.IsDBNullAsync(0)) continue;
            var city = r.GetString(0);
            d[city] = d.GetValueOrDefault(city) + r.GetInt32(1) * r.GetDecimal(2);
        }
        return d;
    }
}''',
    hints=['Группировку удобнее сделать в SQL: `GROUP BY c.City`, а в C# только сложить строки в словарь.',
           'Клиентов без города отсекает `c.City IS NOT NULL`.'])

# =====================================================================
MODEL = r'''// ---------- Модель учебной базы (не меняй) ----------
public class Category
{
    public int Id { get; set; }
    public string Name { get; set; }
    public int? ParentId { get; set; }
    public List<Product> Products { get; set; } = new();
}

public class Product
{
    public int Id { get; set; }
    public string Sku { get; set; }
    public string Name { get; set; }
    public int CategoryId { get; set; }
    public Category Category { get; set; }
    public int? SupplierId { get; set; }
    public decimal Price { get; set; }
    public decimal? WeightKg { get; set; }
    public bool IsActive { get; set; }
    public DateTime CreatedAt { get; set; }
}

public class StockItem
{
    public int WarehouseId { get; set; }
    public int ProductId { get; set; }
    public Product Product { get; set; }
    public int Quantity { get; set; }
}

public class Customer
{
    public int Id { get; set; }
    public string Name { get; set; }
    public string Email { get; set; }
    public string City { get; set; }
    public DateTime RegisteredAt { get; set; }
    public List<Order> Orders { get; set; } = new();
}

public class Order
{
    public int Id { get; set; }
    public int CustomerId { get; set; }
    public Customer Customer { get; set; }
    public int WarehouseId { get; set; }
    public DateTime OrderDate { get; set; }
    public string Status { get; set; }
    public List<OrderItem> Items { get; set; } = new();
}

public class OrderItem
{
    public int OrderId { get; set; }
    public Order Order { get; set; }
    public int ProductId { get; set; }
    public Product Product { get; set; }
    public int Quantity { get; set; }
    public decimal UnitPrice { get; set; }
}

public class WarehouseDb : DbContext
{
    readonly string _connectionString;
    public WarehouseDb(string connectionString) => _connectionString = connectionString;

    public DbSet<Category> Categories => Set<Category>();
    public DbSet<Product> Products => Set<Product>();
    public DbSet<StockItem> Stock => Set<StockItem>();
    public DbSet<Customer> Customers => Set<Customer>();
    public DbSet<Order> Orders => Set<Order>();
    public DbSet<OrderItem> OrderItems => Set<OrderItem>();

    protected override void OnConfiguring(DbContextOptionsBuilder options) => options.UseSqlServer(_connectionString);

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.Entity<Category>().ToTable("Categories");
        b.Entity<Product>(e =>
        {
            e.ToTable("Products");
            e.Property(p => p.Price).HasColumnType("decimal(10,2)");
            e.Property(p => p.WeightKg).HasColumnType("decimal(8,3)");
            e.Property(p => p.CreatedAt).HasColumnType("date");
        });
        b.Entity<StockItem>(e =>
        {
            e.ToTable("Stock");
            e.HasKey(s => new { s.WarehouseId, s.ProductId });
        });
        b.Entity<Customer>(e =>
        {
            e.ToTable("Customers");
            e.Property(c => c.RegisteredAt).HasColumnType("date");
        });
        b.Entity<Order>(e =>
        {
            e.ToTable("Orders");
            e.Property(o => o.OrderDate).HasColumnType("date");
        });
        b.Entity<OrderItem>(e =>
        {
            e.ToTable("OrderItems");
            e.HasKey(i => new { i.OrderId, i.ProductId });
            e.Property(i => i.UnitPrice).HasColumnType("decimal(10,2)");
        });
    }
}'''

def ef(code):
    """Код решения: using'и, класс ученика и модель базы в конце."""
    return 'using Microsoft.EntityFrameworkCore;\n\n' + code.strip() + '\n\n' + MODEL

EF_NOTE = ('Под твоим классом в заготовке лежит модель учебной базы: сущности и `WarehouseDb : DbContext`. '
           'Не меняй ее. Тесты создают `new WarehouseDb(connectionString)` для свежей копии базы и проверяют результат '
           'прямыми SQL-запросами.')

m = SqlModule(11, 'efcore', 'Entity Framework Core', 'DbContext, модель, LINQ-запросы, Include, изменение данных, транзакции')

m.lesson('l1', 'ORM, DbContext и модель', r'''
В ADO.NET ты сам пишешь SQL и сам раскладываешь столбцы по полям объектов. Для пары запросов это нормально, а для
приложения с сотней таблиц превращается в горы однообразного кода. **ORM** (Object-Relational Mapper) делает эту
работу за тебя: ты работаешь с обычными классами C# и LINQ, а библиотека строит SQL и создает объекты из строк.
В .NET стандартная ORM это **Entity Framework Core** (EF Core). На стажировке в .NET-команде ты встретишь ее почти наверняка.

## Сущности

Сущность это класс, строки таблицы которого становятся объектами:

```csharp
public class Product
{
    public int Id { get; set; }              // Id или ProductId: первичный ключ по соглашению
    public string Sku { get; set; }
    public decimal Price { get; set; }
    public int CategoryId { get; set; }      // внешний ключ
    public Category Category { get; set; }   // навигационное свойство: связанный объект
}

public class Category
{
    public int Id { get; set; }
    public string Name { get; set; }
    public List<Product> Products { get; set; } = new();   // обратная навигация "один ко многим"
}
```

## DbContext

`DbContext` это сеанс работы с базой: он знает модель, держит соединение и следит за изменениями объектов.

```csharp
public class WarehouseDb : DbContext
{
    public DbSet<Product> Products => Set<Product>();       // таблица как коллекция
    public DbSet<Category> Categories => Set<Category>();

    protected override void OnConfiguring(DbContextOptionsBuilder options) =>
        options.UseSqlServer(connectionString);               // провайдер и строка подключения

    protected override void OnModelCreating(ModelBuilder b)   // Fluent API: то, что не видно из классов
    {
        b.Entity<Product>().Property(p => p.Price).HasColumnType("decimal(10,2)");
        b.Entity<StockItem>().HasKey(s => new { s.WarehouseId, s.ProductId });   // составной ключ
    }
}
```

Что EF понимает сам (**соглашения**): ключ `Id`, внешний ключ `CategoryId` к навигации `Category`, имена таблиц по `DbSet`.
Остальное описывают атрибутами (`[Key]`, `[MaxLength(50)]`) или Fluent API, как выше.

## Использование

```csharp
using var db = new WarehouseDb(cs);
var cheap = db.Products.Where(p => p.Price < 30).OrderBy(p => p.Price).ToList();
```

Контекст **короткоживущий**: создал на одну операцию (в Web API на один HTTP-запрос) и освободил.

## Code First и миграции

Здесь база уже есть, и модель описывает ее (**Database First**). В новом проекте обычно наоборот (**Code First**):
пишешь классы, а EF создает таблицы через **миграции**:

```
dotnet ef migrations add Initial     # описать изменения модели
dotnet ef database update            # применить к базе
```

Это пригодится в проекте "Склад" (Web API).

''' + PG + r''' Для PostgreSQL меняется одна строка: `options.UseNpgsql(cs)` из пакета `Npgsql.EntityFrameworkCore.PostgreSQL`.
> Весь остальной код на EF Core остается тем же, в этом одно из главных преимуществ ORM.

> **Частая ошибка новичка.** Один `DbContext` на все приложение (статическое поле). Он копит отслеживаемые объекты,
> не потокобезопасен и со временем начинает возвращать устаревшие данные.

## Проверь себя

Как EF Core поймет, что `Product.CategoryId` это внешний ключ к `Category`?

<details><summary>Ответ</summary>

По соглашению: есть навигационное свойство `Category` и свойство с именем `CategoryId` (имя навигации плюс `Id`).

</details>
''', links=[('Microsoft Learn: EF Core', f'{EF}/'),
            ('Microsoft Learn: создание модели', f'{EF}/modeling/'),
            ('METANIT: Entity Framework Core', f'{MT_EF}/')],
    lang='csharp',
    starter=ef(r'''
string cs = Environment.GetEnvironmentVariable("SL_DB");
using var db = new WarehouseDb(cs);

Console.WriteLine($"Товаров: {db.Products.Count()}");
foreach (var p in db.Products.Where(p => p.Price < 30).OrderBy(p => p.Price))
    Console.WriteLine($"{p.Sku} {p.Name} {p.Price}");
'''))

m.lesson('l2', 'Запросы LINQ и что EF отправляет в базу', r'''
Запрос EF Core пишется на LINQ, но выполняется **не в C#**, а на сервере: EF переводит выражение в SQL.

```csharp
var query = db.Products
    .Where(p => p.IsActive && p.Category.Name == "Бакалея")
    .OrderBy(p => p.Sku)
    .Select(p => p.Sku);

Console.WriteLine(query.ToQueryString());   // посмотреть SQL
List<string> skus = query.ToList();          // только здесь запрос уходит в базу
```

Пока не вызван `ToList`, `First`, `Count`, `foreach` и т.п., это `IQueryable`: описание запроса. Цепочку можно
достраивать условиями, и в базу уйдет один итоговый SQL. Обращение к `p.Category.Name` EF превратит в `JOIN`.

## Связанные данные: Include и проекция

По умолчанию навигационные свойства **не загружаются**: `order.Items` будет пустым списком.

```csharp
var order = db.Orders.Include(o => o.Items).ThenInclude(i => i.Product).First(o => o.Id == 1);
```

Часто лучше **проекция**: выбрать только нужные поля, EF построит один запрос с `JOIN`:

```csharp
var lines = db.OrderItems
    .Where(i => i.OrderId == 1)
    .Select(i => new { i.Product.Name, i.Quantity, Sum = i.Quantity * i.UnitPrice })
    .ToList();
```

## Группировка

```csharp
var stats = db.Products
    .Where(p => p.IsActive)
    .GroupBy(p => p.Category.Name)
    .Select(g => new { Category = g.Key, Count = g.Count(), Avg = g.Average(p => p.Price) })
    .ToList();
```

## Проблема N+1

```csharp
foreach (var o in db.Orders.ToList())                         // 1 запрос
    Console.WriteLine(db.Customers.Find(o.CustomerId).Name);  // + по запросу на каждый заказ
```

40 заказов дадут 41 запрос. Лечится `Include` или проекцией с `o.Customer.Name`: один запрос.

## AsNoTracking

Загруженные объекты EF запоминает, чтобы потом сохранить изменения. Для чтения (отчеты, API на GET) это лишняя работа:

```csharp
var list = db.Products.AsNoTracking().Where(...).ToList();
```

## Что не переводится в SQL

Свой метод C# внутри `Where` EF перевести не может и бросит исключение "could not be translated".
Либо перепиши условие через то, что EF знает (сравнения, `Contains`, `StartsWith`, математика), либо сначала
загрузи данные (`ToList`), а потом фильтруй в памяти, но только если строк мало.

> **Частая ошибка новичка.** `db.Products.ToList().Where(...)`: сначала в память загружается вся таблица, и только потом
> фильтр. На миллионе строк приложение ляжет. Фильтруй до `ToList`.

## Проверь себя

Сколько запросов к базе выполнит этот код?

```csharp
var q = db.Orders.Where(o => o.Status == "new");
var count = q.Count();
var first = q.OrderBy(o => o.OrderDate).FirstOrDefault();
```

<details><summary>Ответ</summary>

Два: `Count()` и `FirstOrDefault()`. Строка с `Where` сама ничего не выполняет.

</details>
''', links=[('Microsoft Learn: запросы в EF Core', f'{EF}/querying/'),
            ('Microsoft Learn: загрузка связанных данных', f'{EF}/querying/related-data/'),
            ('Microsoft Learn: отслеживание и запросы без отслеживания', f'{EF}/querying/tracking')],
    lang='csharp',
    starter=ef(r'''
string cs = Environment.GetEnvironmentVariable("SL_DB");
using var db = new WarehouseDb(cs);

var query = db.Products
    .Where(p => p.IsActive && p.Category.Name == "Бакалея")
    .OrderBy(p => p.Sku)
    .Select(p => new { p.Sku, p.Name, p.Price });

Console.WriteLine(query.ToQueryString());
Console.WriteLine();
foreach (var p in query) Console.WriteLine($"{p.Sku} {p.Name} {p.Price}");
'''))

m.lesson('l3', 'Изменение данных и транзакции', r'''
EF Core отслеживает объекты, загруженные через контекст. Ты меняешь их как обычные объекты C#, а `SaveChanges`
находит изменения и отправляет нужные `INSERT`, `UPDATE`, `DELETE`.

```csharp
using var db = new WarehouseDb(cs);

var p = db.Products.First(p => p.Sku == "MLK-001");
p.Price = 45.00m;                                  // пока только в памяти

db.Products.Add(new Product { Sku = "MLK-006", Name = "Ряженка", CategoryId = 5, Price = 41, IsActive = true, CreatedAt = DateTime.Today });

var old = db.Products.First(p => p.Sku == "CHM-004");
db.Products.Remove(old);

int changed = db.SaveChanges();                    // одна транзакция на все три изменения
```

## SaveChanges атомарен

Все изменения одного `SaveChanges` выполняются в **одной транзакции**: если упадет хоть одна команда, не сохранится ничего.
Поэтому заказ со строками собирают целиком и сохраняют одним вызовом:

```csharp
var order = new Order { CustomerId = 3, WarehouseId = 1, OrderDate = DateTime.Today, Status = "new" };
order.Items.Add(new OrderItem { ProductId = 1, Quantity = 2, UnitPrice = 42.50m });
db.Orders.Add(order);
db.SaveChanges();
Console.WriteLine(order.Id);    // EF подставил Id, выданный базой
```

`OrderId` у строки указывать не нужно: EF знает связь и заполнит его сам.

## Явная транзакция

Если между сохранениями есть логика или несколько `SaveChanges`, нужна явная транзакция:

```csharp
using var tx = db.Database.BeginTransaction();
...
db.SaveChanges();
...
db.SaveChanges();
tx.Commit();     // без Commit транзакция откатится при Dispose
```

## Массовые изменения без загрузки

Загружать тысячу заказов ради смены статуса дорого. Начиная с EF Core 7 есть `ExecuteUpdate` и `ExecuteDelete`:

```csharp
int n = db.Orders
    .Where(o => o.Status == "new" && o.OrderDate < new DateTime(2025, 10, 1))
    .ExecuteUpdate(s => s.SetProperty(o => o.Status, "cancelled"));
```

Это сразу один `UPDATE` в базе, без `SaveChanges` и без отслеживания.

## Состояния сущностей

`db.Entry(p).State` показывает, что EF думает об объекте: `Unchanged`, `Modified`, `Added`, `Deleted`, `Detached`.
Объекты из запросов с `AsNoTracking` находятся в `Detached`: их изменения `SaveChanges` не увидит.

> **Частая ошибка новичка.** Вызывать `SaveChanges` в цикле после каждого объекта. Это и медленно (запрос на каждую строку),
> и неатомарно: при ошибке на десятом объекте девять уже сохранены.

## Проверь себя

Код загружает товар через `AsNoTracking()`, меняет цену и вызывает `SaveChanges()`. Что сохранится?

<details><summary>Ответ</summary>

Ничего: объект не отслеживается, и EF не знает, что он изменился. Нужно загрузить без `AsNoTracking`,
либо вызвать `db.Update(p)` перед `SaveChanges`.

</details>
''', links=[('Microsoft Learn: сохранение данных', f'{EF}/saving/'),
            ('Microsoft Learn: транзакции', f'{EF}/saving/transactions'),
            ('Microsoft Learn: ExecuteUpdate и ExecuteDelete', f'{EF}/saving/execute-insert-update-delete')],
    lang='csharp',
    starter=ef(r'''
string cs = Environment.GetEnvironmentVariable("SL_DB");
using var db = new WarehouseDb(cs);

var order = new Order { CustomerId = 3, WarehouseId = 1, OrderDate = DateTime.Today, Status = "new" };
order.Items.Add(new OrderItem { ProductId = 1, Quantity = 2, UnitPrice = 42.50m });
db.Orders.Add(order);
Console.WriteLine($"До SaveChanges: Id = {order.Id}, состояние {db.Entry(order).State}");

db.SaveChanges();
Console.WriteLine($"После: Id = {order.Id}, состояние {db.Entry(order).State}");
Console.WriteLine($"Заказов в базе: {db.Orders.Count()}");
'''))

# ---------------------------------------------------------------- задачи s11
m.csproblem('category-skus', 'Артикулы категории', 1,
    'Реализуй `Queries.ActiveSkus(db, categoryName)`: артикулы товаров **в продаже** из категории с названием `categoryName`, '
    'по возрастанию артикула. Если такой категории нет, верни пустой список. Используй LINQ к `db.Products` '
    '(название категории доступно через `p.Category.Name`).\n\n' + EF_NOTE,
    tests(r'''
public class ActiveSkusTests
{
    [Fact]
    public void Groceries()
    {
        using var db = new WarehouseDb(TestDb.Cs);
        Assert.Equal(new List<string> { "GRC-001", "GRC-002", "GRC-003", "GRC-004", "GRC-005" }, Queries.ActiveSkus(db, "Бакалея"));
    }

    [Fact]
    public void Dairy_without_inactive()
    {
        using var db = new WarehouseDb(TestDb.Cs);
        Assert.Equal(new List<string> { "MLK-001", "MLK-002", "MLK-003", "MLK-004" }, Queries.ActiveSkus(db, "Молочные"));
    }

    [Fact]
    public void Unknown_category()
    {
        using var db = new WarehouseDb(TestDb.Cs);
        Assert.Empty(Queries.ActiveSkus(db, "Нет такой"));
    }
}
'''),
    ef(r'''
public static class Queries
{
    public static List<string> ActiveSkus(WarehouseDb db, string categoryName)
    {
        return db.Products
            .Where(p => p.IsActive && p.Category.Name == categoryName)
            .OrderBy(p => p.Sku)
            .Select(p => p.Sku)
            .ToList();
    }
}'''),
    ef(r'''
public static class Queries
{
    public static List<string> ActiveSkus(WarehouseDb db, string categoryName)
    {
        return db.Products.Select(p => p.Sku).ToList();
    }
}'''),
    alt=ef(r'''
public static class Queries
{
    public static List<string> ActiveSkus(WarehouseDb db, string categoryName)
    {
        var category = db.Categories.Include(c => c.Products).AsNoTracking().FirstOrDefault(c => c.Name == categoryName);
        if (category == null) return new List<string>();
        return category.Products.Where(p => p.IsActive).Select(p => p.Sku).OrderBy(s => s, StringComparer.Ordinal).ToList();
    }
}'''),
    hints=['`db.Products.Where(p => p.IsActive && p.Category.Name == categoryName)`', 'Не забудь `OrderBy(p => p.Sku)` и `Select(p => p.Sku)` перед `ToList()`.'])

LINE_RECORD = 'public record OrderLine(string Product, int Quantity, decimal Sum);'
m.csproblem('order-lines', 'Строки заказа', 2,
    'Реализуй `Orders.Lines(db, orderId)`: строки заказа как `OrderLine(Product, Quantity, Sum)`, где `Product` это название '
    'товара, а `Sum` = количество × цена строки. Сортировка по названию товара. Для несуществующего заказа пустой список. '
    'Подойдет проекция `Select` или `Include`.\n\n' + EF_NOTE,
    tests(r'''
public class OrderLinesTests
{
    [Fact]
    public void Order_1()
    {
        using var db = new WarehouseDb(TestDb.Cs);
        var expected = new List<OrderLine>
        {
            new("Плоскогубцы", 5, 935.00m),
            new("Сахар", 5, 182.50m),
            new("Хлеб белый", 6, 144.00m),
        };
        Assert.Equal(expected, Orders.Lines(db, 1));
    }

    [Fact]
    public void Order_34()
    {
        using var db = new WarehouseDb(TestDb.Cs);
        var expected = new List<OrderLine>
        {
            new("Вода минеральная", 6, 108.00m),
            new("Макароны", 3, 135.00m),
            new("Нектар персиковый", 3, 148.50m),
        };
        Assert.Equal(expected, Orders.Lines(db, 34));
    }

    [Fact]
    public void Missing_order()
    {
        using var db = new WarehouseDb(TestDb.Cs);
        Assert.Empty(Orders.Lines(db, 9999));
    }
}
'''),
    ef(LINE_RECORD + r'''

public static class Orders
{
    public static List<OrderLine> Lines(WarehouseDb db, int orderId)
    {
        return db.OrderItems
            .Where(i => i.OrderId == orderId)
            .OrderBy(i => i.Product.Name)
            .Select(i => new OrderLine(i.Product.Name, i.Quantity, i.Quantity * i.UnitPrice))
            .ToList();
    }
}'''),
    ef(LINE_RECORD + r'''

public static class Orders
{
    public static List<OrderLine> Lines(WarehouseDb db, int orderId)
    {
        var order = db.Orders.FirstOrDefault(o => o.Id == orderId);
        if (order == null) return new List<OrderLine>();
        // order.Items пустой: связанные данные сами не загружаются
        return order.Items.Select(i => new OrderLine(i.Product.Name, i.Quantity, i.Quantity * i.UnitPrice)).ToList();
    }
}'''),
    alt=ef(LINE_RECORD + r'''

public static class Orders
{
    public static List<OrderLine> Lines(WarehouseDb db, int orderId)
    {
        var order = db.Orders.Include(o => o.Items).ThenInclude(i => i.Product).FirstOrDefault(o => o.Id == orderId);
        if (order == null) return new List<OrderLine>();
        return order.Items
            .Select(i => new OrderLine(i.Product.Name, i.Quantity, i.Quantity * i.UnitPrice))
            .OrderBy(l => l.Product, StringComparer.Create(new System.Globalization.CultureInfo("ru-RU"), false))
            .ToList();
    }
}'''),
    hints=['Проекция: `db.OrderItems.Where(i => i.OrderId == orderId).Select(i => new OrderLine(i.Product.Name, ...))`.',
           'В заготовке `order.Items` пустой: без `Include` EF не загружает связанные строки.'])

STAT_RECORD = 'public record CategoryStat(string Category, int Products, decimal AvgPrice);'
m.csproblem('category-stats', 'Статистика по категориям', 2,
    'Реализуй `Stats.ByCategory(db)`: для каждой категории, в которой есть товары **в продаже**, верни '
    '`CategoryStat(Category, Products, AvgPrice)`: название, число таких товаров и среднюю цену, округленную до 2 знаков. '
    'Сортировка по названию категории. Группировку сделай запросом (`GroupBy`), а не перебором в памяти всей таблицы.\n\n' + EF_NOTE,
    tests(r'''
public class CategoryStatsTests
{
    [Fact]
    public void Eight_categories_sorted()
    {
        using var db = new WarehouseDb(TestDb.Cs);
        var stats = Stats.ByCategory(db);
        Assert.Equal(new List<string> { "Бакалея", "Бытовая химия", "Инструменты", "Молочные", "Напитки", "Ручной инструмент", "Соки", "Хлеб и выпечка" },
            stats.Select(s => s.Category).ToList());
    }

    [Fact]
    public void Counts_and_averages()
    {
        using var db = new WarehouseDb(TestDb.Cs);
        var s = Stats.ByCategory(db).ToDictionary(x => x.Category);
        Assert.Equal(5, s["Бакалея"].Products);
        Assert.Equal(43.10m, s["Бакалея"].AvgPrice, 2);
        Assert.Equal(3, s["Бытовая химия"].Products);
        Assert.Equal(92.67m, s["Бытовая химия"].AvgPrice, 2);
        Assert.Equal(2, s["Инструменты"].Products);
        Assert.Equal(1100.00m, s["Инструменты"].AvgPrice, 2);
        Assert.Equal(28.83m, s["Хлеб и выпечка"].AvgPrice, 2);
    }

    [Fact]
    public void Category_without_active_products_disappears()
    {
        TestDb.Exec("UPDATE Products SET IsActive = 0 WHERE CategoryId = 4");
        using var db = new WarehouseDb(TestDb.Cs);
        Assert.DoesNotContain(Stats.ByCategory(db), x => x.Category == "Инструменты");
    }
}
'''),
    ef(STAT_RECORD + r'''

public static class Stats
{
    public static List<CategoryStat> ByCategory(WarehouseDb db)
    {
        return db.Products
            .Where(p => p.IsActive)
            .GroupBy(p => p.Category.Name)
            .Select(g => new { Category = g.Key, Products = g.Count(), Avg = g.Average(p => p.Price) })
            .OrderBy(x => x.Category)
            .AsEnumerable()
            .Select(x => new CategoryStat(x.Category, x.Products, Math.Round(x.Avg, 2)))
            .ToList();
    }
}'''),
    ef(STAT_RECORD + r'''

public static class Stats
{
    public static List<CategoryStat> ByCategory(WarehouseDb db)
    {
        return db.Categories
            .OrderBy(c => c.Name)
            .Select(c => new CategoryStat(c.Name, c.Products.Count, 0))
            .ToList();
    }
}'''),
    alt=ef(STAT_RECORD + r'''

public static class Stats
{
    public static List<CategoryStat> ByCategory(WarehouseDb db)
    {
        return db.Categories
            .Where(c => c.Products.Any(p => p.IsActive))
            .OrderBy(c => c.Name)
            .Select(c => new CategoryStat(
                c.Name,
                c.Products.Count(p => p.IsActive),
                Math.Round(c.Products.Where(p => p.IsActive).Average(p => p.Price), 2)))
            .ToList();
    }
}'''),
    hints=['`db.Products.Where(p => p.IsActive).GroupBy(p => p.Category.Name)`',
           'В `Select` после `GroupBy`: `g.Key`, `g.Count()`, `g.Average(p => p.Price)`.',
           'Округлить можно и в C# после загрузки: `.AsEnumerable().Select(x => new CategoryStat(..., Math.Round(x.Avg, 2)))`.'])

m.csproblem('create-order', 'Создать заказ', 2,
    'Реализуй `Sales.CreateOrder(db, customerId, warehouseId, date, lines)`: создает заказ со статусом `new` и строками '
    'из словаря `lines` ("Id товара -> количество"). Цена строки это **текущая** цена товара. Метод возвращает `Id` нового заказа.\n\n'
    'Заказ и строки сохраняются **одним** `SaveChanges`: если какого-то товара нет, метод бросает исключение и в базе '
    'не остается ни заказа, ни строк.\n\n' + EF_NOTE,
    tests(r'''
public class CreateOrderTests
{
    static readonly DateTime Day = new(2026, 1, 20);

    [Fact]
    public void Creates_order_with_current_prices()
    {
        TestDb.Exec("UPDATE Products SET Price = 45.00 WHERE Id = 1");
        using var db = new WarehouseDb(TestDb.Cs);
        int id = Sales.CreateOrder(db, 3, 1, Day, new Dictionary<int, int> { [1] = 2, [6] = 1 });

        Assert.Equal("new", TestDb.Scalar($"SELECT Status FROM Orders WHERE Id = {id}"));
        Assert.Equal(3, TestDb.Int($"SELECT CustomerId FROM Orders WHERE Id = {id}"));
        Assert.Equal(2, TestDb.Int($"SELECT COUNT(*) FROM OrderItems WHERE OrderId = {id}"));
        Assert.Equal(114.00m, (decimal)TestDb.Scalar($"SELECT SUM(Quantity * UnitPrice) FROM OrderItems WHERE OrderId = {id}"));
        Assert.Equal(new DateTime(2026, 1, 20), (DateTime)TestDb.Scalar($"SELECT OrderDate FROM Orders WHERE Id = {id}"));
    }

    [Fact]
    public void Missing_product_saves_nothing()
    {
        int before = TestDb.Int("SELECT COUNT(*) FROM Orders");
        using var db = new WarehouseDb(TestDb.Cs);
        Assert.ThrowsAny<Exception>(() => Sales.CreateOrder(db, 3, 1, Day, new Dictionary<int, int> { [1] = 1, [9999] = 1 }));
        Assert.Equal(before, TestDb.Int("SELECT COUNT(*) FROM Orders"));
    }
}
'''),
    ef(r'''
public static class Sales
{
    public static int CreateOrder(WarehouseDb db, int customerId, int warehouseId, DateTime date, Dictionary<int, int> lines)
    {
        var order = new Order { CustomerId = customerId, WarehouseId = warehouseId, OrderDate = date, Status = "new" };
        foreach (var (productId, qty) in lines)
        {
            var product = db.Products.Find(productId)
                ?? throw new ArgumentException($"Товар {productId} не найден");
            order.Items.Add(new OrderItem { ProductId = productId, Quantity = qty, UnitPrice = product.Price });
        }
        db.Orders.Add(order);
        db.SaveChanges();
        return order.Id;
    }
}'''),
    ef(r'''
public static class Sales
{
    public static int CreateOrder(WarehouseDb db, int customerId, int warehouseId, DateTime date, Dictionary<int, int> lines)
    {
        var order = new Order { CustomerId = customerId, WarehouseId = warehouseId, OrderDate = date, Status = "new" };
        db.Orders.Add(order);
        db.SaveChanges();                  // заказ уже в базе...

        foreach (var (productId, qty) in lines)
        {
            db.OrderItems.Add(new OrderItem { OrderId = order.Id, ProductId = productId, Quantity = qty, UnitPrice = 0 });
            db.SaveChanges();              // ...а строки по одной
        }
        return order.Id;
    }
}'''),
    alt=ef(r'''
public static class Sales
{
    public static int CreateOrder(WarehouseDb db, int customerId, int warehouseId, DateTime date, Dictionary<int, int> lines)
    {
        var ids = lines.Keys.ToList();
        var prices = db.Products.Where(p => ids.Contains(p.Id)).ToDictionary(p => p.Id, p => p.Price);
        var order = new Order
        {
            CustomerId = customerId, WarehouseId = warehouseId, OrderDate = date.Date, Status = "new",
            Items = lines.Select(l => new OrderItem { ProductId = l.Key, Quantity = l.Value, UnitPrice = prices[l.Key] }).ToList(),
        };
        db.Add(order);
        db.SaveChanges();
        return order.Id;
    }
}'''),
    hints=['Собери заказ целиком в памяти: `order.Items.Add(new OrderItem { ... })`, потом один раз `db.Orders.Add(order); db.SaveChanges();`.',
           'Цену возьми из `db.Products.Find(productId)`: если товара нет, `Find` вернет `null`.',
           '`OrderId` у строк указывать не нужно, EF заполнит его сам.'])

m.csproblem('cancel-stale', 'Отменить зависшие заказы', 2,
    'Реализуй `Maintenance.CancelStale(db, before)`: все заказы в статусе `new` с датой **раньше** `before` переводятся '
    'в статус `cancelled`. Метод возвращает число отмененных заказов. Подойдет и загрузка с `SaveChanges`, и `ExecuteUpdate`.\n\n' + EF_NOTE,
    tests(r'''
public class CancelStaleTests
{
    [Fact]
    public void Cancels_only_old_new_orders()
    {
        using var db = new WarehouseDb(TestDb.Cs);
        Assert.Equal(4, Maintenance.CancelStale(db, new DateTime(2025, 11, 1)));
        Assert.Equal(2, TestDb.Int("SELECT COUNT(*) FROM Orders WHERE Status = N'new'"));
        Assert.Equal(12, TestDb.Int("SELECT COUNT(*) FROM Orders WHERE Status = N'cancelled'"));
        Assert.Equal(2, TestDb.Int("SELECT COUNT(*) FROM Orders WHERE Status = N'paid'"));
    }

    [Fact]
    public void Second_call_changes_nothing()
    {
        using var db = new WarehouseDb(TestDb.Cs);
        Maintenance.CancelStale(db, new DateTime(2025, 11, 1));
        Assert.Equal(0, Maintenance.CancelStale(db, new DateTime(2025, 11, 1)));
    }

    [Fact]
    public void Order_on_the_boundary_date_stays()
    {
        TestDb.Exec("INSERT INTO Orders (CustomerId, WarehouseId, OrderDate, Status) VALUES (5, 1, '2025-12-01', N'new')");
        using var db = new WarehouseDb(TestDb.Cs);
        Maintenance.CancelStale(db, new DateTime(2025, 12, 1));
        Assert.Equal(1, TestDb.Int("SELECT COUNT(*) FROM Orders WHERE OrderDate = '2025-12-01' AND Status = N'new' AND CustomerId = 5"));
    }
}
'''),
    ef(r'''
public static class Maintenance
{
    public static int CancelStale(WarehouseDb db, DateTime before)
    {
        var stale = db.Orders.Where(o => o.Status == "new" && o.OrderDate < before).ToList();
        foreach (var o in stale) o.Status = "cancelled";
        db.SaveChanges();
        return stale.Count;
    }
}'''),
    ef(r'''
public static class Maintenance
{
    public static int CancelStale(WarehouseDb db, DateTime before)
    {
        var stale = db.Orders.AsNoTracking().Where(o => o.Status == "new" && o.OrderDate < before).ToList();
        foreach (var o in stale) o.Status = "cancelled";
        db.SaveChanges();
        return stale.Count;
    }
}'''),
    alt=ef(r'''
public static class Maintenance
{
    public static int CancelStale(WarehouseDb db, DateTime before)
    {
        return db.Orders
            .Where(o => o.Status == "new" && o.OrderDate < before)
            .ExecuteUpdate(s => s.SetProperty(o => o.Status, "cancelled"));
    }
}'''),
    hints=['Заготовка загружает заказы с `AsNoTracking`: изменения таких объектов `SaveChanges` не видит.',
           'Вариант в одну команду: `.ExecuteUpdate(s => s.SetProperty(o => o.Status, "cancelled"))` возвращает число строк.'])

m.csproblem('ship-order', 'Отгрузка заказа', 3,
    'Реализуй `Shipping.Ship(db, orderId)`: отгружает **оплаченный** заказ (`paid`). Для каждой строки заказа остаток товара '
    'на складе заказа (`Order.WarehouseId`) уменьшается на количество, а статус становится `shipped`. Метод возвращает `true`.\n\n'
    'Метод возвращает `false` и **ничего не меняет**, если заказа нет, он не в статусе `paid`, или хотя бы одного товара '
    'на складе нет либо не хватает (строки остатка нет или в ней меньше нужного).\n\n' + EF_NOTE,
    tests(r'''
public class ShipTests
{
    static int Qty(int w, int p) => TestDb.Int($"SELECT ISNULL((SELECT Quantity FROM Stock WHERE WarehouseId = {w} AND ProductId = {p}), -1)");

    [Fact]
    public void Ships_paid_order_once()
    {
        using (var db = new WarehouseDb(TestDb.Cs))
            Assert.True(Shipping.Ship(db, 34));
        Assert.Equal("shipped", TestDb.Scalar("SELECT Status FROM Orders WHERE Id = 34"));
        Assert.Equal(120, Qty(1, 14));
        Assert.Equal(28, Qty(1, 17));
        Assert.Equal(86, Qty(1, 18));

        using (var db = new WarehouseDb(TestDb.Cs))
            Assert.False(Shipping.Ship(db, 34));
        Assert.Equal(120, Qty(1, 14));
    }

    [Fact]
    public void Not_enough_stock_changes_nothing()
    {
        TestDb.Exec("UPDATE Stock SET Quantity = 2 WHERE WarehouseId = 2 AND ProductId = 25");
        using (var db = new WarehouseDb(TestDb.Cs))
            Assert.False(Shipping.Ship(db, 38));
        Assert.Equal("paid", TestDb.Scalar("SELECT Status FROM Orders WHERE Id = 38"));
        Assert.Equal(108, Qty(2, 5));
        Assert.Equal(150, Qty(2, 18));
        Assert.Equal(2, Qty(2, 25));
    }

    [Fact]
    public void Missing_stock_row_changes_nothing()
    {
        TestDb.Exec("UPDATE Orders SET Status = N'paid' WHERE Id = 1; DELETE FROM Stock WHERE WarehouseId = 1 AND ProductId = 28;");
        int bread = Qty(1, 6);
        using (var db = new WarehouseDb(TestDb.Cs))
            Assert.False(Shipping.Ship(db, 1));
        Assert.Equal("paid", TestDb.Scalar("SELECT Status FROM Orders WHERE Id = 1"));
        Assert.Equal(bread, Qty(1, 6));
    }

    [Fact]
    public void New_or_missing_order_is_not_shipped()
    {
        using var db = new WarehouseDb(TestDb.Cs);
        Assert.False(Shipping.Ship(db, 2));
        Assert.False(Shipping.Ship(db, 9999));
        Assert.Equal("new", TestDb.Scalar("SELECT Status FROM Orders WHERE Id = 2"));
    }
}
'''),
    ef(r'''
public static class Shipping
{
    public static bool Ship(WarehouseDb db, int orderId)
    {
        var order = db.Orders.Include(o => o.Items).FirstOrDefault(o => o.Id == orderId);
        if (order == null || order.Status != "paid") return false;

        var productIds = order.Items.Select(i => i.ProductId).ToList();
        var stock = db.Stock
            .Where(s => s.WarehouseId == order.WarehouseId && productIds.Contains(s.ProductId))
            .ToDictionary(s => s.ProductId);

        foreach (var item in order.Items)
            if (!stock.TryGetValue(item.ProductId, out var s) || s.Quantity < item.Quantity)
                return false;               // ничего еще не изменено

        foreach (var item in order.Items)
            stock[item.ProductId].Quantity -= item.Quantity;
        order.Status = "shipped";
        db.SaveChanges();                   // все изменения одной транзакцией
        return true;
    }
}'''),
    ef(r'''
public static class Shipping
{
    public static bool Ship(WarehouseDb db, int orderId)
    {
        var order = db.Orders.Include(o => o.Items).FirstOrDefault(o => o.Id == orderId);
        if (order == null) return false;

        foreach (var item in order.Items)
        {
            var s = db.Stock.FirstOrDefault(x => x.WarehouseId == order.WarehouseId && x.ProductId == item.ProductId);
            if (s == null || s.Quantity < item.Quantity) return false;
            s.Quantity -= item.Quantity;
            db.SaveChanges();
        }
        order.Status = "shipped";
        db.SaveChanges();
        return true;
    }
}'''),
    alt=ef(r'''
public static class Shipping
{
    public static bool Ship(WarehouseDb db, int orderId)
    {
        using var tx = db.Database.BeginTransaction();
        var order = db.Orders.FirstOrDefault(o => o.Id == orderId && o.Status == "paid");
        if (order == null) return false;
        var items = db.OrderItems.Where(i => i.OrderId == orderId).ToList();
        foreach (var item in items)
        {
            int changed = db.Stock
                .Where(s => s.WarehouseId == order.WarehouseId && s.ProductId == item.ProductId && s.Quantity >= item.Quantity)
                .ExecuteUpdate(u => u.SetProperty(s => s.Quantity, s => s.Quantity - item.Quantity));
            if (changed == 0) return false;     // транзакция откатится при Dispose
        }
        order.Status = "shipped";
        db.SaveChanges();
        tx.Commit();
        return true;
    }
}'''),
    hints=['Сначала проверь все строки заказа и только потом меняй остатки: тогда при `false` менять нечего.',
           'Остатки склада заказа одним запросом: `db.Stock.Where(s => s.WarehouseId == order.WarehouseId && productIds.Contains(s.ProductId))`.',
           'Один `SaveChanges` в конце сохранит остатки и статус атомарно.'])
