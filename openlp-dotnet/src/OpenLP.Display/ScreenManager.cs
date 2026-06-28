namespace OpenLP.Display;

public record ScreenInfo(int Index, double X, double Y, double Width, double Height, bool IsPrimary);

/// <summary>
/// Provides screen enumeration. The App layer queries this and positions
/// the DisplayWindow on the appropriate screen.
/// </summary>
public static class ScreenManager
{
    public static int DisplayScreenIndex { get; set; } = 1;

    /// <summary>
    /// Returns the screen that should be used for the display output.
    /// Falls back to primary if the configured screen index doesn't exist.
    /// </summary>
    public static ScreenInfo SelectDisplayScreen(IEnumerable<ScreenInfo> screens)
    {
        var list = screens.ToList();
        if (DisplayScreenIndex < list.Count)
            return list[DisplayScreenIndex];
        return list.FirstOrDefault(s => !s.IsPrimary) ?? list[0];
    }
}
