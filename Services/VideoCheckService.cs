using System.Collections.Concurrent;
using System.Net;
using System.Text.RegularExpressions;

namespace SharpLearn.Services;

/// <summary>
/// Проверяет ролики YouTube через официальный oEmbed:
/// 200 = можно встроить, 401/403 = автор запретил встраивание, 400/404 = ролик удален или скрыт.
/// Результат кешируется до перезапуска.
/// </summary>
public sealed class VideoCheckService
{
    static readonly Regex IdRx = new(@"^[\w-]{6,20}$", RegexOptions.Compiled);
    readonly ConcurrentDictionary<string, string> _cache = new();
    readonly HttpClient _http = new() { Timeout = TimeSpan.FromSeconds(6) };

    public async Task<Dictionary<string, string>> CheckAsync(IEnumerable<string> ids)
    {
        var list = ids.Where(id => IdRx.IsMatch(id)).Distinct().ToList();
        var results = await Task.WhenAll(list.Select(async id => (id, status: await CheckOne(id))));
        return results.ToDictionary(x => x.id, x => x.status);
    }

    async Task<string> CheckOne(string id)
    {
        if (_cache.TryGetValue(id, out var cached)) return cached;
        string status;
        try
        {
            var url = $"https://www.youtube.com/oembed?format=json&url=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3D{id}";
            using var resp = await _http.GetAsync(url);
            status = resp.StatusCode switch
            {
                HttpStatusCode.OK => "ok",
                HttpStatusCode.Unauthorized or HttpStatusCode.Forbidden => "noembed",
                HttpStatusCode.NotFound or HttpStatusCode.BadRequest => "missing",
                _ => "unknown",
            };
        }
        catch
        {
            return "unknown"; // нет интернета: не кешируем
        }
        _cache[id] = status;
        return status;
    }
}
