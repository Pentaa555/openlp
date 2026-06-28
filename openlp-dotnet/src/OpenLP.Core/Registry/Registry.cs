namespace OpenLP.Core.Registry;

public sealed class Registry
{
    private static Registry? _instance;
    private readonly Dictionary<string, object> _services = new();

    private Registry() { }

    public static Registry Instance => _instance ??= new Registry();

    public void Register<T>(T service) where T : class =>
        _services[typeof(T).FullName!] = service;

    public void Register(string key, object service) =>
        _services[key] = service;

    public T Get<T>() where T : class =>
        _services.TryGetValue(typeof(T).FullName!, out var s)
            ? (T)s
            : throw new InvalidOperationException($"Service '{typeof(T).Name}' not registered.");

    public T? GetOrDefault<T>() where T : class =>
        _services.TryGetValue(typeof(T).FullName!, out var s) ? (T)s : null;

    public bool IsRegistered<T>() where T : class =>
        _services.ContainsKey(typeof(T).FullName!);

    public static void Reset() => _instance = null;
}
