using System.Reflection;
using System.Runtime.ExceptionServices;
using System.Runtime.Loader;

namespace SharpLearn.Services;

/// <summary>
/// Режим "хозяина" для кода ученика, которому нужны SqlClient и EF Core: процесс запускается как
/// dotnet SharpLearn.dll --sl-host User.dll. Зависимости сервера уже известны рантайму (SharpLearn.deps.json),
/// поэтому сборка ученика находит Microsoft.Data.SqlClient и EF Core так же, как сам сервер.
/// </summary>
public static class UserHost
{
    public const string Flag = "--sl-host";

    public static int Run(string dllPath)
    {
        var asm = AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.GetFullPath(dllPath));
        var entry = asm.EntryPoint ?? throw new InvalidOperationException("В сборке нет точки входа");
        object result;
        try
        {
            result = entry.Invoke(null, entry.GetParameters().Length == 0 ? null : new object[] { Array.Empty<string>() });
            if (result is Task task)
            {
                task.GetAwaiter().GetResult();
                result = task.GetType().GetProperty("Result")?.GetValue(task);
            }
        }
        catch (TargetInvocationException e) when (e.InnerException != null)
        {
            // Чтобы текст ошибки был как у обычной программы: "Unhandled exception. System.X: ..."
            ExceptionDispatchInfo.Capture(e.InnerException).Throw();
            throw;
        }
        try { Console.Out.Flush(); } catch { }
        return result is int code ? code : 0;
    }
}
