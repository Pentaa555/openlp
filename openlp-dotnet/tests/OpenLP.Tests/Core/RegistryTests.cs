using OpenLP.Core.Registry;
using Xunit;

namespace OpenLP.Tests.Core;

public class RegistryTests
{
    public RegistryTests() => Registry.Reset();

    [Fact]
    public void Register_and_Get_returns_same_instance()
    {
        var svc = new MyService();
        Registry.Instance.Register(svc);
        Assert.Same(svc, Registry.Instance.Get<MyService>());
    }

    [Fact]
    public void Get_unregistered_throws()
    {
        Assert.Throws<InvalidOperationException>(() => Registry.Instance.Get<MyService>());
    }

    [Fact]
    public void IsRegistered_returns_false_before_registration()
    {
        Assert.False(Registry.Instance.IsRegistered<MyService>());
    }

    [Fact]
    public void GetOrDefault_returns_null_when_not_registered()
    {
        Assert.Null(Registry.Instance.GetOrDefault<MyService>());
    }

    private class MyService { }
}
