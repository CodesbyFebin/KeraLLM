# Deployment

## Required decisions

Choose actual, license-reviewed model IDs, immutable model revisions and
container digests, GPU topology, a data region and retention policy, and
whether access is private or public. Do not reuse the sample credentials.

- KERALLM_USERS: JSON user-to-random-token map; never commit real keys.
- DATABASE_URL: SQLite for local, managed PostgreSQL in production.
- REDIS_URL: private Redis for RQ video queue. Use ACL/TLS in production.
- MEDIA_ROOT: same shared writable path for gateway and video worker.
- Provider BASE_URLs are set by the operator; upstream real keys never reach browser.
- Internal GPU services should be reachable only from trusted workloads.
- Set VLLM_IMAGE to a tested immutable tag/digest; use appropriate tool parser flags
  for the chosen model, for example via inference/text/scripts/serve.sh.

The Compose stack supports all GPUs for each enabled profile by default.
Pin specific GPU device IDs and choose suitable dtype, memory and batch limits
before enabling multiple profiles on one host; no GPU sizing claim is made.

Run the strict live smoke script before enabling real-user access. It consumes
GPU time, produces media, and saves temporary session data until deleted.
The script deletes the test conversation, but generated media remain.

## Kubernetes

The base kustomization has gateway/web + namespace + shared RWX PVC.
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
