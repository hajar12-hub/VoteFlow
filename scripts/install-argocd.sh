#!/usr/bin/env bash
set -euo pipefail
version="${ARGOCD_VERSION:-v3.6.3}"
kubectl create namespace argocd --dry-run=client -o yaml | kubectl apply -f -
kubectl apply --server-side --force-conflicts -n argocd \
  -f "https://raw.githubusercontent.com/argoproj/argo-cd/${version}/manifests/install.yaml"
kubectl wait --for=condition=Available deployment --all -n argocd --timeout=10m
echo "Argo CD ${version} is installed. Use kubectl port-forward -n argocd svc/argocd-server 8085:443"
