using System.ComponentModel;
using System.Runtime.CompilerServices;

namespace OpenLP.Display;

/// <summary>
/// ViewModel for DisplayWindow. Holds the slide text properties
/// that are bound to the Avalonia TextBlock controls.
/// </summary>
public class DisplayWindowViewModel : INotifyPropertyChanged
{
    private string _mainText = string.Empty;
    private string _footerText = string.Empty;
    private double _textOpacity = 1.0;

    public string MainText
    {
        get => _mainText;
        set { _mainText = value; OnPropertyChanged(); }
    }

    public string FooterText
    {
        get => _footerText;
        set { _footerText = value; OnPropertyChanged(); }
    }

    public double TextOpacity
    {
        get => _textOpacity;
        set { _textOpacity = value; OnPropertyChanged(); }
    }

    public event PropertyChangedEventHandler? PropertyChanged;

    protected void OnPropertyChanged([CallerMemberName] string? propertyName = null)
        => PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(propertyName));
}
