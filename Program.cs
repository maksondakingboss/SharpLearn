using System.Diagnostics;
using SharpLearn.Services;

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
builder.Services.AddSingleton<IntelliService>();
builder.Services.AddSingleton<ContentService>();
builder.Services.AddSingleton<ProgressService>();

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
            lessons = m.Lessons.Select(l => new { l.Id, l.Title, read = pd.LessonsRead.Contains(l.Id) }),
            problems = m.Problems.Select(p => new
            {
                p.Id, p.Title, p.Difficulty,
                status = pd.Problems.TryGetValue(p.Id, out var pp) ? pp.Status : null,
                score = pd.Problems.TryGetValue(p.Id, out var pp2) ? pp2.BestScore : 0,
            })
        }),
        totalProblems = content.Modules.Sum(m => m.Problems.Count),
        solved = pd.Problems.Values.Count(p => p.Status == "solved"),
        settings = pd.Settings,
    });
});

api.MapGet("/lesson/{id}", (string id, ContentService content, ProgressService progress) =>
{
    var l = content.GetLesson(id);
    if (l == null) return Results.NotFound();
    var draft = progress.Read(pd => pd.Drafts.GetValueOrDefault("l:" + id));
    return Results.Ok(new { l.Id, l.Title, l.Md, l.Links, starter = l.Starter, draft, module = content.ModuleOf(id) });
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
        return Results.Ok(new
        {
            p.Id, p.Title, p.Difficulty, p.Statement, p.InputFormat, p.OutputFormat, p.Notes,
            p.Starter, p.TimeLimitMs, p.Checker,
            hintCount = p.Hints.Count,
            samples = p.Tests.Where(t => t.Sample).Select(t => new { input = t.In, output = t.Out }),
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

api.MapPost("/run", async (RunRequest req, CompilerService compiler, RunnerService runner) =>
{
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

api.MapPost("/submit", async (SubmitRequest req, ContentService content, JudgeService judge, ProgressService progress) =>
{
    var p = content.GetProblem(req.ProblemId);
    if (p == null) return Results.NotFound();
    var result = await judge.JudgeAsync(p, req.Code ?? "");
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
    Results.Ok(intelli.Complete(req.Code, req.Position)));

api.MapPost("/hover", (CodeAtRequest req, IntelliService intelli) =>
    Results.Ok(intelli.Hover(req.Code, req.Position)));

api.MapPost("/signature", (CodeAtRequest req, IntelliService intelli) =>
    Results.Ok(intelli.Signature(req.Code, req.Position)));

api.MapPost("/diagnostics", (CodeRequest req, IntelliService intelli) =>
    Results.Ok(intelli.Diagnostics(req.Code)));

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

record RunRequest(string Code, string Input, int? TimeLimitMs, bool? Full);
record SubmitRequest(string ProblemId, string Code);
record DraftRequest(string Key, string Code);
record CodeRequest(string Code);
record CodeAtRequest(string Code, int Position);
