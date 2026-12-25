# Deployment

## Required decisions

Choose actual, license-reviewed model IDs, immutable model revisions and
container digests, GPU topology, a data region and retention policy, and
whether access is private or public. Do not reuse the sample credentials.

- KERALLM_USERS: JSON user-to-random-token map; never commit real keys. A value
  may be a list of up to four tokens for rotation without downtime.
- KERALLM_JWT_ISSUER (+ KERALLM_JWT_JWKS_URL, KERALLM_JWT_PUBLIC_KEY or
  KERALLM_JWT_HS256_SECRET, optional KERALLM_JWT_AUDIENCE): accept OIDC/JWT
  bearer tokens; the sub/preferred_username/email claim becomes the owner.
- DATABASE_URL: SQLite for local, managed PostgreSQL in production.
- REDIS_URL: private Redis for RQ video queue. Use ACL/TLS in production.
- MEDIA_ROOT: same shared writable path for gateway and video worker.
- Provider BASE_URLs are set by the operator; upstream real keys never reach browser.
- Internal GPU services should be reachable only from trusted workloads.
- Set VLLM_IMAGE to a tested immutable tag/digest; the compose default is the
  pinned vllm/vllm-openai:v0.36.0 tag. Use appropriate tool parser flags for the
  chosen model, for example via inference/text/scripts/serve.sh.
- Base images (python, node, postgres, redis) are pinned by tag + digest in the
  Dockerfiles and docker-compose.yml; update digests deliberately with Dependabot.
- Python dependencies install from the committed uv.lock (uv export, hashed).
  Regenerate with `uv lock` after editing pyproject.toml; CI uses
  `uv sync --frozen`.
- Schema migrations run automatically at gateway startup and are recorded in
  schema_migrations (agents/migrations.py). Back up the database before deploy;
  add a new migration instead of editing an applied one.
- Observability: KERALLM_LOG_LEVEL (JSON logs), GET /metrics (optionally guarded
  by KERALLM_METRICS_TOKEN), GET /ready, and OTEL_EXPORTER_OTLP_ENDPOINT with the
  optional `observability` extra for OpenTelemetry traces.

The Compose stack supports all GPUs for each enabled profile by default.
Pin specific GPU device IDs and choose suitable dtype, memory and batch limits
before enabling multiple profiles on one host; no GPU sizing claim is made.

Run the strict live smoke script before enabling real-user access. It consumes
GPU time, produces media, and saves temporary session data until deleted.
The script deletes the test conversation, but generated media remain.

## Kubernetes

The base kustomization has gateway/web + namespace + shared RWX PVC, a
default-deny NetworkPolicy set (DNS, web->gateway, gateway->Postgres/Redis and
public provider egress) and a web PodDisruptionBudget. Adjust the postgres/redis
pod selectors if those run outside the namespace, and give the gateway a PDB
only after scaling it to two or more replicas. Both deployments run non-root,
read-only root filesystems, RuntimeDefault seccomp, with startup/readiness/
liveness probes and no service-account token mounted.
Provide a RWX storage class, PostgreSQL, Redis, and protected ingress/TLS.
Create the secret kerallm-gateway-env from a private env file containing
DATABASE_URL, KERALLM_USERS and provider settings; do not commit the secret.
Replace the image references with built immutable images. Apply the
kustomization, then optionally add worker.yaml with a GPU node and shared PVC.
GPU HTTP servers may run inside Compose on separate GPU hosts or as private
workloads; configure their real URLs in the gateway secret.

Manual GitHub workflows publish images to GHCR and deploy web/gateway after
you supply environment protection and KUBE_CONFIG. The deployment workflow
does not create a cluster, cloud account or public ingress. Verify manifests,
image provenance, service health, and rollback on your infrastructure before
production. Vercel/ECR/Terraform provisioning were deliberately not activated
without chosen accounts and infrastructure.

## Readiness checklist

- [ ] TLS and trusted ingress with request body/rate limits
- [ ] Database and media backup/restore test
- [ ] Approved model revisions and licenses
- [ ] GPU service health/model startup and strict all-modalities smoke
- [ ] Malayalam evaluation with real held-out reviewed benchmark
- [ ] Worker crash reconciliation, cancellation and media retention
- [ ] Observability, alerting and access audit
