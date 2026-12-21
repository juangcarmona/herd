# Brand kit review

- Repository: `juangcarmona/herd`.
- Base: `02b4bc68957c1c8e55a6b1589be80415e49f51da`.
- Reviewed asset revision: `a67f26ad984ba34a846623fe64480bce95420713`.
- Reviewed tree: `5ceb0555b0be2860b79544bc923dfa2123165dba`.
- Review: author self-review using the pinned `review-pr`, `design-interfaces`
  and writing methods from the repository. This is not independent review or
  owner visual acceptance.

## Scope and findings

Reviewed all new SVGs, PNG exports, generator, export script, optional scoped
CSS, preview, licence, usage guide and implementation handoff against the request
for a simple, slightly playful module identity. Compared the mark with the
existing Suricata, Hawk, Spider, Shepherd, Cricket, Dolphin, Owl and Castor
portraits. The original animal files are unchanged.

The initial plain teal H did not share the animals' illustration language.
The final artwork uses their ink outline and sky, mint and gold palette, with
two smiling peers forming the same H silhouette. It adds no new agent identity.
The small variant removes faces below 32 px; the dark variants provide cream
outlines and lettering. The generator is the single source for all variants.

Source inspection found that the welcome mark becomes Owl in `pack.js`.
The handoff therefore targets the module-header mark and browser icons and
explicitly retains the speaker portrait. The handoff lists five production
files and exact routes, avoiding a directory glob that would ship authoring
scripts and the preview. Whitespace at the licence EOF was corrected.
No blocking asset defect remains from the author review.

## Checks performed

- `python3 run/verify_skills.py`: passed; 18 operational skills, 70 files,
  v0.2.1 source pin, and six owned engineering files.
- `node --check ui/brand/build.mjs` and `bash -n ui/brand/export.sh`: passed.
- Parsed all 12 SVGs, including the presentation sheet. Confirmed titles and
  absence of scripts, external resources, event attributes, embedded rasters
  and font text in production logos. The presentation sheet embeds the existing
  animal geometry and retains its metadata.
- Regenerated all SVGs and compared their SHA-256 values: identical output.
- Exported all six production PNGs and the presentation PNG through Inkscape 1.4.
  Checked dimensions; the four colour logo/mark PNGs have transparency and the
  tab/touch PNGs are completely opaque with the intended cream backing.
- Visually inspected the exact rendered logo and presentation sheet, including
  the existing animals, light/dark and mono/reverse variants and 16–64 px samples.
- Checked local preview image/link targets and Markdown file links.
- `git diff --check`: passed after the whitespace correction.

## Verification limits

`./run/check.sh` was attempted and stopped at foundation verification:
`lighthouse: not found`. This checkout has no npm dependencies or .NET SDK.
The full foundation, factory, product, architecture, OpenSpec, secret and runtime
gates are not certified by this session. CI must evaluate the PR revision.

The installed Chromium launcher has no browser executable. Installing the
Playwright browser was attempted but the download returned HTTP 403. The HTML
gallery therefore has no executed browser, mobile-reflow, zoom or keyboard
qualification. Its sources and local resource links were inspected. Rendered
artwork evidence comes from Inkscape, not a browser or installed application.

Application route registration, output/publish packaging, workspace interaction
and deployment are not implemented or qualified by this asset-only change. The
handoff names the files and acceptance checks for that subsequent integration.
The remaining content in the review-record commit consists only of this review.

Disposition: asset kit complete; full repository checks and owner visual review
remain pending. No runtime or deployment readiness claim is made.
