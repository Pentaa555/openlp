using OpenLP.App.ViewModels;
using OpenLP.Core.Models;
using Xunit;

namespace OpenLP.Tests.App;

public class SlideControllerViewModelTests
{
    [Fact]
    public void LoadItem_sets_first_slide_as_current()
    {
        var vm = new SlideControllerViewModel();
        var item = MakeItem(3);

        vm.LoadItem(item);

        Assert.Equal(0, vm.CurrentSlideIndex);
        Assert.NotNull(vm.CurrentSlide);
    }

    [Fact]
    public void NextSlide_advances_index()
    {
        var vm = new SlideControllerViewModel();
        vm.LoadItem(MakeItem(3));

        vm.NextSlideCommand.Execute(null);

        Assert.Equal(1, vm.CurrentSlideIndex);
    }

    [Fact]
    public void PrevSlide_does_not_go_below_zero()
    {
        var vm = new SlideControllerViewModel();
        vm.LoadItem(MakeItem(3));

        vm.PrevSlideCommand.Execute(null);

        Assert.Equal(0, vm.CurrentSlideIndex);
    }

    [Fact]
    public void ToggleBlank_flips_IsBlank()
    {
        var vm = new SlideControllerViewModel();
        vm.LoadItem(MakeItem(1));

        vm.ToggleBlankCommand.Execute(null);
        Assert.True(vm.IsBlank);

        vm.ToggleBlankCommand.Execute(null);
        Assert.False(vm.IsBlank);
    }

    private static ServiceItemViewModel MakeItem(int slideCount)
    {
        var model = new ServiceItem
        {
            Title = "Test Item",
            PluginName = "test",
            Slides = Enumerable.Range(0, slideCount)
                .Select(i => new SlideData { Index = i, MainText = $"Slide {i}" })
                .ToList()
        };
        return new ServiceItemViewModel(model);
    }
}
