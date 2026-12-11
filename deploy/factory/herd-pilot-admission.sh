#!/bin/bash
set -euo pipefail
exec node "$(/usr/bin/dirname -- "${BASH_SOURCE[0]}")/herd-pilot-admission.mjs"
