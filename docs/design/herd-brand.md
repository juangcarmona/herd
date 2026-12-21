# Herd module identity: implementation handoff

The [brand kit](../../ui/brand/README.md) contains the production artwork. Use the
friendly H with the existing animal portraits. The platform continues to own
application typography, semantic colours, spacing and control geometry.

ControlPlane packages the five production files below and serves them through
explicit operator-only routes. The module header uses the colour mark on a cream
tile; agent portraits remain unchanged. Deployment and owner visual acceptance
remain separate from source and local verification.

## Default module header

Use the colour mark on a fixed cream tile, followed by live text using the
platform font. This is the default at compact navigation sizes. It works across
all effective themes without a media-query or theme-observer dependency.

The module link in `src/Herd.ControlPlane/wwwroot/pack.html` uses:

```html
<a class="brand herd-brand" href="#view=chat">
  <span class="herd-brand__tile">
    <img src="/operator/brand/herd-mark.svg" width="32" height="32" alt="">
  </span>
  <span>Herd</span>
</a>
```

Load `/operator/brand/brand.css` after the existing stylesheets. The link's text
provides its accessible name; the adjacent image has empty alternative text.
Keep the existing navigation destination, mobile close button and keyboard focus.
The mark is decorative inside the labelled link. If the mark is used alone in
a link, label the link `Herd` and retain empty image alternative text.
The navigation keeps the mark at 32 CSS pixels while live text scales, leaving
separate focus space for the mobile close control at 200% text size.

For a standalone heading or documentation header, use `herd-logo.svg` with
`alt="Herd"`. Use `herd-logo-dark.svg` on a dark surface. Select variants using
the platform's effective appearance, including a manual override; an operating
system media query alone cannot represent that setting. Do not recolour an
external SVG through CSS filters. The fixed cream tile remains the fallback
when the effective theme cannot be determined.

The application title remains `Herd · Your pack`. Its welcome portrait remains
Owl: `pack.js` replaces `.welcome-mark` with Owl at startup. Do not replace the
conversation speaker's portrait with the module mark. Preserve agent names,
portrait fallbacks, navigation, text-size controls and all functional copy.

## Packaging and routes

The ControlPlane integration packages only these five files:

| Source under `ui/brand/` | Packaged path under `wwwroot/brand/` | Route | Content type |
| --- | --- | --- | --- |
| `herd-mark.svg` | `herd-mark.svg` | `/operator/brand/herd-mark.svg` | `image/svg+xml` |
| `brand.css` | `brand.css` | `/operator/brand/brand.css` | `text/css` |
| `favicon.svg` | `favicon.svg` | `/operator/brand/favicon.svg` | `image/svg+xml` |
| `png/favicon-32.png` | `favicon-32.png` | `/operator/brand/favicon-32.png` | `image/png` |
| `png/apple-touch-icon.png` | `apple-touch-icon.png` | `/operator/brand/apple-touch-icon.png` | `image/png` |

Add explicit `Content` items to
`src/Herd.ControlPlane/Herd.ControlPlane.csproj`, following the existing shared
animal-asset pattern. Set both `CopyToOutputDirectory` and
`CopyToPublishDirectory` to `PreserveNewest`. For example:

```xml
<Content Include="../../ui/brand/herd-mark.svg"
         Link="wwwroot/brand/herd-mark.svg"
         CopyToOutputDirectory="PreserveNewest"
         CopyToPublishDirectory="PreserveNewest" />
```

Apply the same pattern to the other four table entries. For PNG sources, flatten
the `png/` source directory into the packaged path shown above. Do not glob the
whole brand directory: the gallery, build scripts, review and presentation sheet
are authoring material, not runtime files.

Keep each exact GET route in `src/Herd.ControlPlane/PackEndpoints.cs` using
its existing `Asset` helper for text and `Results.File` for PNGs. For example:

```csharp
app.MapGet("/operator/brand/herd-mark.svg",
    () => Asset("brand/herd-mark.svg", "image/svg+xml"));
```

Add each exact path to the static-asset bucket in
`src/Herd.ControlPlane/Program.cs`. Keep the existing operator transport, Host,
Origin and agent-UID controls. The `/operator/` prefix already participates in
those controls. Never add a request-selected filesystem path or expose the
repository directory through general static middleware.

The corresponding tags in `pack.html` are:

```html
<link rel="stylesheet" href="/operator/brand/brand.css">
<link rel="icon" type="image/svg+xml" href="/operator/brand/favicon.svg">
<link rel="icon" type="image/png" sizes="32x32" href="/operator/brand/favicon-32.png">
<link rel="apple-touch-icon" sizes="180x180" href="/operator/brand/apple-touch-icon.png">
```

The default handoff changes only the ControlPlane module header and tab icons.
Individual AgentHost pages keep their animal identity. If those pages later need
a module link, package only the required assets in
`src/Herd.AgentHost/Herd.AgentHost.csproj` and register their exact routes in its
`Program.cs`, following its existing packaged-illustration pattern.

## Acceptance checks for the integration

1. Build and publish ControlPlane; compare the five packaged files with their sources.
2. Load `/`, `/operator/pack` and `/operator/requests`. Confirm logo and icons load
   through their registered routes with the correct content types.
3. Exercise the existing operator transport regression checks, including access
   denial through the agent Unix transport and the static-asset rate bucket.
4. Check light, dark, system and manually overridden appearance. Keep each animal
   on its existing light surface. Check the compact silhouette at 16 and 24 px.
5. Check the navigation at 390 and 1440 CSS pixels, then at 200% text size.
   Verify the header, menu close button and keyboard focus remain usable.
6. Confirm the header link retains one accessible name, `Herd`, and opens the
   existing conversation view. Agent names and speaker portraits remain intact.
7. Run `python3 run/verify_skills.py`, `./run/check.sh` and `python3 run/verify_brand_browser.py`, plus the existing workspace
   and animal-icon browser qualifiers. Record the exact revision and actual results.

A preview of artwork does not prove runtime route, publish or interaction checks.
Deployment follows the repository's existing supervised process.
