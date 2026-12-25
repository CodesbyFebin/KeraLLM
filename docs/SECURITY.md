# Security and privacy

Operator-issued bearer tokens are accepted only via Authorization headers.
Use unique tokens generated with cryptographically secure randomness;
a KERALLM_USERS value may hold up to four tokens per user so a token can be
rotated (add new, deploy, remove old) without downtime. OIDC/JWT access tokens
are accepted when KERALLM_JWT_ISSUER and a key source (JWKS URL, public key or
HS256 secret) are configured; signature, issuer, expiry and optional audience
are verified with PyJWT. The browser stores the active token in sessionStorage
until disconnect/tab closure. Use an HTTPS reverse proxy, CSP suitable for the
deployment, and token rotation. The gateway enforces per-user ownership and quotas.
Keep provider keys in server environments or a secret manager.

User messages, feedback and generated media are sensitive data. Restrict DB,
media and Redis access. Session deletion removes messages and feedback but
does not remove generated media, which have independent owner-scoped records.
Voice audio is passed to configured providers; transcripts and generated
speech may contain personal information. Do not use sensitive recordings
without a documented privacy/consent and deletion process.

Data governance, adversarial tool-use testing, media deletion/retention,
audit trails, malware scanning, production abuse
prevention, and jurisdiction-specific legal review are outstanding. This
document is not a DPDP compliance certification or legal opinion.
Report security issues privately to the repository owner; do not paste secrets.
