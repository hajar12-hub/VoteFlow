#!/usr/bin/env bash
set -euo pipefail
service="${1:?usage: update-image-tag.sh SERVICE TAG}"
tag="${2:?usage: update-image-tag.sh SERVICE TAG}"
case "$service" in vote|vote-processor|worker|result) ;; *) echo "Unknown service: $service" >&2; exit 2 ;; esac
[[ "$tag" =~ ^[A-Za-z0-9_.-]+$ ]] || { echo "Invalid image tag" >&2; exit 2; }
manifest="k8s/apps.yaml"
python3 - "$manifest" "$service" "$tag" <<'PY'
import pathlib, re, sys
path, service, tag = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
text = path.read_text()
pattern = rf'(^\s*image:\s*[^\s/]+/voting/{re.escape(service)}:)[^\s]+$'
updated, count = re.subn(pattern, rf'\g<1>{tag}', text, flags=re.M)
if count != 1:
    raise SystemExit(f'Expected exactly one image for {service}; found {count}')
path.write_text(updated)
PY
git config user.name "Azure Pipelines"
git config user.email "azure-pipelines@users.noreply.github.com"
git add "$manifest"
if git diff --cached --quiet; then echo "No manifest change for $service:$tag"; exit 0; fi
git commit -m "chore(gitops): deploy ${service}:${tag}"
git push origin "HEAD:${BUILD_SOURCEBRANCHNAME:-main}"
