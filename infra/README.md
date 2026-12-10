# Infrastructure boundary

This tracked directory preserves the Lighthouse infrastructure boundary in fresh
clones. Existing Herd deployment resources remain product-owned in
[`deploy/`](../deploy/) and [`deployments/`](../deployments/); this adoption does
not move or duplicate them.

Follow the [operations runbook](../docs/operations/runbook.md) for deployment.
Keep private operator configuration, credentials and observations outside source
control. Publishing a pull request does not authorize runtime installation or
infrastructure changes.
