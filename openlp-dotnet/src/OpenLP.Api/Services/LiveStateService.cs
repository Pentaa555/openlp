using OpenLP.Core.Models;

namespace OpenLP.Api.Services;

/// <summary>
/// Holds the current live presentation state. Updated by the App layer;
/// exposed read-only to the API endpoints and SignalR hub.
/// </summary>
public class LiveStateService
{
    private readonly object _lock = new();

    public IReadOnlyList<ServiceItem> ServiceItems { get; private set; } = Array.Empty<ServiceItem>();
    public int CurrentItemIndex { get; private set; } = -1;
    public int CurrentSlideIndex { get; private set; } = -1;
    public bool IsBlank { get; private set; }

    public int TotalSlides =>
        CurrentItemIndex >= 0 && CurrentItemIndex < ServiceItems.Count
            ? ServiceItems[CurrentItemIndex].Slides.Count
            : 0;

    public event Action? StateChanged;

    public void UpdateService(IReadOnlyList<ServiceItem> items)
    {
        lock (_lock) { ServiceItems = items; }
        StateChanged?.Invoke();
    }

    public void SetLiveItem(int index)
    {
        lock (_lock) { CurrentItemIndex = index; CurrentSlideIndex = 0; }
        StateChanged?.Invoke();
    }

    public void SetSlide(int index)
    {
        lock (_lock) { CurrentSlideIndex = index; }
        StateChanged?.Invoke();
    }

    public void ToggleBlank()
    {
        lock (_lock) { IsBlank = !IsBlank; }
        StateChanged?.Invoke();
    }

    public void SetBlank(bool blank)
    {
        lock (_lock) { IsBlank = blank; }
        StateChanged?.Invoke();
    }
}
