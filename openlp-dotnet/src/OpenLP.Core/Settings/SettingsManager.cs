using OpenLP.Core.Database;
using OpenLP.Core.Models;
using Microsoft.EntityFrameworkCore;

namespace OpenLP.Core.Settings;

public class SettingsManager
{
    private readonly OpenLpDbContext _db;
    private readonly Dictionary<string, string> _defaults = new()
    {
        ["core/display screen"] = "0",
        ["core/language"] = "en",
        ["core/recent files"] = "",
        ["api/port"] = "4316",
        ["api/enabled"] = "true",
    };

    public SettingsManager(OpenLpDbContext db)
    {
        _db = db;
    }

    public string Get(string key, string fallback = "")
    {
        var setting = _db.Settings.FirstOrDefault(s => s.Key == key);
        if (setting != null) return setting.Value;
        return _defaults.TryGetValue(key, out var def) ? def : fallback;
    }

    public T Get<T>(string key, T fallback = default!) where T : IParsable<T>
    {
        var raw = Get(key);
        return T.TryParse(raw, null, out var result) ? result : fallback;
    }

    public void Set(string key, string value)
    {
        var setting = _db.Settings.FirstOrDefault(s => s.Key == key);
        if (setting == null)
        {
            _db.Settings.Add(new Setting { Key = key, Value = value });
        }
        else
        {
            setting.Value = value;
            _db.Settings.Update(setting);
        }
        _db.SaveChanges();
    }

    public void Set<T>(string key, T value) => Set(key, value?.ToString() ?? "");
}
