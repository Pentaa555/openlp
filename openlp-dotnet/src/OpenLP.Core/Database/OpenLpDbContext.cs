using Microsoft.EntityFrameworkCore;
using OpenLP.Core.Models;

namespace OpenLP.Core.Database;

public class OpenLpDbContext : DbContext
{
    public DbSet<Setting> Settings { get; set; } = null!;
    public DbSet<Theme> Themes { get; set; } = null!;

    public OpenLpDbContext(DbContextOptions<OpenLpDbContext> options) : base(options) { }

    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        modelBuilder.Entity<Setting>(e =>
        {
            e.HasKey(s => s.Id);
            e.HasIndex(s => s.Key).IsUnique();
            e.ToTable("settings");
        });

        modelBuilder.Entity<Theme>(e =>
        {
            e.HasKey(t => t.Id);
            e.HasIndex(t => t.Name).IsUnique();
            e.ToTable("themes");
        });
    }
}
