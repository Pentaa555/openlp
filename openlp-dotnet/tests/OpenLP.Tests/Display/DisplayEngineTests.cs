using OpenLP.Core.Models;
using OpenLP.Display;
using Xunit;

namespace OpenLP.Tests.Display;

public class DisplayEngineTests
{
    [Fact]
    public async Task ShowSlide_invokes_executeScript_with_slide_text()
    {
        // Arrange
        var engine = new DisplayEngine();
        string? capturedScript = null;
        engine.AttachWebView(script =>
        {
            capturedScript = script;
            return Task.CompletedTask;
        });

        var slide = new SlideData
        {
            MainText = "Hello World",
            FooterText = "Footer",
            Notes = "Some notes",
            ThemeName = "Default"
        };

        // Act
        await engine.ShowSlide(slide);

        // Assert
        Assert.NotNull(capturedScript);
        Assert.Contains("Hello World", capturedScript);
    }

    [Fact]
    public async Task ShowSlide_includes_footer_text_in_script()
    {
        // Arrange
        var engine = new DisplayEngine();
        string? capturedScript = null;
        engine.AttachWebView(script =>
        {
            capturedScript = script;
            return Task.CompletedTask;
        });

        var slide = new SlideData
        {
            MainText = "Main Content",
            FooterText = "Verse 1 of 3"
        };

        // Act
        await engine.ShowSlide(slide);

        // Assert
        Assert.NotNull(capturedScript);
        Assert.Contains("Verse 1 of 3", capturedScript);
    }

    [Fact]
    public async Task ShowSlide_without_attached_webview_does_not_throw()
    {
        // Arrange
        var engine = new DisplayEngine();
        var slide = new SlideData { MainText = "Test" };

        // Act & Assert — should not throw
        await engine.ShowSlide(slide);
    }

    [Fact]
    public async Task SetBlank_true_invokes_script_with_true()
    {
        // Arrange
        var engine = new DisplayEngine();
        string? capturedScript = null;
        engine.AttachWebView(script =>
        {
            capturedScript = script;
            return Task.CompletedTask;
        });

        // Act
        await engine.SetBlank(true);

        // Assert
        Assert.NotNull(capturedScript);
        Assert.Contains("true", capturedScript);
    }

    [Fact]
    public async Task SetBlank_false_invokes_script_with_false()
    {
        // Arrange
        var engine = new DisplayEngine();
        string? capturedScript = null;
        engine.AttachWebView(script =>
        {
            capturedScript = script;
            return Task.CompletedTask;
        });

        // Act
        await engine.SetBlank(false);

        // Assert
        Assert.NotNull(capturedScript);
        Assert.Contains("false", capturedScript);
    }

    [Fact]
    public async Task ShowSlide_escapes_single_quotes_in_text()
    {
        // Arrange
        var engine = new DisplayEngine();
        string? capturedScript = null;
        engine.AttachWebView(script =>
        {
            capturedScript = script;
            return Task.CompletedTask;
        });

        var slide = new SlideData { MainText = "Don't stop" };

        // Act
        await engine.ShowSlide(slide);

        // Assert: single quote must be escaped so the JS string doesn't break
        Assert.NotNull(capturedScript);
        Assert.DoesNotContain("Don't stop", capturedScript);   // raw quote must be escaped
        Assert.Contains(@"Don\'t stop", capturedScript);
    }
}
