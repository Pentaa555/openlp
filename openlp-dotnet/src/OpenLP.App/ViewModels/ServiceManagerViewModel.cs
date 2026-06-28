using System;
using System.Collections.ObjectModel;
using System.IO.Compression;
using System.Xml.Linq;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using OpenLP.Core.Models;

namespace OpenLP.App.ViewModels;

public partial class ServiceManagerViewModel : ViewModelBase
{
    [ObservableProperty] private ServiceItemViewModel? _selectedItem;
    [ObservableProperty] private string _serviceFilePath = string.Empty;
    [ObservableProperty] private bool _isModified;

    public ObservableCollection<ServiceItemViewModel> Items { get; } = new();

    public event Action<ServiceItemViewModel>? ItemActivated;

    public void LoadFromOsz(string path)
    {
        Items.Clear();
        ServiceFilePath = path;

        using var zip = ZipFile.OpenRead(path);
        var serviceEntry = zip.GetEntry("service.osj");
        if (serviceEntry == null) return;

        using var stream = serviceEntry.Open();
        var xml = XDocument.Load(stream);

        int order = 0;
        foreach (var itemEl in xml.Descendants("serviceitem"))
        {
            var item = new ServiceItem
            {
                Title = itemEl.Attribute("title")?.Value ?? "Untitled",
                PluginName = itemEl.Attribute("name")?.Value ?? string.Empty,
                Order = order++,
                RawXml = itemEl.ToString()
            };
            Items.Add(new ServiceItemViewModel(item));
        }

        IsModified = false;
    }

    [RelayCommand]
    private void MoveUp()
    {
        if (SelectedItem == null) return;
        var idx = Items.IndexOf(SelectedItem);
        if (idx > 0) Items.Move(idx, idx - 1);
        IsModified = true;
    }

    [RelayCommand]
    private void MoveDown()
    {
        if (SelectedItem == null) return;
        var idx = Items.IndexOf(SelectedItem);
        if (idx < Items.Count - 1) Items.Move(idx, idx + 1);
        IsModified = true;
    }

    [RelayCommand]
    private void RemoveSelected()
    {
        if (SelectedItem != null)
        {
            Items.Remove(SelectedItem);
            IsModified = true;
        }
    }

    partial void OnSelectedItemChanged(ServiceItemViewModel? value)
    {
        if (value != null) ItemActivated?.Invoke(value);
    }
}
