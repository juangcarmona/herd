# Herd brand kit

![Herd identity and existing animal portraits](brand-board.png)

Herd's mark is an H made from two friendly peers joined by a gold bridge. The
faces, flat colours and dark outline belong beside the existing animal portraits.
The peers represent the group; they are not new agents or a particular species.
This kit replaces the earlier plain teal H proposal.

Herd is a module. Keep platform typography, layout, controls and semantic colours.
Use the animal illustrations for individual agents and the H for the module.
The product name is **Herd**; the drawn wordmark is lowercase **herd**.

## Production assets

All SVGs have transparent backgrounds, except the deliberately backed favicon.
The mark uses a 64 × 64 canvas; the horizontal logo uses 208 × 64. Logo lettering
is original vector geometry: there are no fonts to download, embed or license.

| Use | Light surface | Dark surface |
| --- | --- | --- |
| Colour mark, 32 px or larger | [herd-mark.svg](herd-mark.svg) | [herd-mark-dark.svg](herd-mark-dark.svg) |
| Colour horizontal logo, 48 px high or larger | [herd-logo.svg](herd-logo.svg) | [herd-logo-dark.svg](herd-logo-dark.svg) |
| One-colour mark, 32 px or larger | [herd-mark-mono.svg](herd-mark-mono.svg) | [herd-mark-reverse.svg](herd-mark-reverse.svg) |
| One-colour logo, 48 px high or larger | [herd-logo-mono.svg](herd-logo-mono.svg) | [herd-logo-reverse.svg](herd-logo-reverse.svg) |
| Compact mark, 16–31 px | [herd-mark-small.svg](herd-mark-small.svg) | [herd-mark-small-reverse.svg](herd-mark-small-reverse.svg) |
| Browser tab, either appearance | [favicon.svg](favicon.svg) | Same backed asset |

The compact silhouette removes facial details. It remains the same H rather than
a different mascot. The favicon has a cream square background for predictable
contrast in browser tabs. Minimum sizes refer to the complete image canvas.

PNG exports are provided for consumers that cannot use SVG:

| File | Dimensions | Background |
| --- | --- | --- |
| [herd-logo.png](png/herd-logo.png) | 1248 × 384 | Transparent |
| [herd-logo-dark.png](png/herd-logo-dark.png) | 1248 × 384 | Transparent |
| [herd-mark.png](png/herd-mark.png) | 512 × 512 | Transparent |
| [herd-mark-dark.png](png/herd-mark-dark.png) | 512 × 512 | Transparent |
| [favicon-32.png](png/favicon-32.png) | 32 × 32 | Cream |
| [apple-touch-icon.png](png/apple-touch-icon.png) | 180 × 180 | Cream |

## Appearance

| Colour | Value | Brand role |
| --- | --- | --- |
| Ink | `#26394B` | Outline and light-surface lettering |
| Sky | `#71C5E8` | Left peer |
| Mint | `#85CDA5` | Right peer |
| Gold | `#FFD166` | Connection |
| Cream | `#FFFAF0` | Dark-surface outline and safe image backing |

These colours come from the existing animal illustrations. They are artwork
colours, not replacements for action, success, warning or error tokens. The teal
of the first concept is not part of this final artwork.

Preserve the complete canvas, aspect ratio and stroke proportions. Leave at
least one eighth of the mark's canvas height between the image and unrelated
content. Use the supplied dark variants on dark surfaces. A permanently light
cream tile with the normal mark is the default for platform navigation: it works
with light, dark and system themes without new theme logic.

Keep the animals unchanged and retain their existing light portrait surfaces.
Do not recolour them into the logo palette, replace their faces with the H,
stretch the logo, add shadows or gradients, or animate its faces as status.
Use a separate label or status indicator for actual agent state.

## Tone

The artwork supplies the humour. Keep navigation and operational copy clear.
"Your pack" and "Message your pack…" fit the existing interface. Keep errors,
permissions, confirmations and destructive operations literal. Add no new tagline
or permanent joke to the module header. The line on the HTML preview is explanatory
presentation copy, not a product tagline.

## Implementation and source

- [Implementation handoff](../../docs/design/herd-brand.md): exact integration
  locations, packaging, theme selection and acceptance checks.
- [preview.html](preview.html): responsive local gallery beside the current animals.
- [brand-board.svg](brand-board.svg): self-contained presentation sheet.
- [brand.css](brand.css): optional, scoped module-header styles.
- [build.mjs](build.mjs): canonical original geometry and variant generation.
- [export.sh](export.sh): reproducible raster export with Node and Inkscape 1.4.
- [REVIEW.md](REVIEW.md): checks performed and remaining verification limits.
- [LICENSE.txt](LICENSE.txt): artwork provenance and CC0 terms.

Rebuild SVGs from the repository root with `node ui/brand/build.mjs`.
Rebuild SVGs and PNGs with `./ui/brand/export.sh`. Do not edit generated variants
individually. Neither build requires model inference, an image service or network.

For the HTML preview, serve the repository root with
`python3 -m http.server 8765 --bind 127.0.0.1`, then open
`http://127.0.0.1:8765/ui/brand/preview.html`. This preview needs no npm install.

ControlPlane now packages the five header/tab assets listed in the handoff and
serves them through explicit operator routes. Authoring scripts and this gallery
remain outside the runtime package. Local verification does not imply deployment
or owner visual acceptance.
