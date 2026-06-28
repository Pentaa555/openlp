using Avalonia;
using Avalonia.Controls;
using Avalonia.Controls.ApplicationLifetimes;
using Avalonia.Markup.Xaml;
using Microsoft.AspNetCore.SignalR;
using Microsoft.Extensions.DependencyInjection;
using OpenLP.Api;
using OpenLP.Api.Hubs;
using OpenLP.Api.Services;
using OpenLP.App.ViewModels;
using OpenLP.App.Views;
using OpenLP.Core.Registry;
using OpenLP.Display;
using System.Linq;

namespace OpenLP.App;

public partial class App : Application
{
    public override void Initialize()
    {
        AvaloniaXamlLoader.Load(this);
    }

    public override void OnFrameworkInitializationCompleted()
    {
        if (ApplicationLifetime is IClassicDesktopStyleApplicationLifetime desktop)
        {
            var mainVm = new MainWindowViewModel();
            var mainWindow = new MainWindow
            {
                DataContext = mainVm,
            };
            desktop.MainWindow = mainWindow;

            // Create DisplayEngine and DisplayWindow
            var displayWindow = new DisplayWindow();
            var engine = displayWindow.Engine;

            // Register in Registry so other components can access them
            Registry.Instance.Register(engine);
            Registry.Instance.Register(displayWindow);

            // Create and register LiveStateService so OpenLP.Api can read it
            var liveState = new LiveStateService();
            Registry.Instance.Register(liveState);

            // Start API server in background, sharing our LiveStateService instance
            var webApp = ApiHost.Build(System.Array.Empty<string>(), liveState);
            _ = System.Threading.Tasks.Task.Run(() => webApp.RunAsync("http://localhost:4316"));

            // Subscribe StateChanged to broadcast via SignalR
            var hubContext = webApp.Services.GetRequiredService<IHubContext<SlideHub>>();
            liveState.StateChanged += () =>
            {
                _ = SlideHub.BroadcastSlideChange(hubContext,
                    liveState.CurrentItemIndex, liveState.CurrentSlideIndex);
                _ = SlideHub.BroadcastBlank(hubContext, liveState.IsBlank);
            };

            // Wire up slide and blank events from the controller to the engine
            mainVm.SlideController.SlideChanged += slide =>
            {
                if (slide != null)
                    _ = engine.ShowSlide(slide);
            };

            mainVm.SlideController.BlankChanged += blank =>
            {
                _ = engine.SetBlank(blank);
            };

            // Wire events to LiveStateService
            mainVm.SlideController.SlideChanged += _ =>
                liveState.SetSlide(mainVm.SlideController.CurrentSlideIndex);

            mainVm.SlideController.BlankChanged += blank =>
                liveState.SetBlank(blank);

            mainVm.ServiceManager.ItemActivated += item =>
                liveState.SetLiveItem(mainVm.ServiceManager.Items.IndexOf(item));

            // Wire UpdateService: keep the REST /service/items list in sync
            mainVm.ServiceManager.Items.CollectionChanged += (_, _) =>
                liveState.UpdateService(mainVm.ServiceManager.Items.Select(i => i.Model).ToList());

            // Position DisplayWindow on the secondary screen when the window loads
            // (screens are accessible once windows are initialized)
            mainWindow.Opened += (_, _) => PositionDisplayWindow(displayWindow, mainWindow);

            // Show the display window (non-modal)
            displayWindow.Show();
        }

        base.OnFrameworkInitializationCompleted();
    }

    private static void PositionDisplayWindow(DisplayWindow displayWindow, Window mainWindow)
    {
        var screens = mainWindow.Screens;
        if (screens == null) return;

        var allScreens = screens.All
            .Select((s, i) => new ScreenInfo(
                Index: i,
                X: s.Bounds.X,
                Y: s.Bounds.Y,
                Width: s.Bounds.Width,
                Height: s.Bounds.Height,
                IsPrimary: s.IsPrimary))
            .ToList();

        if (allScreens.Count == 0) return;

        var target = ScreenManager.SelectDisplayScreen(allScreens);
        displayWindow.Position = new PixelPoint((int)target.X, (int)target.Y);
    }
}
