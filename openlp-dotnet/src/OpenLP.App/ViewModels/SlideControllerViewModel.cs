using System;
using System.Collections.ObjectModel;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using OpenLP.Core.Models;

namespace OpenLP.App.ViewModels;

public partial class SlideControllerViewModel : ViewModelBase
{
    [ObservableProperty] private int _currentSlideIndex = -1;
    [ObservableProperty] private bool _isLive;
    [ObservableProperty] private bool _isBlank;
    [ObservableProperty] private bool _isThemeBlank;
    [ObservableProperty] private bool _isDesktopVisible;
    [ObservableProperty] private ServiceItemViewModel? _currentItem;

    public ObservableCollection<SlideData> Slides { get; } = new();

    public SlideData? CurrentSlide =>
        CurrentSlideIndex >= 0 && CurrentSlideIndex < Slides.Count
            ? Slides[CurrentSlideIndex]
            : null;

    public event Action<SlideData?>? SlideChanged;
    public event Action<bool>? BlankChanged;

    public void LoadItem(ServiceItemViewModel item)
    {
        CurrentItem = item;
        Slides.Clear();
        foreach (var slide in item.Model.Slides)
            Slides.Add(slide);

        CurrentSlideIndex = Slides.Count > 0 ? 0 : -1;
        SlideChanged?.Invoke(CurrentSlide);
    }

    [RelayCommand(CanExecute = nameof(CanGoNext))]
    private void NextSlide()
    {
        if (CurrentSlideIndex < Slides.Count - 1)
        {
            CurrentSlideIndex++;
            SlideChanged?.Invoke(CurrentSlide);
        }
    }

    [RelayCommand(CanExecute = nameof(CanGoPrev))]
    private void PrevSlide()
    {
        if (CurrentSlideIndex > 0)
        {
            CurrentSlideIndex--;
            SlideChanged?.Invoke(CurrentSlide);
        }
    }

    private bool CanGoNext() => CurrentSlideIndex < Slides.Count - 1;
    private bool CanGoPrev() => CurrentSlideIndex > 0;

    [RelayCommand]
    private void GoLive()
    {
        IsLive = true;
        SlideChanged?.Invoke(CurrentSlide);
    }

    [RelayCommand]
    private void ToggleBlank()
    {
        IsBlank = !IsBlank;
        BlankChanged?.Invoke(IsBlank);
    }

    partial void OnCurrentSlideIndexChanged(int value)
    {
        NextSlideCommand.NotifyCanExecuteChanged();
        PrevSlideCommand.NotifyCanExecuteChanged();
    }
}
