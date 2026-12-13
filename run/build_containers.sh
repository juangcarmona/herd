#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 run/build_skill_catalog.py
npm run build:operator
context="$PWD/.state/container-context"
mkdir -p "$context/app" .state/package/control-plane
dotnet publish src/Herd.AgentHost -c Release -o "$context/app" --nologo --disable-build-servers
dotnet publish src/Herd.ControlPlane -c Release -o .state/package/control-plane --nologo --disable-build-servers
cp run/container_agent.py run/isolate_agent.py "$context/"
cp deploy/container/Dockerfile "$context/Dockerfile"
docker build --tag "${HERD_BUILD_IMAGE:-herd-agent:local}" "$context"
dotnet build src/AppHost --nologo --disable-build-servers -m:1
