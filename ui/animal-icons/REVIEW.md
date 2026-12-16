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

## Agent workspace integration after PRs 44 and 45

- Rebase base: `5f911e725d30e18db50c979769de6e82055c872f`, including the unified
  workspace in PR #44 and the authorization-return correction in PR #45.
- Reviewed implementation: `fce5933def4eef35ab33fa8a9aea257eba06f99d`.
- Review type: author self-review using the pinned `review-pr` method. Earlier
  entries retain their historical, pre-rebase revision identifiers.

The seven existing agent names now resolve to portraits in the agent directory,
selected-agent details, conversation author labels, recipient selector and
diagnostic navigation. A shared module preserves initials for unknown names and
failed image loads. Visible names, state text, routing, drafts and grants retain
their existing roles. Light portrait surfaces preserve leg and outline contrast
within both application themes.

Static routes are registered from packaged SVG filenames rather than request
paths. Source inspection verified that the operator origin checks, Unix-peer
denial and bounded static-asset bucket cover these routes. The existing
transport regression test now covers the module, stylesheet, license and an SVG,
and refuses unpublished files. No blocking finding remains in the reviewed UI,
packaging and static-route scope.

Verification on this implementation:

- `./run/check.sh`: passed; zero build warnings/errors, 443 .NET assertions and
  226 Python tests. Product validation retained 16 existing warnings and no errors.
- `run/verify_workspace_browser.py`: passed with conversations enabled and
  disabled, including navigation, retained records, drafts and appearance.
- `run/verify_agent_icons_browser.py`: passed; seven matching portraits, all 97
  served SVG hashes, speaker/recipient identity, unknown-name and failed-image
  fallbacks, and chat text resizing at 1440, 1920 and 390 pixels. Desktop captures
  use 1600 pixels. Both light and dark screenshots were inspected.
- Debug publish without rebuild: both ControlPlane and AgentHost outputs
  contained all 97 matching SVG hashes, shared module/styles and the CC0 license.
- The browser qualifier used an owned temporary gateway and synthetic records;
  it made zero real model, household or infrastructure requests.

The saved screenshots show that local fixture, not an installed deployment:

| Desktop capture | SHA-256 |
| --- | --- |
| [Agent directory, light](../../docs/design/previews/animal-icons-agents-desktop.png) | `07ef650fc646fa03e7db5fb4b59524d1fbe30c8d02f4c63ad09a1a7926209d7a` |
| [Conversation, dark](../../docs/design/previews/animal-icons-conversation-desktop.png) | `00f188221b121b923523d9b09141dbfbdfd1bde3210cb9d1d8c1a209c3163b1e` |

The follow-up evidence commit only adds these screenshots and this review entry.
Deployment and the owner's visual acceptance remain separate.

## Pre-merge container build correction

The owner approved the desktop previews and requested PR creation and merge.
PR #46's two verification attempts on `8e6cc62` passed `./run/check.sh` but
failed before the collaboration journey: Ubuntu HTTP downloads first returned
404 for Python packages, then an index-size mismatch. The container Dockerfile
now uses the same official Ubuntu sources over HTTPS and fails if any index
cannot be refreshed. Package signatures, the pinned base image, installation,
container identities and isolation settings retain their existing contracts.

Author self-review with the pinned `review-pr` method covered this build-only
correction against `8e6cc62`; no blocking finding remained in that diff. A clean
temporary build from the exact pinned base fetched verified indexes and installed
Python 3.12.3 successfully over HTTPS. This records the bounded process
improvement from the CI failure; full candidate CI remains required before merge.
