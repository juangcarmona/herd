# Animal icon asset review

## Initial ten-icon candidate

- Repository: `juangcarmona/herd` (GitHub ID `1491140602`).
- Base: `edb5b472476c4e499c5ed3b997159a14d226caac`.
- Reviewed asset revision: `de341ef5d941cc3e5cc387d2e5352bf35474cff1`.
- Review: author self-review using the pinned `review-pr` method from
  `juangcarmona/skills` revision `a759761f1ce17328a7b46e1836cfe2cec3510365`.
  This is not independent review or owner visual acceptance.

## Findings and corrections

The initial cricket drawing had an extra leg stroke; it was removed before the
reviewed commit. Thin dark insect legs lost contrast against the night canvas;
the dark preview now uses a light surface behind the unchanged transparent
assets. The README records this consumption rule for later console integration.
No blocking finding remains in the asset scope.

## Verification

- All ten SVGs parse, use a `0 0 64 64` viewBox, have titles, and match the
  SHA-256 values in `sources.json`. Element and attribute inspection found only
  static local geometry and metadata, with no executable or external content.
- Six upstream downloads matched the original catalog hashes byte-for-byte;
  local extensions have separate provenance. The CC0 text is included.
- Rendered Chromium inspection covered 1280-pixel desktop and 390-pixel mobile
  layouts, small icon sizes, and the dark preview with light icon surfaces.
- `git diff --check` and the final source secret scan passed.
- The complete `./run/check.sh` gate passed: foundation, factory admission,
  product, architecture, OpenSpec, source secrets and runtime verification;
  build succeeded with zero warnings/errors, 443 .NET assertions and 225 Python
  tests passed. Product validation retained 16 existing warnings and no errors.

The result is an asset proposal. Operator-console integration, deployment and
the owner's visual acceptance remain separate.

## Complete Animal Pals collection

- Reviewed revision: `c1a38ce27fced5405771199ce10b83c3ef54cee7`.
- Increment base: `9dfccbac83db79f2d1000f1f3e9aaf10a6409f34`.
- Review type: author self-review using the same pinned `review-pr` method.

The owner clarified that the whole Animal Pals collection was wanted. The
initial selection included only six originals associated with named Herd
animals. This increment adds the remaining 87 originals and retains the four
local extensions, for 97 SVGs. No existing SVG or local extension was changed.
The gallery now shows all 93 originals with individual links; `catalog.png`
shows the entire set together.

Every upstream file was checked against its publisher's catalog hash and
inspected for static SVG content. Completeness checks found 93 unique upstream
IDs and four local extensions, matching all 97 files on disk and all distinct
gallery image/link targets. The README now defines the collection scope as the
whole upstream pack, preventing confusion with the deployed agent list.

Rendered Chromium inspection covered the complete desktop contact sheet and
the mobile gallery layout. No blocking finding remains in this asset scope.
The complete `./run/check.sh` gate passed for the reviewed revision: foundation,
factory admission, product, architecture, OpenSpec, source secrets and runtime;
build completed with zero warnings/errors, all 443 .NET assertions passed, and
all 225 Python tests passed. Product validation retained its 16 existing
warnings and no errors. The final change after that revision only updates this
review record; the icon resources, gallery and manifest remain unchanged.
