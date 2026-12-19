# Security policy

KeraLLM is a pre-release application and toolkit. Security fixes target the
current `main` branch. No stable checkpoint release or guaranteed response SLA
is implied.

## Report a vulnerability privately

Use GitHub's [private vulnerability reporting form](https://github.com/CodesbyFebin/KeraLLM/security/advisories/new)
when enabled. If the form is unavailable, contact the repository owner through
the [maintainer profile](https://github.com/CodesbyFebin); if no private channel
is listed, open a public issue **requesting a private contact only**. Do not
include the vulnerability, credentials, exploit payloads or personal data in
that issue. Do not post a vulnerability as a public issue or pull request.

Provide affected commit/version, component, environment, a minimal reproducible
description, impact and suggested mitigation if known. Use synthetic data and
a deployment you own or have permission to test. Never test other users'
accounts, public infrastructure or private records without authorization.

Maintainers will triage reports as capacity permits, coordinate fixes and
disclosure with reporters, and distinguish confirmed impact from hypotheses.
Please allow time for remediation before disclosure.

## Operational boundary

Never commit tokens, provider keys, private datasets or model weights without
permission. Use HTTPS, owner-scoped authorization, restricted storage, and
explicit cloud consent. KeraLLM does not claim independent security
certification. See [technical security and privacy](docs/SECURITY.md) and
[deployment](docs/DEPLOYMENT.md) for limitations and operator requirements.
