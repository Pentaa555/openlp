namespace OpenLP.Core.Models;

public enum BackgroundType
{
    Solid,
    Gradient,
    Image,
    Video,
    Transparent
}

public class Theme
{
    public int Id { get; set; }
    public string Name { get; set; } = string.Empty;
    public BackgroundType BackgroundType { get; set; }
    public string BackgroundColor { get; set; } = "#000000";
    public string BackgroundGradientStartColor { get; set; } = "#000000";
    public string BackgroundGradientEndColor { get; set; } = "#ffffff";
    public string? BackgroundImagePath { get; set; }
    public string? BackgroundVideoPath { get; set; }

    public string FontName { get; set; } = "Arial";
    public int FontSize { get; set; } = 40;
    public string FontColor { get; set; } = "#ffffff";
    public bool FontBold { get; set; }
    public bool FontItalic { get; set; }

    public string FooterFontName { get; set; } = "Arial";
    public int FooterFontSize { get; set; } = 12;
    public string FooterFontColor { get; set; } = "#ffffff";

    public bool IsDefault { get; set; }
}
