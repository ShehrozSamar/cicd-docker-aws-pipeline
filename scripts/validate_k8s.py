#!/usr/bin/env python3
"""Validate the Kubernetes + ArgoCD manifests in this repo.

This is a lightweight structural check that runs in CI without a
cluster: every manifest must parse, carry apiVersion/kind/name, and
the cross-references that usually break a first deploy must line up
(Deployment selector == pod labels == Service selector, probes and
resources present, container runs non-root, Ingress/HPA point at the
right Service/Deployment, ArgoCD watches the k8s/ path).
"""

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_DIRS = [ROOT / "k8s", ROOT / "argocd"]

errors = []


def check(condition, message):
    if not condition:
        errors.append(message)


def load_manifests():
    docs = {}
    for directory in MANIFEST_DIRS:
        for path in sorted(directory.glob("*.yaml")):
            if path.name == "kustomization.yaml":
                continue
            for doc in yaml.safe_load_all(path.read_text()):
                if not doc:
                    continue
                kind = doc.get("kind")
                name = (doc.get("metadata") or {}).get("name")
                check(bool(doc.get("apiVersion")), f"{path.name}: missing apiVersion")
                check(bool(kind), f"{path.name}: missing kind")
                check(bool(name), f"{path.name}: missing metadata.name")
                if kind and name:
                    docs[(kind, name)] = (path.name, doc)
    return docs


def main():
    docs = load_manifests()
    for kind in ("Namespace", "Deployment", "Service", "Ingress",
                 "HorizontalPodAutoscaler", "Application"):
        check(any(k == kind for k, _ in docs), f"no {kind} manifest found")

    deployment = docs.get(("Deployment", "cicd-demo-app"), (None, {}))[1]
    service = docs.get(("Service", "cicd-demo-app"), (None, {}))[1]
    ingress = docs.get(("Ingress", "cicd-demo-app"), (None, {}))[1]
    hpa = docs.get(("HorizontalPodAutoscaler", "cicd-demo-app"), (None, {}))[1]
    app = docs.get(("Application", "cicd-demo-app"), (None, {}))[1]

    spec = deployment.get("spec") or {}
    template = spec.get("template") or {}
    pod_labels = (template.get("metadata") or {}).get("labels") or {}
    selector = (spec.get("selector") or {}).get("matchLabels") or {}
    check(bool(selector) and all(pod_labels.get(k) == v for k, v in selector.items()),
          "Deployment selector does not match pod template labels")

    svc_selector = (service.get("spec") or {}).get("selector") or {}
    check(bool(svc_selector) and all(pod_labels.get(k) == v for k, v in svc_selector.items()),
          "Service selector does not match pod template labels")

    pod_spec = template.get("spec") or {}
    check((pod_spec.get("securityContext") or {}).get("runAsNonRoot") is True,
          "pod securityContext must set runAsNonRoot: true")

    containers = pod_spec.get("containers") or []
    check(len(containers) == 1, "Deployment must define exactly one container")
    if containers:
        c = containers[0]
        check(str(c.get("image", "")).startswith("ghcr.io/shehrozsamar/cicd-demo-app"),
              "container image must be the GHCR image this pipeline publishes")
        for probe in ("readinessProbe", "livenessProbe"):
            path = (((c.get(probe) or {}).get("httpGet") or {}).get("path"))
            check(path == "/health", f"{probe} must probe /health")
        resources = c.get("resources") or {}
        check(bool(resources.get("requests")) and bool(resources.get("limits")),
              "container must set resource requests and limits")
        check((c.get("securityContext") or {}).get("allowPrivilegeEscalation") is False,
              "container must set allowPrivilegeEscalation: false")

    rules = (ingress.get("spec") or {}).get("rules") or []
    backends = [
        p["backend"]["service"]["name"]
        for r in rules for p in ((r.get("http") or {}).get("paths") or [])
    ]
    check(backends == ["cicd-demo-app"], "Ingress must route to the cicd-demo-app Service")

    target = (hpa.get("spec") or {}).get("scaleTargetRef") or {}
    check(target.get("kind") == "Deployment" and target.get("name") == "cicd-demo-app",
          "HPA must scale the cicd-demo-app Deployment")

    source = (app.get("spec") or {}).get("source") or {}
    check(source.get("path") == "k8s", "ArgoCD Application must sync the k8s/ path")
    check("cicd-docker-aws-pipeline" in str(source.get("repoURL", "")),
          "ArgoCD Application must watch this repository")
    automated = ((app.get("spec") or {}).get("syncPolicy") or {}).get("automated") or {}
    check(automated.get("prune") is True and automated.get("selfHeal") is True,
          "ArgoCD automated sync must enable prune and selfHeal")

    if errors:
        print("Kubernetes manifest validation FAILED:")
        for error in errors:
            print(f"  - {error}")
        return 1
    print(f"Kubernetes manifests OK: {len(docs)} resources validated "
          "(Namespace, Deployment, Service, Ingress, HPA, ArgoCD Application).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
