# Code signing options (evaluated 2026-12-15, not yet enabled)

Release binaries are currently **unsigned**; SmartScreen may warn on
first launch. No self-signed/fake certificate will ever be used.

| Option | Cost | Eligibility | Notes |
|---|---|---|---|
| SignPath Foundation | Free | OSI-licensed OSS, public repo, maintained, already released in signed form; application + review | OV cert in their HSM; signing via their pipeline/API; reputation still builds with downloads. Our repo is currently private — must be public to qualify. |
| Azure Trusted/Artifact Signing | ~$9.99/mo Basic | Individuals: US/Canada only. Organisations: limited countries, identity verification, paid Azure subscription | Microsoft-managed, CI-friendly. Likely blocked for an India-based individual. |
| Purchased OV certificate | ~$100-400/yr | Worldwide, individual or company | Key must live on hardware token/cloud HSM since 2023; SmartScreen reputation builds over downloads. Certum Open Source is the cheaper end. |
| Purchased EV certificate | ~$250-700/yr | Company validation + token/HSM | Since 2024 EV no longer grants instant SmartScreen reputation; premium not justified. |

## Recommendation
1. Make the repo public, then apply to **SignPath Foundation** (free,
   fits an Apache-2.0 project built in GitHub Actions).
2. If rejected/too slow, buy a **Certum Open Source / OV** certificate
   with cloud signing and wire it into CI.
3. Skip EV (no SmartScreen advantage anymore) and Azure (eligibility).

## What the owner must do to start
- Decide public visibility for roventis/rea-video-studio.
- Apply at signpath.org with the repo + release links; enable MFA.
- Add the issued signing credentials as GitHub Actions secrets
  (`SIGNING_ENABLED=true` + provider secrets). The workflow's signing
  step is present but disabled until then; release notes keep the
  unsigned disclosure while signing is off.
