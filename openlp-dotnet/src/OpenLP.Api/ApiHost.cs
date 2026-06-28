using OpenLP.Api.Hubs;
using OpenLP.Api.Services;

namespace OpenLP.Api;

/// <summary>
/// Factory that builds the ASP.NET Core web application.
/// Call <see cref="Build"/> with an existing <see cref="LiveStateService"/> instance
/// when hosting in-process inside OpenLP.App, or with null to let the DI container
/// create its own instance for standalone execution.
/// </summary>
public static class ApiHost
{
    public static WebApplication Build(string[] args, LiveStateService? sharedState = null)
    {
        var builder = WebApplication.CreateBuilder(args);

        builder.Services.AddSignalR();
        builder.Services.AddCors(o => o.AddDefaultPolicy(p =>
            p.AllowAnyOrigin().AllowAnyHeader().AllowAnyMethod()));

        if (sharedState != null)
            builder.Services.AddSingleton(sharedState);
        else
            builder.Services.AddSingleton<LiveStateService>();

        var app = builder.Build();
        app.UseCors();

        // REST API v2 — mirrors the existing Python API surface so remotes keep working
        var api = app.MapGroup("/api/v2");

        api.MapGet("/service/items", (LiveStateService state) => state.ServiceItems);

        api.MapPost("/service/items/{index:int}/live", (int index, LiveStateService state) =>
        {
            state.SetLiveItem(index);
            return Results.Ok(new { index });
        });

        api.MapGet("/controller/live/slide", (LiveStateService state) =>
            new { current = state.CurrentSlideIndex, total = state.TotalSlides });

        api.MapPost("/controller/live/slide/{index:int}", (int index, LiveStateService state) =>
        {
            state.SetSlide(index);
            return Results.Ok(new { index });
        });

        api.MapPost("/controller/live/blank", (LiveStateService state) =>
        {
            state.ToggleBlank();
            return Results.Ok(new { blank = state.IsBlank });
        });

        // SignalR hub for real-time slide updates (stage display, web remotes)
        app.MapHub<SlideHub>("/hub/slide");

        return app;
    }
}
