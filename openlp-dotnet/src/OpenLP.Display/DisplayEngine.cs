using OpenLP.Core.Models;

namespace OpenLP.Display;

/// <summary>
/// Manages slide rendering on the display window via JS bridge.
/// The WebView implementation is injected by the App layer to keep this
/// project free of Avalonia.WebView until the package stabilizes.
/// </summary>
public class DisplayEngine
{
    private Func<string, Task>? _executeScript;
    private bool _isBlank;

    public void AttachWebView(Func<string, Task> executeScript)
    {
        _executeScript = executeScript;
    }

    public async Task ShowSlide(SlideData slide)
    {
        if (_executeScript == null) return;

        var mainText = EscapeJs(slide.MainText);
        var footerText = EscapeJs(slide.FooterText);
        var notes = EscapeJs(slide.Notes);

        await _executeScript($@"
            if (typeof showSlide === 'function') {{
                showSlide({{
                    mainText: '{mainText}',
                    footerText: '{footerText}',
                    notes: '{notes}',
                    theme: '{EscapeJs(slide.ThemeName)}'
                }});
            }}
        ");
    }

    public async Task SetBlank(bool blank)
    {
        _isBlank = blank;
        if (_executeScript == null) return;
        await _executeScript($"if (typeof setBlank === 'function') setBlank({(blank ? "true" : "false")});");
    }

    public async Task SetTheme(Theme theme)
    {
        if (_executeScript == null) return;
        var json = System.Text.Json.JsonSerializer.Serialize(new
        {
            name = theme.Name,
            backgroundColor = theme.BackgroundColor,
            fontName = theme.FontName,
            fontSize = theme.FontSize,
            fontColor = theme.FontColor,
        });
        await _executeScript($"if (typeof setTheme === 'function') setTheme({json});");
    }

    private static string EscapeJs(string? s) =>
        (s ?? string.Empty)
            .Replace("\\", "\\\\")
            .Replace("'", "\\'")
            .Replace("\n", "\\n")
            .Replace("\r", "");
}
