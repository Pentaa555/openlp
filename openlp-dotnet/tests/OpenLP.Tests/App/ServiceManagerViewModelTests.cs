using OpenLP.App.ViewModels;
using Xunit;

namespace OpenLP.Tests.App;

public class ServiceManagerViewModelTests
{
    [Fact]
    public void MoveUp_moves_selected_item_up()
    {
        var vm = new ServiceManagerViewModel();
        var a = MakeItem("A");
        var b = MakeItem("B");
        vm.Items.Add(a);
        vm.Items.Add(b);
        vm.SelectedItem = b;

        vm.MoveUpCommand.Execute(null);

        Assert.Equal("B", vm.Items[0].Title);
        Assert.Equal("A", vm.Items[1].Title);
    }

    [Fact]
    public void MoveDown_moves_selected_item_down()
    {
        var vm = new ServiceManagerViewModel();
        var a = MakeItem("A");
        var b = MakeItem("B");
        vm.Items.Add(a);
        vm.Items.Add(b);
        vm.SelectedItem = a;

        vm.MoveDownCommand.Execute(null);

        Assert.Equal("B", vm.Items[0].Title);
        Assert.Equal("A", vm.Items[1].Title);
    }

    [Fact]
    public void RemoveSelected_removes_item()
    {
        var vm = new ServiceManagerViewModel();
        var a = MakeItem("A");
        vm.Items.Add(a);
        vm.SelectedItem = a;

        vm.RemoveSelectedCommand.Execute(null);

        Assert.Empty(vm.Items);
    }

    private static ServiceItemViewModel MakeItem(string title)
    {
        var model = new OpenLP.Core.Models.ServiceItem { Title = title, PluginName = "test" };
        return new ServiceItemViewModel(model);
    }
}
