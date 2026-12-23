using System.Diagnostics;
using SharpLearn.Services;

// Запуск кода ученика с библиотеками сервера (ADO.NET, EF Core): см. UserHost
if (args.Length >= 2 && args[0] == UserHost.Flag)
{
    Environment.Exit(UserHost.Run(args[1]));
}

try { Console.OutputEncoding = System.Text.Encoding.UTF8; } catch { }

var builder = WebApplication.CreateBuilder(args);
var url = builder.Configuration["url"] ?? "http://localhost:5080";
builder.WebHost.UseUrls(url);
builder.Logging.SetMinimumLevel(LogLevel.Warning);
builder.Logging.AddFilter("SharpLearn", LogLevel.Information);
builder.Logging.AddFilter("Microsoft.Hosting.Lifetime", LogLevel.Information);

builder.Services.AddSingleton<CompilerService>();
builder.Services.AddSingleton<RunnerService>();
builder.Services.AddSingleton<JudgeService>();
builder.Services.AddSingleton<FunctionJudge>();
builder.Services.AddSingleton<VideoCheckService>();
builder.Services.AddSingleton<IntelliService>();
builder.Services.AddSingleton<ContentService>();
builder.Services.AddSingleton<ProgressService>();
#if NO_SQLCLIENT
builder.Services.AddSingleton<ISqlEngine, UnavailableSqlEngine>();
builder.Services.AddSingleton<IWarehouseDb, UnavailableWarehouseDb>();
#else
builder.Services.AddSingleton<ISqlEngine, SqlServerEngine>();
builder.Services.AddSingleton<IWarehouseDb, WarehouseDb>();
#endif
builder.Services.AddSingleton<SqlJudge>();
builder.Services.AddSingleton<ProjectChecker>();

var app = builder.Build();
app.UseDefaultFiles();
app.UseStaticFiles();

// Создаем сервисы сразу, чтобы Roslyn прогрелся до первого запроса
app.Services.GetRequiredService<CompilerService>();
app.Services.GetRequiredService<ContentService>();

var api = app.MapGroup("/api");

// ------------------------------------------------------------ Курс

api.MapGet("/course", (ContentService content, ProgressService progress) =>
{
    return progress.Read(pd => new
    {
        modules = content.Modules.Select(m => new
        {
            m.Id, m.Title, m.Description,
            lessons = m.Lessons.Select(l => new { l.Id, l.Title, read = pd.LessonsRead.Contains(l.Id), leetcode = l.Leetcode.Count }),
            problems = m.Problems.Select(p => new
            {
                p.Id, p.Title, p.Difficulty,
                status = pd.Problems.TryGetValue(p.Id, out var pp) ? pp.Status : null,
                score = pd.Problems.TryGetValue(p.Id, out var pp2) ? pp2.BestScore : 0,
            })
        }),
        totalProblems = content.Modules.Sum(m => m.Problems.Count),
        solved = content.Modules.SelectMany(m => m.Problems).Count(p => pd.Problems.TryGetValue(p.Id, out var x) && x.Status == "solved"),
        tasks = new { total = content.Tasks.Problems.Count, solved = content.Tasks.Problems.Count(p => pd.Problems.TryGetValue(p.Id, out var x) && x.Status == "solved") },
        exercism = new { total = content.Exercism.Problems.Count, solved = content.Exercism.Problems.Count(p => pd.Problems.TryGetValue(p.Id, out var x) && x.Status == "solved") },
        leetcode = new
        {
            total = content.Modules.SelectMany(m => m.Lessons).Sum(l => l.Leetcode.Count),
            solved = content.Modules.SelectMany(m => m.Lessons).SelectMany(l => l.Leetcode).Count(x => pd.LeetcodeSolved.Contains(x.Num)),
        },
        leetcodeSolved = pd.LeetcodeSolved.ToList(),
        settings = pd.Settings,
    });
});

// Список задач раздела (Задачи или Exercism) для каталога
object SetSummary(ProblemSet set, ProgressData pd, ContentService content) => new
{
    set.Title, set.Intro,
    topics = set.Topics.Select(t => new
    {
        t.Id, t.Title, t.Intro, t.Lessons,
        lessonsDone = t.Lessons.All(mid => content.Modules.FirstOrDefault(m => m.Id == mid)?.Lessons.All(l => pd.LessonsRead.Contains(l.Id)) ?? true),
    }),
    problems = set.Problems.Select(p => new
    {
        p.Id, p.Title, p.Difficulty, p.Topic, p.Lessons, p.Leetcode,
        status = pd.Problems.TryGetValue(p.Id, out var pp) ? pp.Status : null,
        score = pd.Problems.TryGetValue(p.Id, out var pp2) ? pp2.BestScore : 0,
    }),
    modules = content.Modules.Select(m => new { m.Id, m.Title }),
};

api.MapGet("/tasks", (ContentService content, ProgressService progress) =>
    progress.Read(pd => Results.Ok(SetSummary(content.Tasks, pd, content))));

api.MapGet("/exercism", (ContentService content, ProgressService progress) =>
    progress.Read(pd => Results.Ok(SetSummary(content.Exercism, pd, content))));

// Карта LeetCode: задачи из уроков со статусами закрыто / открыто / решено
api.MapGet("/leetcode", (ContentService content, ProgressService progress) => progress.Read(pd => Results.Ok(new
{
    modules = content.Modules.Where(m => m.Lessons.Any(l => l.Leetcode.Count > 0)).Select(m => new
    {
        m.Id, m.Title,
        lessons = m.Lessons.Where(l => l.Leetcode.Count > 0).Select(l => new
        {
            l.Id, l.Title,
            read = pd.LessonsRead.Contains(l.Id),
            items = l.Leetcode.Select(x => new { x.Num, x.Title, x.Slug, x.Difficulty, x.Url, solved = pd.LeetcodeSolved.Contains(x.Num) }),
        }),
    }),
})));

api.MapPost("/leetcode/{num:int}", (int num, LeetcodeMark req, ProgressService progress) =>
{
    progress.Update(pd =>
    {
        if (req.Solved) pd.LeetcodeSolved.Add(num);
        else pd.LeetcodeSolved.Remove(num);
    });
    return Results.Ok();
});

// ------------------------------------------------------------ Раздел SQL

api.MapGet("/sql", (ContentService content, ProgressService progress, ISqlEngine engine) => progress.Read(pd => Results.Ok(new
{
    modules = content.SqlModules.Select(m => new
    {
        m.Id, m.Title, m.Description,
        lessons = m.Lessons.Select(l => new { l.Id, l.Title, read = pd.LessonsRead.Contains(l.Id), leetcode = 0 }),
        problems = m.Problems.Select(p => new
        {
            p.Id, p.Title, p.Difficulty, p.Kind,
            status = pd.Problems.TryGetValue(p.Id, out var pp) ? pp.Status : null,
            score = pd.Problems.TryGetValue(p.Id, out var pp2) ? pp2.BestScore : 0,
        }),
    }),
    total = content.SqlModules.Sum(m => m.Problems.Count),
    solved = content.SqlModules.SelectMany(m => m.Problems).Count(p => pd.Problems.TryGetValue(p.Id, out var x) && x.Status == "solved"),
    diagram = content.SqlDb.Diagram,
    tables = content.SqlDb.Tables,
    engine = new { engine.Available, engine.Status, server = pd.Settings.GetValueOrDefault("sqlServer") },
})));

api.MapPost("/sql/run", async (SqlRunRequest req, ISqlEngine engine, ContentService content) =>
{
    var p = content.GetProblem(req.ProblemId);
    var setup = p?.Tests.FirstOrDefault()?.Setup;
    var r = await engine.RunAsync(new[] { setup, req.Code ?? "" });
    if (r.EngineError != null) return Results.Ok(new { engineError = r.EngineError });
    var user = r.Steps.ElementAtOrDefault(1) ?? r.Steps.LastOrDefault(s => s != null);
    if (user == null)
        return Results.Ok(new { engineError = r.Steps.FirstOrDefault(s => s != null)?.Error is string e ? "Ошибка в подготовке данных задачи: " + e : "Нет результата" });
    return Results.Ok(new
    {
        sets = user.Sets.Select(s => new { s.Columns, s.Rows, s.RowCount, s.Truncated }),
        user.Messages, user.Error, user.ErrorLine, user.TimedOut, user.TimeMs,
    });
});

// Программа на C# с доступом к свежей копии учебной базы (уроки ADO.NET и EF Core)
api.MapPost("/sql/csrun", async (RunRequest req, SqlJudge judge) => Results.Ok(await judge.RunProgramAsync(req.Code ?? "", req.Input)));

// Самопроверка контента SQL на компьютере ученика: эталоны проходят, заготовки нет
api.MapPost("/sql/selfcheck", async (string ids, ContentService content, SqlJudge judge) =>
{
    var filter = (ids ?? "").Split(',', StringSplitOptions.RemoveEmptyEntries).ToHashSet();
    var problems = content.SqlModules.SelectMany(m => m.Problems)
        .Where(p => (p.Kind == "sql" || p.Data) && (filter.Count == 0 || filter.Any(f => p.Id.StartsWith(f))));
    var report = await judge.SelfCheckAsync(problems, content.SqlDb);
    return Results.Ok(report);
});

// ------------------------------------------------------------ Раздел "Проект"

static bool SolutionOpen(ProjectStep s, ProgressData pd)
{
    pd.Problems.TryGetValue(s.Id, out var pp);
    if (pp?.Status == "solved") return true;
    return s.SolutionAfterHints ? pd.ProjectHints.GetValueOrDefault(s.Id) >= s.Hints.Count : pp?.Attempts > 0;
}

api.MapGet("/project", (ContentService content, ProgressService progress, ProjectChecker checker) => progress.Read(pd => Results.Ok(new
{
    content.Project.Title, content.Project.Intro,
    steps = content.Project.Steps.Select(s => new
    {
        s.Id, s.Num, s.Title, s.Summary, s.Manual,
        status = pd.Problems.TryGetValue(s.Id, out var pp) ? pp.Status : null,
    }),
    total = content.Project.Steps.Count,
    solved = content.Project.Steps.Count(s => pd.Problems.TryGetValue(s.Id, out var x) && x.Status == "solved"),
    apiUrl = checker.ApiUrl, defaultUrl = ProjectChecker.DefaultUrl,
    repo = pd.Settings.GetValueOrDefault("projectRepo"),
})));

// Отдельно от /project: подключение к LocalDB может занять несколько секунд
api.MapGet("/project/status", async (ProjectChecker checker, IWarehouseDb db) =>
{
    var ping = checker.PingAsync();
    var state = await db.StateAsync();
    var (up, error) = await ping;
    return Results.Ok(new { api = new { up, error, url = checker.ApiUrl }, db = new { state.Exists, state.Ours, state.Error, db.Server } });
});

api.MapPost("/project/settings", (Dictionary<string, string> req, ProgressService progress) =>
{
    var url = (req.GetValueOrDefault("apiUrl") ?? "").Trim().TrimEnd('/');
    var repo = (req.GetValueOrDefault("repo") ?? "").Trim();
    if (url != "" && ProjectChecker.ParseUrl(url, out var error) == null) return Results.Ok(new { error });
    if (repo != "" && !(Uri.TryCreate(repo, UriKind.Absolute, out var u) && u.Scheme is "http" or "https"))
        return Results.Ok(new { error = "Ссылка на репозиторий должна начинаться с https://" });
    progress.Update(pd => { pd.Settings["projectApiUrl"] = url; pd.Settings["projectRepo"] = repo; });
    return Results.Ok(new { error = (string)null });
});

api.MapPost("/project/db", async (ProjectDbRequest req, IWarehouseDb db) =>
{
    try
    {
        if (req.Action == "create") await db.CreateAsync();
        else if (req.Action == "reset") await db.ResetAsync();
        else return Results.BadRequest();
        return Results.Ok(new { error = (string)null });
    }
    catch (Exception e) { return Results.Ok(new { error = e.Message }); }
});

api.MapGet("/project/step/{id}", (string id, ContentService content, ProgressService progress) =>
{
    var s = content.GetStep(id);
    if (s == null) return Results.NotFound();
    return progress.Read(pd =>
    {
        pd.Problems.TryGetValue(id, out var pp);
        return Results.Ok(new
        {
            s.Id, s.Num, s.Title, s.Md, s.Criteria, s.Links, s.Manual, s.SolutionAfterHints,
            hintCount = s.Hints.Count,
            hints = s.Hints.Take(pd.ProjectHints.GetValueOrDefault(id)),
            solutionOpen = SolutionOpen(s, pd),
            status = pp?.Status, attempts = pp?.Attempts ?? 0,
        });
    });
});

api.MapPost("/project/step/{id}/hint", (string id, ContentService content, ProgressService progress) =>
{
    var s = content.GetStep(id);
    if (s == null) return Results.NotFound();
    progress.Update(pd => pd.ProjectHints[id] = Math.Min(s.Hints.Count, pd.ProjectHints.GetValueOrDefault(id) + 1));
    return progress.Read(pd => Results.Ok(new { hints = s.Hints.Take(pd.ProjectHints[id]), solutionOpen = SolutionOpen(s, pd) }));
});

api.MapGet("/project/step/{id}/solution", (string id, ContentService content, ProgressService progress) =>
{
    var s = content.GetStep(id);
    if (s == null) return Results.NotFound();
    return progress.Read(pd => SolutionOpen(s, pd)) ? Results.Ok(new { s.Solution }) : Results.StatusCode(403);
});

api.MapPost("/project/step/{id}/check", async (string id, ContentService content, ProjectChecker checker, ProgressService progress) =>
{
    var s = content.GetStep(id);
    if (s == null || s.Manual) return Results.NotFound();
    var r = await checker.CheckAsync(s.Num);
    if (r.Verdict == "SE") return Results.Ok(r);   // проверка не состоялась: попытку не считаем
    progress.Update(pd =>
    {
        if (!pd.Problems.TryGetValue(id, out var pp)) pd.Problems[id] = pp = new ProblemProgress();
        pp.Attempts++;
        if (r.Verdict != "AC" || pp.Status == "solved") return;
        pp.Status = "solved";
        pp.BestScore = 100;
        pp.SolvedAt = DateTime.Now;
    });
    return Results.Ok(r);
});

// Шаг, который нельзя проверить по HTTP (юнит-тесты и README), ученик отмечает сам
api.MapPost("/project/step/{id}/done", (string id, ProjectDoneRequest req, ContentService content, ProgressService progress) =>
{
    var s = content.GetStep(id);
    if (s == null || !s.Manual) return Results.NotFound();
    progress.Update(pd =>
    {
        if (req.Done) pd.Problems[id] = new ProblemProgress { Status = "solved", BestScore = 100, SolvedAt = DateTime.Now };
        else pd.Problems.Remove(id);
    });
    return Results.Ok();
});

api.MapGet("/lesson/{id}", (string id, ContentService content, ProgressService progress) =>
{
    var l = content.GetLesson(id);
    if (l == null) return Results.NotFound();
    var draft = progress.Read(pd => pd.Drafts.GetValueOrDefault("l:" + id));
    var solvedLc = progress.Read(pd => pd.LeetcodeSolved.ToHashSet());
    return Results.Ok(new
    {
        l.Id, l.Title, l.Md, l.Links, starter = l.Starter, l.Lang, draft, module = content.ModuleOf(id),
        leetcode = l.Leetcode.Select(x => new { x.Num, x.Title, x.Slug, x.Difficulty, x.Url, solved = solvedLc.Contains(x.Num) }),
    });
});

api.MapPost("/lesson/{id}/read", (string id, ProgressService progress) =>
{
    progress.Update(pd => pd.LessonsRead.Add(id));
    return Results.Ok();
});

api.MapGet("/problem/{id}", (string id, ContentService content, ProgressService progress) =>
{
    var p = content.GetProblem(id);
    if (p == null) return Results.NotFound();
    return progress.Read(pd =>
    {
        pd.Problems.TryGetValue(id, out var pp);
        var samples = p.Tests.Where(t => t.Sample).ToList();
        return Results.Ok(new
        {
            p.Id, p.Title, p.Difficulty, p.Statement, p.InputFormat, p.OutputFormat, p.Notes,
            p.Starter, p.TimeLimitMs, p.Checker, p.Kind, p.Section, p.Topic, p.Lessons, p.Leetcode, p.Constraints,
            p.Params, p.Method, p.ClassName, p.TestsSource, p.SourceUrl, p.SourceName, p.Ordered,
            testNames = p.Kind == "sql" ? p.Tests.Select(t => t.Name) : null,
            mode = p.Profile.ToString().ToLowerInvariant(),
            hintCount = p.Hints.Count,
            samples = p.IsFunctionLike
                ? samples.Select(t => (object)new { input = FunctionJudge.FormatArgs(p, t), output = FunctionJudge.Compact(t.Expected), raw = FunctionJudge.RawArgs(t) })
                : samples.Select(t => (object)new { input = t.In, output = t.Out }),
            testCount = p.Tests.Count,
            draft = pd.Drafts.GetValueOrDefault("p:" + id),
            status = pp?.Status,
            attempts = pp?.Attempts ?? 0,
            bestScore = pp?.BestScore ?? 0,
            history = pp?.History.AsEnumerable().Reverse().Take(15).Select(h => new { h.At, h.Verdict, h.Score }),
            module = content.ModuleOf(id),
        });
    });
});

api.MapGet("/problem/{id}/hint/{n:int}", (string id, int n, ContentService content) =>
{
    var p = content.GetProblem(id);
    if (p == null || n < 0 || n >= p.Hints.Count) return Results.NotFound();
    return Results.Ok(new { hint = p.Hints[n] });
});

api.MapGet("/problem/{id}/solution", (string id, ContentService content) =>
{
    var p = content.GetProblem(id);
    return p == null ? Results.NotFound() : Results.Ok(new { solution = p.Solution });
});

api.MapGet("/problem/{id}/attempt/{n:int}", (string id, int n, ProgressService progress) =>
{
    var code = progress.Read(pd => pd.Problems.TryGetValue(id, out var pp)
        ? pp.History.AsEnumerable().Reverse().Skip(n).FirstOrDefault()?.Code : null);
    return code == null ? Results.NotFound() : Results.Ok(new { code });
});

api.MapPost("/reload", (ContentService content) => { content.Reload(); return Results.Ok(); });

// ------------------------------------------------------------ Код

api.MapPost("/run", async (RunRequest req, CompilerService compiler, RunnerService runner, ContentService content, FunctionJudge fj) =>
{
    var prob = content.GetProblem(req.ProblemId);
    if (prob != null && prob.IsFunctionLike)
        return Results.Ok(new { kind = "function", result = await fj.RunCustomAsync(prob, req.Code ?? "", req.Input) });
    if (prob != null && prob.Kind == "xunit" && prob.Data)
        return Results.BadRequest("Задачи с базой проверяются через /submit");
    if (prob != null && prob.Kind == "xunit")
        return Results.Ok(new { kind = "xunit", result = await fj.JudgeAsync(prob, req.Code ?? "") });
    var compiled = compiler.Compile(req.Code, debug: req.Full != true);
    if (!compiled.Success)
        return Results.Ok(new { status = "ce", diagnostics = compiled.Diagnostics, compileMs = compiled.TimeMs });
    var dll = runner.Prepare(compiled.Assembly);
    try
    {
        var r = await runner.RunAsync(dll, req.Input ?? "", Math.Clamp(req.TimeLimitMs ?? 5000, 500, 30000));
        return Results.Ok(new
        {
            status = r.Status, stdout = r.Stdout.Length > 200_000 && req.Full != true ? r.Stdout[..200_000] + "\n... (вывод обрезан для показа, всего символов: " + r.Stdout.Length + ")" : r.Stdout, fullLength = r.Stdout.Length, stderr = r.Stderr, exitCode = r.ExitCode,
            timeMs = r.TimeMs, hint = r.Hint, diagnostics = compiled.Diagnostics, compileMs = compiled.TimeMs
        });
    }
    finally { runner.Cleanup(dll); }
});

api.MapPost("/submit", async (SubmitRequest req, ContentService content, JudgeService judge, FunctionJudge fj, SqlJudge sqlJudge, ProgressService progress) =>
{
    var p = content.GetProblem(req.ProblemId);
    if (p == null) return Results.NotFound();
    var result = p.Kind == "program" ? await judge.JudgeAsync(p, req.Code ?? "")
        : p.Kind == "sql" ? await sqlJudge.JudgeAsync(p, req.Code ?? "", content.SqlDb)
        : p.Data ? await sqlJudge.JudgeDataAsync(p, req.Code ?? "")
        : await fj.JudgeAsync(p, req.Code ?? "");
    if (result.Verdict == "SE") return Results.Ok(result);   // SQL Server недоступен: попытку не считаем
    progress.Update(pd =>
    {
        if (!pd.Problems.TryGetValue(p.Id, out var pp)) pd.Problems[p.Id] = pp = new ProblemProgress();
        pp.Attempts++;
        pp.BestScore = Math.Max(pp.BestScore, result.Score);
        if (result.Verdict == "AC" && pp.Status != "solved")
        {
            pp.Status = "solved";
            pp.SolvedAt = DateTime.Now;
        }
        pp.History.Add(new AttemptInfo { At = DateTime.Now, Verdict = result.Verdict, Score = result.Score, Code = req.Code });
        if (pp.History.Count > 30) pp.History.RemoveRange(0, pp.History.Count - 30);
        pd.Drafts["p:" + p.Id] = req.Code;
    });
    return Results.Ok(result);
});

api.MapPost("/draft", (DraftRequest req, ProgressService progress) =>
{
    if (string.IsNullOrEmpty(req.Key)) return Results.BadRequest();
    progress.Update(pd =>
    {
        if (req.Code == null) pd.Drafts.Remove(req.Key);
        else pd.Drafts[req.Key] = req.Code;
    }, saveNow: false);
    return Results.Ok();
});

api.MapGet("/draft/{key}", (string key, ProgressService progress) =>
    Results.Ok(new { code = progress.Read(pd => pd.Drafts.GetValueOrDefault(key)) }));

api.MapPost("/settings", (Dictionary<string, string> settings, ProgressService progress) =>
{
    progress.Update(pd => { foreach (var (k, v) in settings) pd.Settings[k] = v; });
    return Results.Ok();
});

// ------------------------------------------------------------ IntelliSense

api.MapPost("/complete", (CodeAtRequest req, IntelliService intelli) =>
    Results.Ok(intelli.Complete(req.Code, req.Position, ProfileOf(req.Mode))));

api.MapPost("/hover", (CodeAtRequest req, IntelliService intelli) =>
    Results.Ok(intelli.Hover(req.Code, req.Position, ProfileOf(req.Mode))));

api.MapPost("/signature", (CodeAtRequest req, IntelliService intelli) =>
    Results.Ok(intelli.Signature(req.Code, req.Position, ProfileOf(req.Mode))));

api.MapPost("/diagnostics", (CodeRequest req, IntelliService intelli) =>
    Results.Ok(intelli.Diagnostics(req.Code, ProfileOf(req.Mode))));

static CodeProfile ProfileOf(string mode) => mode switch
{
    "function" => CodeProfile.Function,
    "xunit" => CodeProfile.Xunit,
    "data" => CodeProfile.Data,
    "dataprogram" => CodeProfile.DataProgram,
    _ => CodeProfile.Program,
};

// Проверка видео на компьютере ученика: существует ли и разрешено ли встраивание
api.MapGet("/videos/status", async (string ids, VideoCheckService videos) =>
    Results.Ok(await videos.CheckAsync((ids ?? "").Split(',', StringSplitOptions.RemoveEmptyEntries).Take(20))));

api.MapGet("/info", (CompilerService compiler) => Results.Ok(new
{
    runtime = Environment.Version.ToString(),
    references = compiler.ReferenceSource,
    os = System.Runtime.InteropServices.RuntimeInformation.OSDescription,
}));

app.Lifetime.ApplicationStarted.Register(() =>
{
    Console.WriteLine();
    Console.WriteLine($"  SharpLearn запущен: {url}");
    Console.WriteLine("  Остановить: Ctrl+C");
    Console.WriteLine();
    if (!args.Contains("--no-browser") && (OperatingSystem.IsWindows() || OperatingSystem.IsMacOS()))
    {
        try { Process.Start(new ProcessStartInfo(url) { UseShellExecute = true }); } catch { }
    }
});
app.Lifetime.ApplicationStopping.Register(() => app.Services.GetRequiredService<ProgressService>().Flush());

app.Run();

record RunRequest(string Code, string Input, int? TimeLimitMs, bool? Full, string ProblemId);
record SubmitRequest(string ProblemId, string Code);
record DraftRequest(string Key, string Code);
record CodeRequest(string Code, string Mode);
record CodeAtRequest(string Code, int Position, string Mode);
record LeetcodeMark(bool Solved);
record SqlRunRequest(string Code, string ProblemId);
record ProjectDbRequest(string Action);
record ProjectDoneRequest(bool Done);
