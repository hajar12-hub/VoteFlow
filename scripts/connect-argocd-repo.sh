#!/usr/bin/env bash
set -euo pipefail
: "${ARGOCD_REPO_URL:?Set ARGOCD_REPO_URL to the HTTPS Git clone URL}"
: "${ARGOCD_REPO_USERNAME:?Set ARGOCD_REPO_USERNAME}"
: "${ARGOCD_REPO_PASSWORD:?Set a repository-read-only PAT in ARGOCD_REPO_PASSWORD}"
kubectl -n argocd create secret generic voting-app-repo \
  --from-literal=type=git \
  --from-literal=url="$ARGOCD_REPO_URL" \
  --from-literal=username="$ARGOCD_REPO_USERNAME" \
  --from-literal=password="$ARGOCD_REPO_PASSWORD" \
  --dry-run=client -o yaml | \
  kubectl label --local -f - argocd.argoproj.io/secret-type=repository -o yaml | \
  kubectl apply -f -
echo "Registered private Git repository with Argo CD."
