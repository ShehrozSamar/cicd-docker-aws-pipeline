# cicd-demo-app Helm chart

Helm chart for the demo service built by this repository's CI/CD
pipeline. It renders the same workload as the plain manifests in
[`../../k8s`](../../k8s) — Deployment, Service, optional Ingress and
HorizontalPodAutoscaler — with the same hardened defaults (non-root,
read-only root filesystem, all capabilities dropped, `/health` probes,
resource requests/limits), but every setting is a value you can
override per environment.

## Install

```bash
helm install cicd-demo-app ./helm/cicd-demo-app \
  --namespace cicd-demo --create-namespace
```

Pin the image to an immutable tag built by the pipeline for anything
beyond a demo:

```bash
helm upgrade --install cicd-demo-app ./helm/cicd-demo-app \
  --namespace cicd-demo --create-namespace \
  --set image.tag=sha-<commit>
```

## Common overrides

| Value | Default | Purpose |
| --- | --- | --- |
| `replicaCount` | `2` | Fixed replicas (used when autoscaling is off) |
| `image.repository` | `ghcr.io/shehrozsamar/cicd-demo-app` | Image built by this repo's pipeline |
| `image.tag` | `latest` | Pin `sha-<commit>` in production |
| `service.port` | `80` | Service port (container listens on `service.targetPort`, 8080) |
| `ingress.enabled` | `false` | Expose via Ingress (`ingress.hosts[0].host` defaults to `cicd-demo.example.com` — change it) |
| `autoscaling.enabled` | `true` | HPA between `autoscaling.minReplicas` (2) and `maxReplicas` (5) at 70% CPU |
| `resources` | 50m/64Mi requests, 250m/128Mi limits | Container resources |

## Validate before deploying

```bash
helm lint ./helm/cicd-demo-app
helm template cicd-demo-app ./helm/cicd-demo-app --namespace cicd-demo
```

CI does the same on every change under `helm/` (see
`.github/workflows/helm.yml`), including an ingress-enabled and an
autoscaling-disabled render.
