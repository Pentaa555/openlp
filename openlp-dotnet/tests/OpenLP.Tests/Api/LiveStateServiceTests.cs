using OpenLP.Api.Services;
using OpenLP.Core.Models;
using Xunit;

namespace OpenLP.Tests.Api;

public class LiveStateServiceTests
{
    private static LiveStateService Create() => new LiveStateService();

    [Fact]
    public void Initial_state_is_empty()
    {
        var svc = Create();

        Assert.Equal(-1, svc.CurrentItemIndex);
        Assert.Equal(-1, svc.CurrentSlideIndex);
        Assert.False(svc.IsBlank);
        Assert.Empty(svc.ServiceItems);
    }

    [Fact]
    public void SetLiveItem_updates_index_and_resets_slide()
    {
        var svc = Create();
        svc.UpdateService(new[] { MakeItem("A"), MakeItem("B") });

        svc.SetLiveItem(1);

        Assert.Equal(1, svc.CurrentItemIndex);
        Assert.Equal(0, svc.CurrentSlideIndex);
    }

    [Fact]
    public void SetSlide_updates_slide_index()
    {
        var svc = Create();

        svc.SetSlide(3);

        Assert.Equal(3, svc.CurrentSlideIndex);
    }

    [Fact]
    public void SetBlank_sets_IsBlank_to_given_value()
    {
        var svc = Create();

        svc.SetBlank(true);
        Assert.True(svc.IsBlank);

        svc.SetBlank(false);
        Assert.False(svc.IsBlank);
    }

    [Fact]
    public void ToggleBlank_flips_IsBlank()
    {
        var svc = Create();

        svc.ToggleBlank();
        Assert.True(svc.IsBlank);

        svc.ToggleBlank();
        Assert.False(svc.IsBlank);
    }

    [Fact]
    public void StateChanged_fires_on_SetLiveItem()
    {
        var svc = Create();
        int count = 0;
        svc.StateChanged += () => count++;

        svc.SetLiveItem(0);

        Assert.Equal(1, count);
    }

    [Fact]
    public void StateChanged_fires_on_SetSlide()
    {
        var svc = Create();
        int count = 0;
        svc.StateChanged += () => count++;

        svc.SetSlide(2);

        Assert.Equal(1, count);
    }

    [Fact]
    public void StateChanged_fires_on_SetBlank()
    {
        var svc = Create();
        int count = 0;
        svc.StateChanged += () => count++;

        svc.SetBlank(true);

        Assert.Equal(1, count);
    }

    [Fact]
    public void StateChanged_fires_on_ToggleBlank()
    {
        var svc = Create();
        int count = 0;
        svc.StateChanged += () => count++;

        svc.ToggleBlank();

        Assert.Equal(1, count);
    }

    [Fact]
    public void StateChanged_fires_on_UpdateService()
    {
        var svc = Create();
        int count = 0;
        svc.StateChanged += () => count++;

        svc.UpdateService(new[] { MakeItem("X") });

        Assert.Equal(1, count);
    }

    [Fact]
    public void TotalSlides_returns_zero_when_no_item_set()
    {
        var svc = Create();
        svc.UpdateService(new[] { MakeItem("A", slides: 3) });

        Assert.Equal(0, svc.TotalSlides);
    }

    [Fact]
    public void TotalSlides_returns_slide_count_for_current_item()
    {
        var svc = Create();
        svc.UpdateService(new[] { MakeItem("A", slides: 3), MakeItem("B", slides: 5) });

        svc.SetLiveItem(1);

        Assert.Equal(5, svc.TotalSlides);
    }

    [Fact]
    public void UpdateService_sets_ServiceItems_and_fires_StateChanged()
    {
        var svc = Create();
        int count = 0;
        svc.StateChanged += () => count++;
        var items = new[] { MakeItem("A", slides: 3), MakeItem("B", slides: 2) };

        svc.UpdateService(items);

        Assert.Equal(2, svc.ServiceItems.Count);
        Assert.Equal("A", svc.ServiceItems[0].Title);
        Assert.Equal("B", svc.ServiceItems[1].Title);
        Assert.Equal(1, count);
    }

    [Fact]
    public void TotalSlides_returns_correct_count_after_UpdateService_and_SetLiveItem()
    {
        var svc = Create();

        svc.UpdateService(new[] { MakeItem("Song", slides: 4), MakeItem("Reading", slides: 7) });
        svc.SetLiveItem(1);

        Assert.Equal(7, svc.TotalSlides);
    }

    private static ServiceItem MakeItem(string title, int slides = 2) => new ServiceItem
    {
        Title = title,
        PluginName = "test",
        Slides = Enumerable.Range(0, slides)
            .Select(i => new SlideData { Index = i, MainText = $"Slide {i}" })
            .ToList()
    };
}
