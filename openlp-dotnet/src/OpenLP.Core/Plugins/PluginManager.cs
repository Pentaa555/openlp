using System.Reflection;

namespace OpenLP.Core.Plugins;

public class PluginManager
{
    private readonly List<IPlugin> _plugins = new();
    private readonly IServiceProvider _services;

    public PluginManager(IServiceProvider services)
    {
        _services = services;
    }

    public IReadOnlyList<IPlugin> Plugins => _plugins.AsReadOnly();

    public void LoadFromAssembly(Assembly assembly)
    {
        var pluginTypes = assembly.GetTypes()
            .Where(t => typeof(IPlugin).IsAssignableFrom(t) && !t.IsAbstract && !t.IsInterface);

        foreach (var type in pluginTypes)
        {
            if (Activator.CreateInstance(type) is IPlugin plugin)
            {
                plugin.Initialize(_services);
                _plugins.Add(plugin);
            }
        }
    }

    public T? GetPlugin<T>() where T : class, IPlugin =>
        _plugins.OfType<T>().FirstOrDefault();

    public void ShutdownAll()
    {
        foreach (var plugin in _plugins)
            plugin.Shutdown();
    }
}
