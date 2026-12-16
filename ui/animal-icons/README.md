# Herd animal icons

Animal Pals is the owner-selected illustration reference. This directory
contains the complete 93-animal upstream collection and four Herd extensions:
97 transparent SVGs on a `0 0 64 64` viewBox, with rounded dark outlines and flat
colours. The unified workspace and AgentHost diagnostic pages use these
illustrations for known agent names. Deployment remains a separate operation.

Open `preview.html` through a static server rooted at this checkout to compare
all 93 originals, browse their individual SVG links, and compare the four new
illustrations at 144, 48, 32 and 24 pixels and on a dark background.
Run `npm ci --ignore-scripts --no-audit --no-fund` first if the installed theme
tokens are missing. For example, `python3 -m http.server 8765 --bind 127.0.0.1`
serves `/ui/animal-icons/preview.html` for a local browser.
`preview.png` is the four-animal desktop contact sheet; `catalog.png` shows all
97 illustrations. See `REVIEW.md` for revision-bound verification evidence.

The named Herd files below retain their original paths. The other 87 originals
use the upstream slug as their filename. `sources.json` inventories every file,
including all 93 unique upstream catalog IDs; its collection scope is the whole
Animal Pals pack, not only the animals currently represented by Herd agents.

| File | Origin | Intended animal |
| --- | --- | --- |
| `suricata.svg` | Animal Pals: Meerkat lookout | Suricata |
| `owl.svg` | Animal Pals: Snowy owl scout | Owl |
| `shepherd.svg` | Animal Pals: Puppy pal | Shepherd; a dog, not a breed-specific illustration |
| `beaver.svg` | Animal Pals: Beaver dam builder | Beaver / Castor |
| `fox.svg` | Animal Pals: Little fox | Fox |
| `elephant.svg` | Animal Pals: Elephant stroll | Elephant |
| `dolphin.svg` | New Herd SVG geometry | Dolphin |
| `cricket.svg` | New Herd SVG geometry | Cricket |
| `spider.svg` | New Herd SVG geometry | Spider |
| `hawk.svg` | New Herd SVG geometry | Hawk |

## Provenance and reuse

Originals were downloaded byte-for-byte from
[AssetPolish](https://www.assetpolish.com/assets/colour-animals/), checked against
the upstream catalog SHA-256 values, and retain their embedded metadata. The
[upstream licence](https://www.assetpolish.com/licenses/) dedicates this artwork
to CC0. `LICENSE.txt` preserves the upstream dedication and full terms.

The four new SVGs were authored by Codex for Herd with the originals as style
references. They are local extensions, not AssetPolish originals or endorsements.
Their CC0 dedication is recorded in `LICENSE.txt`. No raster image generator,
embedded bitmap, font, script, remote resource or runtime dependency is used.
`sources.json` distinguishes upstream and local artwork and records each file's
SHA-256. Recompute the recorded hash whenever an illustration changes.

The matching style uses dark `#26394b` outlines, usually 2 units wide, and the
original collection's blue, mint, coral, gold, violet, cream and brown palette.
Keep file names tied to animal types, not individual deployed agent instances.
The console keeps the visible animal name and uses empty image alt text when
the adjacent label already identifies it. On a dark
theme, place the transparent icon on a light semantic surface, as the preview
does: the original dark outlines and thin insect legs lose contrast directly
against the night canvas. Keep the SVG itself transparent.

## Application integration

`../agent-icons.js` maps known agent names to packaged portraits. It preserves
initials for unknown names and when an image fails to load. This mapping never
changes an agent identity, definition or grant. The seven current agents have
portraits in the directory, selected-agent details, conversation author labels,
recipient selector and compatible diagnostic navigation.

Both web hosts copy all 97 SVGs, the shared module and styles, and the CC0 license
into their build and publish output. Routes serve only packaged SVG filenames;
the operator transport boundary and bounded asset rate limit also cover these
resources. The provenance manifest is not a public application endpoint.

Run `python3 run/verify_agent_icons_browser.py` after building the solution to
exercise an owned local gateway and capture desktop previews under
`.state/animal-icon-previews/`. Set `PUPPETEER_EXECUTABLE_PATH` if the browser is
installed outside Puppeteer's default cache. The qualifier checks all 97 served
file hashes, seven portraits, sender/recipient identity, both fallbacks and
text resizing. It makes no real inference or household request.
