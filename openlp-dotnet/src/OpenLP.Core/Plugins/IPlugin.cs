namespace OpenLP.Core.Plugins;

public interface IPlugin
{
    string Name { get; }
    string Version { get; }
    bool IsActive { get; set; }

    void Initialize(IServiceProvider services);
    void Shutdown();
}
