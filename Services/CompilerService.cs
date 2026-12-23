using System.Collections.Immutable;
using System.Globalization;
using System.Runtime.InteropServices;
using System.Text;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;

namespace SharpLearn.Services;

public sealed record DiagnosticDto(
    string Severity, string Code, string Message,
    int Line, int Column, int EndLine, int EndColumn);

/// <summary>Program: консольная программа; Function: метод (LeetCode); Xunit: классы и юнит-тесты;
/// Data / DataProgram: то же, что Xunit / Program, плюс ADO.NET и EF Core (раздел SQL, работа с базой из C#).</summary>
public enum CodeProfile { Program, Function, Xunit, Data, DataProgram }

public sealed record CompileResult(bool Success, byte[] Assembly, List<DiagnosticDto> Diagnostics, long TimeMs);

/// <summary>
/// Компилирует код пользователя через Roslyn. Код пишется как в обычном
/// консольном проекте .NET: top-level statements и неявные using'и.
/// </summary>
public sealed class CompilerService
{
    public const string UserFile = "Program.cs";

    // Те же неявные using'и, что в шаблоне "dotnet new console"
    const string GlobalUsingsSource = """
        global using System;
        global using System.Collections.Generic;
        global using System.IO;
        global using System.Linq;
        global using System.Net.Http;
        global using System.Threading;
        global using System.Threading.Tasks;
        """;

    // Невидимый для ученика код: UTF-8 ввод/вывод, точка как разделитель дробей,
    // быстрый буферизованный вывод (как на олимпиадных проверялках)
    const string BootstrapSource = """
        internal static class __SharpLearnBootstrap
        {
            [System.Runtime.CompilerServices.ModuleInitializer]
            internal static void Init()
            {
                var inv = System.Globalization.CultureInfo.InvariantCulture;
                System.Globalization.CultureInfo.DefaultThreadCurrentCulture = inv;
                System.Globalization.CultureInfo.DefaultThreadCurrentUICulture = inv;
                System.Globalization.CultureInfo.CurrentCulture = inv;
                System.Globalization.CultureInfo.CurrentUICulture = inv;
                var utf8 = new System.Text.UTF8Encoding(false);
                var stdout = new System.IO.StreamWriter(System.Console.OpenStandardOutput(), utf8, 1 << 16);
                stdout.AutoFlush = false;
                System.Console.SetOut(stdout);
                System.Console.SetIn(new System.IO.StreamReader(System.Console.OpenStandardInput(), utf8, false, 1 << 16));
                System.AppDomain.CurrentDomain.ProcessExit += (_, _) => { try { System.Console.Out.Flush(); } catch { } };
                System.AppDomain.CurrentDomain.UnhandledException += (_, _) => { try { System.Console.Out.Flush(); } catch { } };
            }
        }
        """;

    static readonly CultureInfo Ru = CultureInfo.GetCultureInfo("ru-RU");

    public CSharpParseOptions ParseOptions { get; } = new(LanguageVersion.Latest);

    public CSharpCompilationOptions Options { get; } =
        new CSharpCompilationOptions(OutputKind.ConsoleApplication)
            .WithOptimizationLevel(OptimizationLevel.Release)
            .WithNullableContextOptions(NullableContextOptions.Disable)
            .WithAllowUnsafe(true)
            .WithConcurrentBuild(true);

    public ImmutableArray<MetadataReference> References { get; }
    public string ReferenceSource { get; }
    /// <summary>Сборки ADO.NET (Microsoft.Data.SqlClient) и EF Core для задач раздела SQL на C#.</summary>
    public ImmutableArray<MetadataReference> DataReferences { get; }
    public bool DataAvailable => !DataReferences.IsEmpty;
    public string DotnetRoot { get; }

    // Базовые компиляции для каждого режима: ссылки на сборки .NET грузятся один раз
    readonly Dictionary<CodeProfile, CSharpCompilation> _emit = new();
    readonly Dictionary<CodeProfile, CSharpCompilation> _analysis = new();

    public CompilerService(ILogger<CompilerService> log, IWebHostEnvironment env)
    {
        DotnetRoot = FindDotnetRoot();
        (References, ReferenceSource) = LoadReferences(DotnetRoot);
        log.LogInformation("Roslyn references: {Count} from {Src}", References.Length, ReferenceSource);
        DataReferences = LoadDataReferences(References);
        var dataRefs = References.AddRange(DataReferences);

        var harnessDir = Path.Combine(env.ContentRootPath, "Harness");
        string H(string f) => File.ReadAllText(Path.Combine(harnessDir, f));
        SyntaxTree T(string code, string path, params string[] symbols) =>
            CSharpSyntaxTree.ParseText(code, ParseOptions.WithPreprocessorSymbols(symbols), path: path, encoding: Encoding.UTF8);

        var usings = T(GlobalUsingsSource, "GlobalUsings.g.cs");
        var boot = T(BootstrapSource, "Bootstrap.g.cs");
        var prelude = T(H("Prelude.cs"), "Prelude.cs");
        var shim = T(H("XunitShim.cs"), "XunitShim.cs");
        var runnerSrc = H("Runner.cs");
        var runnerFn = T(runnerSrc, "Runner.cs", "SL_LINKED");
        var runnerXu = T(runnerSrc, "Runner.cs", "SL_XUNIT");

        var lib = Options.WithOutputKind(OutputKind.DynamicallyLinkedLibrary);
        var runnerOpts = Options.WithMainTypeName("__SharpLearnRunner");

        _analysis[CodeProfile.Program] = CSharpCompilation.Create("UserCode", new[] { usings }, References, Options);
        _analysis[CodeProfile.Function] = CSharpCompilation.Create("UserCode", new[] { usings, prelude }, References, lib);
        _analysis[CodeProfile.Xunit] = CSharpCompilation.Create("UserCode", new[] { usings }, References, lib);
        _analysis[CodeProfile.Data] = CSharpCompilation.Create("UserCode", new[] { usings }, dataRefs, lib);
        _analysis[CodeProfile.DataProgram] = CSharpCompilation.Create("UserCode", new[] { usings }, dataRefs, Options);

        _emit[CodeProfile.Program] = CSharpCompilation.Create("UserCode", new[] { usings, boot }, References, Options);
        _emit[CodeProfile.Function] = CSharpCompilation.Create("UserCode", new[] { usings, boot, prelude, runnerFn }, References, runnerOpts);
        _emit[CodeProfile.Xunit] = CSharpCompilation.Create("UserCode", new[] { usings, boot, shim, runnerXu }, References, runnerOpts);
        _emit[CodeProfile.Data] = CSharpCompilation.Create("UserCode", new[] { usings, boot, shim, runnerXu }, dataRefs, runnerOpts);
        _emit[CodeProfile.DataProgram] = CSharpCompilation.Create("UserCode", new[] { usings, boot }, dataRefs, Options);

        // Прогрев, чтобы первый запуск не ждал загрузки метаданных
        Task.Run(() =>
        {
            try { Compile("Console.WriteLine(1);"); } catch { }
        });
    }

    public static string UserFileFor(CodeProfile p) => p is CodeProfile.Program or CodeProfile.DataProgram ? UserFile : "Solution.cs";

    /// <summary>Нужно ли запускать сборку через сервер (--sl-host), чтобы ей были доступны SqlClient и EF Core.</summary>
    public static bool NeedsHost(CodeProfile p) => p is CodeProfile.Data or CodeProfile.DataProgram;

    public SyntaxTree Parse(string code, CodeProfile profile = CodeProfile.Program) =>
        CSharpSyntaxTree.ParseText(code ?? "", ParseOptions, path: UserFileFor(profile), encoding: Encoding.UTF8);

    public CSharpCompilation ForAnalysis(SyntaxTree userTree, CodeProfile profile = CodeProfile.Program) =>
        _analysis[profile].AddSyntaxTrees(userTree);

    public CompileResult Compile(string code, bool debug = false) => Compile(CodeProfile.Program, code, null, debug);

    /// <param name="testsSource">Для Exercism: исходник тестов xUnit.</param>
    public CompileResult Compile(CodeProfile profile, string code, string testsSource, bool debug = false)
    {
        var sw = System.Diagnostics.Stopwatch.StartNew();
        var tree = Parse(code, profile);
        var comp = _emit[profile].AddSyntaxTrees(tree);
        if (testsSource != null)
            comp = comp.AddSyntaxTrees(CSharpSyntaxTree.ParseText(testsSource, ParseOptions, path: "Tests.cs", encoding: Encoding.UTF8));
        if (debug)
            comp = comp.WithOptions(comp.Options.WithOptimizationLevel(OptimizationLevel.Debug));
        using var ms = new MemoryStream();
        // Встроенный PDB: в тексте исключения будет номер строки (Program.cs:line 5)
        var emit = comp.Emit(ms, options: new Microsoft.CodeAnalysis.Emit.EmitOptions(
            debugInformationFormat: Microsoft.CodeAnalysis.Emit.DebugInformationFormat.Embedded));
        var diags = ToDtos(emit.Diagnostics, tree);
        sw.Stop();
        return new CompileResult(emit.Success, emit.Success ? ms.ToArray() : null, diags, sw.ElapsedMilliseconds);
    }

    public static List<DiagnosticDto> ToDtos(IEnumerable<Diagnostic> diagnostics, SyntaxTree userTree)
    {
        var list = new List<DiagnosticDto>();
        foreach (var d in diagnostics)
        {
            if (d.Severity < DiagnosticSeverity.Warning) continue;
            if (d.IsSuppressed) continue;
            var loc = d.Location;
            bool inUser = loc.IsInSource && loc.SourceTree == userTree;
            // Ошибки без места в коде (например, нет Main) тоже показываем
            if (!inUser && d.Severity != DiagnosticSeverity.Error) continue;

            int line = 1, col = 1, endLine = 1, endCol = 2;
            string prefix = "";
            if (!inUser && loc.IsInSource)
            {
                var ls = loc.GetLineSpan();
                var file = Path.GetFileName(ls.Path);
                prefix = file == "Tests.cs"
                    ? $"[тесты, строка {ls.StartLinePosition.Line + 1}] "
                    : $"[{file}, строка {ls.StartLinePosition.Line + 1}] ";
            }
            if (inUser)
            {
                var span = loc.GetLineSpan();
                line = span.StartLinePosition.Line + 1;
                col = span.StartLinePosition.Character + 1;
                endLine = span.EndLinePosition.Line + 1;
                endCol = span.EndLinePosition.Character + 1;
                if (endLine == line && endCol <= col) endCol = col + 1;
            }
            list.Add(new DiagnosticDto(
                d.Severity == DiagnosticSeverity.Error ? "error" : "warning",
                d.Id, prefix + d.GetMessage(Ru), line, col, endLine, endCol));
        }
        return list
            .OrderBy(d => d.Severity == "error" ? 0 : 1)
            .ThenBy(d => d.Line).ThenBy(d => d.Column)
            .ToList();
    }

    static string FindDotnetRoot()
    {
        // .../dotnet/shared/Microsoft.NETCore.App/10.0.x/
        var runtimeDir = RuntimeEnvironment.GetRuntimeDirectory();
        return Path.GetFullPath(Path.Combine(runtimeDir, "..", "..", ".."));
    }

    /// <summary>
    /// SqlClient и EF Core лежат рядом с сервером (их подтягивает NuGet при сборке SharpLearn),
    /// Microsoft.Extensions.* (их использует EF Core) берутся из общего фреймворка ASP.NET Core.
    /// Если сервер собран без SqlClient, список пустой.
    /// </summary>
    static ImmutableArray<MetadataReference> LoadDataReferences(ImmutableArray<MetadataReference> baseRefs)
    {
        try
        {
            var bin = AppContext.BaseDirectory;
            var taken = baseRefs.OfType<PortableExecutableReference>()
                .Select(r => Path.GetFileName(r.FilePath)).ToHashSet(StringComparer.OrdinalIgnoreCase);
            var files = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);

            var extDir = Path.GetDirectoryName(typeof(Microsoft.Extensions.DependencyInjection.IServiceCollection).Assembly.Location);
            if (!string.IsNullOrEmpty(extDir))
                foreach (var f in Directory.GetFiles(extDir, "Microsoft.Extensions.*.dll"))
                    files[Path.GetFileName(f)] = f;

            foreach (var f in Directory.GetFiles(bin, "*.dll"))
            {
                var name = Path.GetFileName(f);
                if (taken.Contains(name)) continue;
                if (name.StartsWith("Microsoft.CodeAnalysis", StringComparison.OrdinalIgnoreCase)) continue;
                if (name.StartsWith("SharpLearn", StringComparison.OrdinalIgnoreCase)) continue;
                files[name] = f;
            }
            if (!files.ContainsKey("Microsoft.Data.SqlClient.dll"))
            {
                var rt = Path.Combine(bin, "runtimes");
                var found = Directory.Exists(rt)
                    ? Directory.GetFiles(rt, "Microsoft.Data.SqlClient.dll", SearchOption.AllDirectories).FirstOrDefault()
                    : null;
                if (found == null) return ImmutableArray<MetadataReference>.Empty;
                files["Microsoft.Data.SqlClient.dll"] = found;
            }

            var list = ImmutableArray.CreateBuilder<MetadataReference>();
            foreach (var f in files.Values)
            {
                try
                {
                    // Пропускаем нативные dll и прочее, что не является сборкой .NET
                    using var stream = File.OpenRead(f);
                    using var pe = new System.Reflection.PortableExecutable.PEReader(stream);
                    if (!pe.HasMetadata) continue;
                    var xml = Path.ChangeExtension(f, ".xml");
                    list.Add(MetadataReference.CreateFromFile(f, documentation: File.Exists(xml) ? new XmlDocProvider(xml) : null));
                }
                catch { }
            }
            return list.ToImmutable();
        }
        catch
        {
            return ImmutableArray<MetadataReference>.Empty;
        }
    }

    static (ImmutableArray<MetadataReference>, string) LoadReferences(string dotnetRoot)
    {
        var ver = Environment.Version;
        var tfm = $"net{ver.Major}.{ver.Minor}";

        // 1) Reference-сборки из SDK: в них есть XML-документация для подсказок
        var refPackRoot = Path.Combine(dotnetRoot, "packs", "Microsoft.NETCore.App.Ref");
        if (Directory.Exists(refPackRoot))
        {
            var dir = Directory.GetDirectories(refPackRoot)
                .Select(d => (dir: d, v: Version.TryParse(Path.GetFileName(d).Split('-')[0], out var pv) ? pv : null))
                .Where(x => x.v != null && x.v.Major == ver.Major && x.v.Minor == ver.Minor)
                .OrderByDescending(x => x.v)
                .Select(x => Path.Combine(x.dir, "ref", tfm))
                .FirstOrDefault(Directory.Exists);

            if (dir != null)
            {
                var refs = Directory.GetFiles(dir, "*.dll")
                    .Select(p =>
                    {
                        var xml = Path.ChangeExtension(p, ".xml");
                        DocumentationProvider doc = File.Exists(xml) ? new XmlDocProvider(xml) : null;
                        return (MetadataReference)MetadataReference.CreateFromFile(p, documentation: doc);
                    })
                    .ToImmutableArray();
                if (refs.Length > 0) return (refs, dir);
            }
        }

        // 2) Запасной вариант: сборки самого рантайма (без документации)
        var runtimeDir = Path.GetFullPath(RuntimeEnvironment.GetRuntimeDirectory());
        var tpa = ((string)AppContext.GetData("TRUSTED_PLATFORM_ASSEMBLIES") ?? "")
            .Split(Path.PathSeparator, StringSplitOptions.RemoveEmptyEntries)
            .Where(p => string.Equals(
                Path.GetFullPath(Path.GetDirectoryName(p) + Path.DirectorySeparatorChar),
                runtimeDir, StringComparison.OrdinalIgnoreCase))
            .Select(p => (MetadataReference)MetadataReference.CreateFromFile(p))
            .ToImmutableArray();
        return (tpa, runtimeDir);
    }
}

/// <summary>Читает XML-документацию .NET (лениво, при первом обращении).</summary>
sealed class XmlDocProvider(string path) : DocumentationProvider
{
    Dictionary<string, string> _members;
    readonly object _lock = new();

    protected override string GetDocumentationForSymbol(string documentationMemberID, CultureInfo preferredCulture,
        CancellationToken cancellationToken = default)
    {
        lock (_lock)
        {
            if (_members == null)
            {
                _members = new Dictionary<string, string>();
                try
                {
                    var doc = System.Xml.Linq.XDocument.Load(path);
                    foreach (var m in doc.Descendants("member"))
                    {
                        var name = (string)m.Attribute("name");
                        if (name != null) _members[name] = m.ToString();
                    }
                }
                catch { }
            }
            return _members.TryGetValue(documentationMemberID, out var xml) ? xml : "";
        }
    }

    public override bool Equals(object obj) => obj is XmlDocProvider o && o.Path == Path;
    public override int GetHashCode() => Path.GetHashCode();
    string Path => path;
}
