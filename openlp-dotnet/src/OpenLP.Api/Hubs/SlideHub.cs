using Microsoft.AspNetCore.SignalR;
using OpenLP.Api.Services;

namespace OpenLP.Api.Hubs;

public class SlideHub : Hub
{
    private readonly LiveStateService _state;

    public SlideHub(LiveStateService state)
    {
        _state = state;
    }

    public override async Task OnConnectedAsync()
    {
        // Send current state to the newly connected client
        await Clients.Caller.SendAsync("stateSnapshot", new
        {
            currentItem = _state.CurrentItemIndex,
            currentSlide = _state.CurrentSlideIndex,
            isBlank = _state.IsBlank
        });
        await base.OnConnectedAsync();
    }

    // Called by server-side code (not clients) to broadcast slide changes
    public static async Task BroadcastSlideChange(IHubContext<SlideHub> hub, int itemIndex, int slideIndex)
    {
        await hub.Clients.All.SendAsync("slideChanged", new { itemIndex, slideIndex });
    }

    public static async Task BroadcastBlank(IHubContext<SlideHub> hub, bool blank)
    {
        await hub.Clients.All.SendAsync("blankChanged", new { blank });
    }
}
