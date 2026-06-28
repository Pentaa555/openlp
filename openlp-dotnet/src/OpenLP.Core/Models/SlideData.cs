namespace OpenLP.Core.Models;

public class SlideData
{
    public int Index { get; set; }
    public string MainText { get; set; } = string.Empty;
    public string FooterText { get; set; } = string.Empty;
    public string Notes { get; set; } = string.Empty;
    public string? ImagePath { get; set; }
    public string? HtmlContent { get; set; }
    public string ThemeName { get; set; } = string.Empty;
}
