using CommunityToolkit.Mvvm.ComponentModel;
using OpenLP.Core.Models;

namespace OpenLP.App.ViewModels;

public partial class ServiceItemViewModel : ViewModelBase
{
    [ObservableProperty] private string _title = string.Empty;
    [ObservableProperty] private string _pluginName = string.Empty;
    [ObservableProperty] private bool _isSelected;

    public ServiceItem Model { get; }

    public ServiceItemViewModel(ServiceItem model)
    {
        Model = model;
        Title = model.Title;
        PluginName = model.PluginName;
    }
}
