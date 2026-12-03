// Сниппеты: набери префикс и нажми Tab.
// Можно дописывать свои: prefix - что набирать, body - что вставится, desc - описание.
// В body: ${1:имя} - место для ввода (переход по Tab), $0 - где окажется курсор в конце.
window.SNIPPETS = [
  // Ввод / вывод
  { prefix: 'cw',    desc: 'Console.WriteLine(...)',          body: 'Console.WriteLine($0);' },
  { prefix: 'cwr',   desc: 'Console.Write(...)',              body: 'Console.Write($0);' },
  { prefix: 'cwi',   desc: 'вывод с интерполяцией $"..."',    body: 'Console.WriteLine($"$0");' },
  { prefix: 'rl',    desc: 'Console.ReadLine()',              body: 'Console.ReadLine()' },
  { prefix: 'rint',  desc: 'прочитать одно целое число',      body: 'int ${1:n} = int.Parse(Console.ReadLine());' },
  { prefix: 'rlong', desc: 'прочитать одно long',             body: 'long ${1:n} = long.Parse(Console.ReadLine());' },
  { prefix: 'rdbl',  desc: 'прочитать одно дробное число',    body: 'double ${1:x} = double.Parse(Console.ReadLine());' },
  { prefix: 'rstr',  desc: 'прочитать строку',                body: 'string ${1:s} = Console.ReadLine();' },
  { prefix: 'r2',    desc: 'прочитать два числа из одной строки',
    body: 'var ${1:parts} = Console.ReadLine().Split(\' \', StringSplitOptions.RemoveEmptyEntries);\nint ${2:a} = int.Parse($1[0]);\nint ${3:b} = int.Parse($1[1]);' },
  { prefix: 'rints', desc: 'прочитать массив чисел из строки',
    body: 'int[] ${1:a} = Console.ReadLine().Split(\' \', StringSplitOptions.RemoveEmptyEntries).Select(int.Parse).ToArray();' },
  { prefix: 'rlongs', desc: 'прочитать массив long из строки',
    body: 'long[] ${1:a} = Console.ReadLine().Split(\' \', StringSplitOptions.RemoveEmptyEntries).Select(long.Parse).ToArray();' },

  // Управляющие конструкции
  { prefix: 'if',    desc: 'if',                body: 'if (${1:condition})\n{\n\t$0\n}' },
  { prefix: 'ife',   desc: 'if ... else',       body: 'if (${1:condition})\n{\n\t$2\n}\nelse\n{\n\t$0\n}' },
  { prefix: 'elif',  desc: 'else if',           body: 'else if (${1:condition})\n{\n\t$0\n}' },
  { prefix: 'for',   desc: 'цикл for от 0 до n-1', body: 'for (int ${1:i} = 0; $1 < ${2:n}; $1++)\n{\n\t$0\n}' },
  { prefix: 'for1',  desc: 'цикл for от 1 до n',   body: 'for (int ${1:i} = 1; $1 <= ${2:n}; $1++)\n{\n\t$0\n}' },
  { prefix: 'forr',  desc: 'цикл for в обратную сторону', body: 'for (int ${1:i} = ${2:n} - 1; $1 >= 0; $1--)\n{\n\t$0\n}' },
  { prefix: 'fore',  desc: 'foreach',           body: 'foreach (var ${1:item} in ${2:collection})\n{\n\t$0\n}' },
  { prefix: 'while', desc: 'while',             body: 'while (${1:condition})\n{\n\t$0\n}' },
  { prefix: 'do',    desc: 'do ... while',      body: 'do\n{\n\t$0\n} while (${1:condition});' },
  { prefix: 'sw',    desc: 'switch',            body: 'switch (${1:value})\n{\n\tcase ${2:1}:\n\t\t$0\n\t\tbreak;\n\tdefault:\n\t\tbreak;\n}' },
  { prefix: 'swe',   desc: 'switch-выражение',  body: 'var ${1:result} = ${2:value} switch\n{\n\t${3:1} => ${4:"one"},\n\t_ => ${5:"other"}\n};' },
  { prefix: 'try',   desc: 'try ... catch',     body: 'try\n{\n\t$0\n}\ncatch (${1:Exception} ex)\n{\n\tConsole.WriteLine(ex.Message);\n}' },

  // Методы и классы
  { prefix: 'method', desc: 'статический метод', body: 'static ${1:int} ${2:Name}(${3:int x})\n{\n\t$0\n}' },
  { prefix: 'svm',   desc: 'static void Main',   body: 'static void Main(string[] args)\n{\n\t$0\n}' },
  { prefix: 'class', desc: 'класс',              body: 'class ${1:Name}\n{\n\t$0\n}' },
  { prefix: 'prop',  desc: 'автосвойство',       body: 'public ${1:int} ${2:Name} { get; set; }' },
  { prefix: 'ctor',  desc: 'конструктор',        body: 'public ${1:ClassName}(${2})\n{\n\t$0\n}' },
  { prefix: 'rec',   desc: 'record',             body: 'record ${1:Name}(${2:string Title}, ${3:int Value});' },

  // Коллекции
  { prefix: 'list',  desc: 'новый List<T>',      body: 'var ${1:list} = new List<${2:int}>();' },
  { prefix: 'dict',  desc: 'новый Dictionary',   body: 'var ${1:dict} = new Dictionary<${2:string}, ${3:int}>();' },
  { prefix: 'arr',   desc: 'новый массив',       body: 'var ${1:a} = new ${2:int}[${3:n}];' },
  { prefix: 'sb',    desc: 'StringBuilder',      body: 'var ${1:sb} = new System.Text.StringBuilder();' },
  { prefix: 'join',  desc: 'вывести коллекцию через пробел', body: 'Console.WriteLine(string.Join(" ", ${1:a}));' },
];
