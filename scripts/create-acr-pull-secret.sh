#!/usr/bin/env bash
set -euo pipefail
: "${ACR_NAME:?Set ACR_NAME to the registry resource name}"
: "${ACR_LOGIN_SERVER:?Set ACR_LOGIN_SERVER, for example name.azurecr.io}"
token_name="voting-aks-pull"
scope_name="voting-aks-pull-scope"
if ! az acr scope-map show --name "$scope_name" --registry "$ACR_NAME" >/dev/null 2>&1; then
  az acr scope-map create --name "$scope_name" --registry "$ACR_NAME" \
    --repository voting/vote content/read \
    --repository voting/vote-processor content/read \
    --repository voting/worker content/read \
    --repository voting/result content/read \
    --description "Read-only pull access for the voting app"
fi
if ! az acr token show --name "$token_name" --registry "$ACR_NAME" >/dev/null 2>&1; then
  az acr token create --name "$token_name" --registry "$ACR_NAME" --scope-map "$scope_name" --no-passwords
fi
pull_password="$(az acr token credential generate --name "$token_name" --registry "$ACR_NAME" --password1 --expiration-in-days 30 --query 'passwords[0].value' -o tsv)"
kubectl create namespace voting --dry-run=client -o yaml | kubectl apply -f -
kubectl -n voting create secret docker-registry acr-pull \
  --docker-server="$ACR_LOGIN_SERVER" \
  --docker-username="$token_name" \
  --docker-password="$pull_password" \
  --dry-run=client -o yaml | kubectl apply -f -
unset pull_password
echo "Created namespace-local acr-pull secret with 30-day, read-only repository scope. Rotate it before expiry."
