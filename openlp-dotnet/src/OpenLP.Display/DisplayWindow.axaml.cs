using Avalonia;
using Avalonia.Controls;
using Avalonia.Interactivity;
using Avalonia.Threading;
using OpenLP.Core.Models;

namespace OpenLP.Display;

/// <summary>
/// Full-screen display window that shows slide content.
/// Uses a native Avalonia TextBlock fallback (no WebView dependency).
/// DisplayEngine is attached on Loaded; the App layer drives slides via Engine.
/// </summary>
public partial class DisplayWindow : Window
{
    private readonly DisplayWindowViewModel _viewModel = new();

    public DisplayEngine Engine { get; } = new DisplayEngine();

    public DisplayWindow()
    {
        InitializeComponent();
        DataContext = _viewModel;
    }

    protected override void OnLoaded(RoutedEventArgs e)
    {
        base.OnLoaded(e);

        // Attach a script bridge that parses the JS calls from DisplayEngine
        // and updates the Avalonia UI directly (text-based fallback).
        Engine.AttachWebView(script => Dispatcher.UIThread.InvokeAsync(() =>
        {
            ParseAndApplyScript(script);
        }).GetTask());
    }

    /// <summary>
    /// Parses the JS snippets emitted by DisplayEngine and applies them
    /// to the ViewModel so the bound TextBlocks update.
    /// This is the text-based fallback for when Avalonia.WebView is unavailable.
    /// </summary>
    private void ParseAndApplyScript(string script)
    {
        if (script.Contains("showSlide("))
        {
            // Extract mainText from the JS call
            var mainText = ExtractJsStringArg(script, "mainText");
            var footerText = ExtractJsStringArg(script, "footerText");
            _viewModel.MainText = UnescapeJs(mainText);
            _viewModel.FooterText = UnescapeJs(footerText);
            _viewModel.TextOpacity = 1.0;
        }
        else if (script.Contains("setBlank("))
        {
            var blank = script.Contains("setBlank(true)");
            _viewModel.TextOpacity = blank ? 0.0 : 1.0;
        }
    }

    private static string ExtractJsStringArg(string script, string key)
    {
        var searchFor = $"{key}: '";
        var start = script.IndexOf(searchFor, StringComparison.Ordinal);
        if (start < 0) return string.Empty;
        start += searchFor.Length;
        var end = script.IndexOf("',", start, StringComparison.Ordinal);
        if (end < 0) end = script.IndexOf("'}", start, StringComparison.Ordinal);
        if (end < 0) return string.Empty;
        return script[start..end];
    }

    private static string UnescapeJs(string s) =>
        s.Replace("\\'", "'")
         .Replace("\\\\", "\\")
         .Replace("\\n", "\n");
}
