---
title: Private cloud.gov deployment of Spatial Data Catalog
description: Operator-run deployment and gateway verification for a digest-pinned container
status: draft
tier: 2
last_updated: "2026-11-30"
---

# Private cloud.gov deployment

This runbook deploys a private component behind the authenticated Obot gateway.
It does not create a public MCP application route. Commands below are proposed
operator actions, not evidence that deployment or verification has occurred.

## Target and image

- Org: `gsa-10x-prototyping`
- Space: `mcp.server.hub`
- Application/internal hostname: `mcp-usgs-spatcat`
- Approved public image: `ghcr.io/gsa-tts/mcp-server-usgs-spatcat@sha256:ac8b16bd700cbc181e1807d0671cd928d35c3a693a79019e324f7df93804e272`
- Test gateway source app: `mcp-server-hub-test`
- Production gateway source app: `mcp-server-hub`

The image's public availability was reported by the operator. Its cloud.gov
startup, architecture compatibility, and selected port remain to be verified.
Public USGS API defaults need no .env or token for ordinary public discovery.
Do not place credentials in manifests or public verification output.

## Deploy locally with the CF CLI

From this repository root, after confirming the target and deployment approval:

```bash
cf login -a https://api.fr.cloud.gov --sso
cf target -o gsa-10x-prototyping -s mcp.server.hub
cf apps
cf push -f deploy/cloudgov/manifest.yml
cf app mcp-usgs-spatcat
```

Use this Docker manifest, **not** the root `manifest.yaml` template. The container
command is retained and app.py honors the CF-assigned PORT. Initial memory is
512 MB, disk 2 GB, one instance; tune only after observed resource usage.

Inspect app routes and the CF process port before granting policy:

```bash
cf routes
cf ssh mcp-usgs-spatcat -c 'printenv PORT'
```

SSH may be unavailable under platform policy. In that case use authorized CF
process/container metadata; do not disable controls to obtain the port. The
expected port is 8080. If different, use the observed port in both policy and
catalog fixedURL. A manifest listing only an internal route is not proof that
an existing app has no old public route: inspect and remove any stale public
mapping only with separate approval.

## Gateway network policies

The catalog fixedURL specifies the destination; C2C separately grants the source
gateway permission to connect. Grant the test gateway first, using verified 8080:

```bash
cf add-network-policy mcp-server-hub-test mcp-usgs-spatcat --protocol tcp --port 8080
cf network-policies
```

After test-gateway verification and explicit production-gateway authorization:

```bash
cf add-network-policy mcp-server-hub mcp-usgs-spatcat --protocol tcp --port 8080
cf network-policies
```

Do not grant all ports or unrelated source apps. Both policies are scoped to the
target org/space above. The backend has no application authentication; these
network controls and Obot authentication/profile policy are the access boundary.
Requests to public USGS APIs cross that backend boundary; use only approved
public research inputs and review gateway rate limits and egress controls.

## Verify before calling the service ready

From an authorized gateway container, verify health without a public route:

```bash
cf ssh mcp-server-hub-test -c 'curl --fail --max-time 20 http://mcp-usgs-spatcat.apps.internal:8080/health'
```

If curl/SSH are unavailable, use an approved gateway-container HTTP client.
Check `/health` status; its current service field retains a template label and
does not identify a deployed revision. Independently record the deployed digest.

Then verify through the reconciled test vMCP:

- MCP initialization and exactly ten expected tools, with the explicit allowlist.
- A real `usgs_spatcat_search_layers` call (e.g. query `soil`, limit 1), checking
  successful data, not just a successful transport response.
- An actual external client using OAuth or a scoped API key at
  `https://<test-gateway-host>/mcp-connect/<actual-vmcp-id>`; no `/mcp` suffix.
- Unauthenticated gateway access rejected and no public backend route mapped.
- Skill discovery/resource reads for both skills and the collection reference.
  Backend Skills support does not guarantee Obot vMCP forwards it; record BLOCKED
  if the gateway lacks the required resource/extension support.
- No secret-bearing/raw upstream bodies in logs. Review sanitized startup errors
  privately if needed; do not publish full CF environment or token output.

Do not run spatial analysis as an incidental health check. Preserve observed
results in a private verification record and update the hub's service status
only after the corresponding checks pass. Production-gateway verification is
separate from test-gateway verification.

## Rollback

Retain the previously verified image digest for later releases. Roll back by
updating this manifest to that digest and pushing the reviewed manifest. For
initial deployment there is no previous release to roll back to; stopping the
app or removing its C2C policies requires explicit approval. Revert paired
catalog component/product changes together through reviewed catalog changes.
Do not deploy mutable latest tags or change visibility automatically.

AI-assisted configuration requires human review. No CI/CD changes or deployment
commands were executed by preparing this runbook.
