#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 run/build_skill_catalog.py
dotnet build Herd.slnx --disable-build-servers -m:1 --nologo
dotnet run --project src/Herd.Tests --no-build
dotnet run --project tests/Herd.Platform.Tests --no-build -- .
dotnet run --project tests/Herd.NodeGateway.Tests --no-build
dotnet run --project tests/Herd.Telemetry.Tests --no-build
dotnet run --project tests/Herd.Collaboration.Tests --no-build
dotnet run --project tests/Herd.Pack.Tests --no-build -- .
python3 -m unittest discover -s src/collector -p 'test_*.py'
python3 -m unittest discover -s tests -p 'test_*.py'
python3 run/verify_skills.py
python3 run/build_skill_catalog.py --check
node_modules/.bin/arcshape validate --links
