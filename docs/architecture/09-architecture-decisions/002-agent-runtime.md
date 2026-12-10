# ADR 002 — MAF generic AgentHost and inference profiles

Status: accepted.
Date: 2026-12-10.

Keep .NET 10 and Microsoft Agent Framework 1.28.0 from the functional baseline.
Use one AgentHost executable, strict declarative manifests and separate instructions
for Suricata, Hawk, Spider and Shepherd. MAF uses `IChatClient` and native tools;
Herd owns identity, scope, scheduling, budgets and operation policy.

Agents reference `local`, not model names or network endpoints. The gateway alone
resolves external profile configuration, owns any inference authentication and
replaces the requested profile with the permitted actual model ID. Only the real
local profile is implemented. Multiple fictional providers would add unverified
surface area. Independent processes cost some memory but enable separate lifecycle
and OS identity rather than relying solely on prompt/tool filters.
