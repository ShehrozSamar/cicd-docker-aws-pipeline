# CI/CD Pipeline — GitHub Actions + Docker + AWS

[![CI/CD Pipeline](https://github.com/ShehrozSamar/cicd-docker-aws-pipeline/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/ShehrozSamar/cicd-docker-aws-pipeline/actions/workflows/ci-cd.yml)

A small but complete CI/CD project: a Python web service that is **tested, containerised, security-scanned and published automatically** on every push, using GitHub Actions, Docker, Trivy, GitHub Container Registry (GHCR) and — optionally — Amazon ECR.

I built this to practise the workflow I use as a Linux System Administrator working with AWS, DevOps and Kubernetes: small service, repeatable build, image tagged with the commit SHA, health check included, nothing deployed by hand.

## How the pipeline works

```
push / pull request
        │
        ▼
┌─────────────────┐   ┌──────────────────────────────┐   ┌────────────────────┐   ┌────────────────────┐
│  1. Test        │──▶│  2. Build Docker image       │──▶│  3. Trivy scan     │──▶│  4. Publish image  │
│  unit tests     │   │  python:3.12-slim, non-root  │   │  HIGH+CRITICAL     │   │  GHCR (always)     │
│  (unittest)     │   │  HEALTHCHECK on /health      │   │  report + gate     │   │  AWS ECR (opt-in)  │
└─────────────────┘   └──────────────────────────────┘   └────────────────────┘   └────────────────────┘
```

- **Test** — unit tests run on every push and pull request. If they fail, nothing is built.
- **Build** — the Docker image is built from the `Dockerfile` (slim base, non-root user, `/health` healthcheck) and tagged with the short commit SHA, so every image is traceable to exact code. `latest` only moves on the main branch.
- **Scan** — [Trivy](https://trivy.dev/) scans the built image before anything is published. The first step reports every fixable HIGH and CRITICAL vulnerability (OS packages and libraries) in the run log; the second step is a gate that **fails the pipeline on any fixable CRITICAL**, so a vulnerable image never reaches a registry. Unfixed upstream issues are ignored — the gate only blocks on things that can actually be patched, usually by updating the base image. The action is pinned by full commit SHA, not a movable tag.
- **Publish** — on `main`, the exact image that passed the scan is pushed to GHCR. Pull requests build and scan the image but never push, so unreviewed code can't reach the registry.

## The app

A dependency-free Python service (standard library only) with two endpoints:

| Endpoint  | Response                                             |
|-----------|------------------------------------------------------|
| `/`       | Service name, version and endpoint list (JSON)       |
| `/health` | `{"status": "ok", ...}` for load balancers / probes  |

## Run it locally

```bash
docker build -t cicd-demo-app .
docker run -p 8080:8080 cicd-demo-app
curl http://localhost:8080/health
```

Without Docker:

```bash
python app/main.py
python -m unittest discover -s tests -v
```

## Deploy to Kubernetes (GitOps with ArgoCD)

The image this pipeline publishes is deployed from the manifests in
[`k8s/`](k8s/) — Namespace, Deployment (2 replicas, rolling update,
`/health` readiness/liveness probes, resource requests/limits,
non-root, read-only root filesystem), Service, Ingress and a
HorizontalPodAutoscaler (2–5 replicas at 70% CPU). CI validates these
manifests on every push (`scripts/validate_k8s.py`), so a broken
selector or probe fails the pipeline before anything is published.

With plain kubectl / Kustomize:

```bash
kubectl apply -k k8s/
kubectl -n cicd-demo get pods,svc,ingress,hpa
curl http://cicd-demo.example.com/health   # after pointing DNS + Ingress at your cluster
```

With ArgoCD (GitOps — Git is the source of truth, ArgoCD keeps the
cluster in sync and self-heals drift):

```bash
kubectl apply -f argocd/application.yaml
```

ArgoCD then watches this repo's `k8s/` path on `main` and syncs
automatically (prune + self-heal). To ship a new version, let the
pipeline publish a new image and update the image tag in
`k8s/deployment.yaml` — pin an immutable `sha-<commit>` tag in
production instead of `latest`, so a rollback is just a Git revert.

With Helm (same workload, values-driven — see
[`helm/cicd-demo-app`](helm/cicd-demo-app/)):

```bash
helm install cicd-demo-app ./helm/cicd-demo-app \
  --namespace cicd-demo --create-namespace \
  --set image.tag=sha-<commit>   # pin the image the pipeline published
```

The chart mirrors the `k8s/` defaults (2 replicas, HPA 2–5 at 70% CPU,
hardened pod security, `/health` probes) and exposes image, resources,
ingress and autoscaling as values. CI lints and renders the chart on
every change under `helm/` (`.github/workflows/helm.yml`), including
ingress-enabled and autoscaling-disabled renders.

## Publishing to AWS ECR (optional)

The workflow already contains the ECR steps; they stay skipped until enabled, so the pipeline is green with or without AWS. To turn them on:

1. Create an ECR repository, e.g. `cicd-demo-app`.
2. In this repo's **Settings → Secrets and variables → Actions**, add:
   - Secrets: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` (an IAM user/role with ECR push permissions only — never commit these to code)
   - Variables: `ENABLE_ECR_PUSH=true`, `AWS_REGION` (e.g. `me-central-1`), `ECR_REPOSITORY=cicd-demo-app`
3. Push to `main` — the same image is then also pushed to ECR, tagged with the commit SHA and `latest`, ready to deploy to ECS, EKS or EC2.

## What I practised here

- GitHub Actions jobs, dependencies between jobs, and conditional steps
- Docker image hygiene: slim base, non-root user, `.dockerignore`, healthchecks
- Immutable image tags (commit SHA) instead of relying on `latest`
- Keeping credentials in GitHub Secrets, never in the repository
- The same publish flow for GHCR and Amazon ECR
- Shifting security left: scanning the image with Trivy in CI and gating the release on fixable CRITICAL vulnerabilities, instead of finding them in production
- Kubernetes deployment with probes, resource limits, HPA autoscaling and hardened pod security, delivered GitOps-style with ArgoCD and validated in CI before publish

## Author

**Shehroz Samar** — Linux System Administrator based in Saudi Arabia, working with AWS, DevOps and Kubernetes.
[LinkedIn](https://www.linkedin.com/in/shehroz-samar-%F0%9F%87%B8%F0%9F%87%A6-a471502a4/) · [GitHub](https://github.com/ShehrozSamar)
