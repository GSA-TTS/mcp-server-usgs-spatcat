---
title: Use opt-in system trust for provider TLS
description: Preserve verified provider transport while supporting operator-managed OS trust
status: proposed
tier: 2
date: "2026-12-14"
last_updated: "2026-12-14"
decision_makers: ["Repository operator; scoped implementation approved in session"]
category: Cryptography
nist_controls: ["SC-8", "SC-17", "AC-6", "CM-3", "SA-11"]
ato_relevance: yes-boundary
risk_treatment: mitigate
related_files: ["src/spatcat_mcp/config.py", "src/spatcat_mcp/map_provider.py", "tests/test_map_provider.py", ".env.example", "docs/map-app-work.md"]
---

# Use opt-in system trust for provider TLS

## Context and Problem Statement

The issued MacBook's browser reached the provider while Python HTTPX and ordinary/
Chrome-impersonated curl-cffi failed certificate verification code 20. A local
fixed-endpoint comparison confirmed explicit certifi failed and verified OS-backed
HTTPX succeeded. This establishes a trust/chain-handling difference, not the
identity of a missing CA or proof of polygon rendering.

## Decision Drivers

- Retain peer/hostname verification and public-IP-pinned provider transport.
- Use existing operator-managed OS trust without importing certificates globally.
- Preserve default and Catalog/Analysis behavior; fail closed on unavailable trust.
- Avoid browser impersonation/native-client replacement without supporting evidence.

## Considered Options

1. Keep default trust only: known local provider failure remains.
2. Replace HTTPX with Chrome impersonation: both local modes failed identically.
3. Explicit approved CA bundle: possible but no approved bundle was supplied.
4. Provider-only opt-in system SSL context: supported by the local comparison.

## Decision Outcome

Choose option 4 for this user-approved implementation, subject to human production
review. SPATCAT_PROVIDER_TLS_TRUST accepts default (unchanged behavior) or system.
System mode constructs truststore.SSLContext(PROTOCOL_TLS_CLIENT), requires peer
and hostname checks and TLS >=1.2, passes it to the provider's HTTPX transport with
retries=0 and the existing PublicNetworkBackend. No global trust injection,
certificate import, proxy, redirect, credentials, automatic trust fallback or
Catalog/Analysis change. Unavailable system context returns sanitized failure.

truststore 0.10.5 was already locked transitively; declare the same exact version
directly because application code now imports it. No package versions upgraded.
OS trust may include managed enterprise CAs and has platform-dependent chain
handling. Operator chooses the setting; this agent does not alter Goose settings.

### Positive Consequences

- Uses trust demonstrated to work for local provider metadata without bypassing TLS.
- Existing map contract, geometry limits, source allowlist and credential isolation stay.

### Negative Consequences

- Platform/OS trust configuration affects validation; no fixed trust-root inventory.
- Trust probe success does not guarantee geometry retrieval or Goose rendering.

### Compliance Consequences

Operator/ISSO must review approved system roots and TLS implementation/FIPS status
for the target environment; no compliance certification or new impact classification
is asserted. This option uses trust, it does not manage/install trust. Production
acceptance remains separate, recorded in MAP-20/22/25.

## Links

- [Provider path](0010-use-validated-provider-query-for-first-polygon-overlay.md)
- [Tracking and verification](../map-app-work.md)
- [Local acceptance procedure](../map-app-client-smoke-test.md)
