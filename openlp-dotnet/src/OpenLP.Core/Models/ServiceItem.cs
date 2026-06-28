namespace OpenLP.Core.Models;

public enum ServiceItemType
{
    Text,
    Image,
    Media,
    Command
}

public class ServiceItem
{
    public int Id { get; set; }
    public string Title { get; set; } = string.Empty;
    public ServiceItemType ItemType { get; set; }
    public string PluginName { get; set; } = string.Empty;
    public string ThemeName { get; set; } = string.Empty;
    public string Notes { get; set; } = string.Empty;
    public int Order { get; set; }
    public string RawXml { get; set; } = string.Empty;

    public List<SlideData> Slides { get; set; } = new();
}
