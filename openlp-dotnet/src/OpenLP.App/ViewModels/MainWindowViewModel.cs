using CommunityToolkit.Mvvm.ComponentModel;

namespace OpenLP.App.ViewModels;

public partial class MainWindowViewModel : ViewModelBase
{
    public ServiceManagerViewModel ServiceManager { get; } = new();
    public SlideControllerViewModel SlideController { get; } = new();

    [ObservableProperty] private string _title = "OpenLP";

    public MainWindowViewModel()
    {
        ServiceManager.ItemActivated += item => SlideController.LoadItem(item);
    }
}
