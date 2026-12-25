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

## Author

**Shehroz Samar** — Linux System Administrator based in Saudi Arabia, working with AWS, DevOps and Kubernetes.
[LinkedIn](https://www.linkedin.com/in/shehroz-samar-%F0%9F%87%B8%F0%9F%87%A6-a471502a4/) · [GitHub](https://github.com/ShehrozSamar)
