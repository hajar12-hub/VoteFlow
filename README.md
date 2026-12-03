# VoteFlow: Cloud-Native Voting Platform

VoteFlow is a six-component voting application: Flask vote UI → Express vote API → Redis queue → Python worker → PostgreSQL → Flask results UI. It runs locally with Docker Compose and deploys to Azure Kubernetes Service through Azure Pipelines and Argo CD GitOps. This is a learning sample, not a production election system.

## Résumé description

**VoteFlow — Cloud-Native Voting Platform** | *[Month Year] – [Month Year]*

- Built a containerized voting platform with Flask and Express services, Redis-backed vote processing, a Python worker, and PostgreSQL result persistence.
- Created Docker Compose workflows for local development and Kubernetes manifests for deploying the services to Azure Kubernetes Service.
- Implemented Azure Pipelines CI to test and build service images, push versioned images to Azure Container Registry, and update Git-tracked deployment manifests.
- Configured Argo CD to reconcile Kubernetes deployments from Git and roll out image updates; documented health checks, operations, and troubleshooting.

Replace the dates and adjust the bullets to match what you personally implemented and deployed.

## Architecture

```mermaid
flowchart LR
  Browser --> Vote[Flask vote :8080]
  Vote --> API[Express processor]
  API --> Redis[(Redis queue)]
  Redis --> Worker[Python worker]
  Worker --> DB[(PostgreSQL PVC)]
  Results[Flask results :8081] --> DB
  Pipeline[Azure Pipelines] --> ACR[Azure Container Registry]
  Pipeline --> Git[Git image tag commit]
  Git --> Argo[Argo CD]
  Argo --> AKS[AKS]
  ACR --> AKS
```

## Local run (Mac with Docker Desktop)

```bash
cd ~/devops-project-37
cp .env.example .env
# Replace POSTGRES_PASSWORD with a locally generated value before starting.
docker compose config
docker compose up --build -d
docker compose ps
curl -fsS http://localhost:8080/healthz
curl -fsS http://localhost:8081/healthz
```

Visit http://localhost:18080 to vote; choose **See results** or visit http://localhost:18081 directly. Override `VOTE_PORT` and `RESULT_PORT` in `.env` as needed. Validate the processing path:

```bash
docker compose exec redis redis-cli LLEN votes
docker compose exec postgres psql -U voting_app -d voting -c 'TABLE votes;'
docker compose logs --tail=100 vote-processor worker result
```

Votes are consumed quickly, so Redis queue length can be zero after the worker handles them. PostgreSQL uses a named volume and keeps totals across container restarts. `docker compose down -v` removes that data; use it only when intentionally resetting this local lab.

## Repository notes

The referenced Project 37 directory is a tutorial, not the source app; its README links to Docker's example app. Current upstream app languages differ from the requested languages. This project therefore implements the requested Flask/Express/Redis/Python/Postgres architecture directly. Original repo clone was attempted but GitHub fetch disconnected in this environment.

## Azure path (manual account-bound steps)

Create one resource group, ACR Basic registry, one AKS cluster on its Free management tier, and an Ubuntu VM only if you need a persistent self-hosted agent. The AKS Free tier waives the cluster management fee, but node VMs, managed disks, public IP/load balancer, outbound networking, ACR, and the VM still incur charges. ACR Basic has a fixed daily cost and includes 10 GB storage; verify the current [AKS pricing tiers](https://learn.microsoft.com/azure/aks/free-standard-pricing-tiers) and [ACR pricing](https://azure.microsoft.com/pricing/details/container-registry/) for your region and offer. Stop/delete lab resources when finished. AKS needs a supported system node size; B-series is not supported for system pools. Check SKU/region quotas before choosing a size. One D4as_v5 node is a viable starting point where available, but costs more than burstable VM sizes. Azure CLI commands (run after installing Azure CLI and logging in):

```bash
az login
az account show
az group create -n "$RESOURCE_GROUP" -l "$LOCATION"
az acr create -g "$RESOURCE_GROUP" -n "$ACR_NAME" --sku Basic
az aks create -g "$RESOURCE_GROUP" -n "$AKS_NAME" --tier free --node-count 1 --node-vm-size Standard_D4as_v5 --attach-acr "$ACR_NAME" --generate-ssh-keys
az aks get-credentials -g "$RESOURCE_GROUP" -n "$AKS_NAME"
kubectl get nodes
```

Set `RESOURCE_GROUP`, `LOCATION`, `ACR_NAME`, and `AKS_NAME` in your shell first; ACR names must be globally unique. VM size and availability vary by region/subscription. A small AKS node may not have enough capacity for every pod; inspect `kubectl describe nodes` and adjust based on actual capacity and current pricing. No Azure resource has been created by this repository setup.

The tutorial also uses an Ubuntu VM for local Compose and the self-hosted agent. You can reuse one VM to avoid paying for two:

```bash
az vm create -g "$RESOURCE_GROUP" -n voting-agent \
  --image Ubuntu2204 --size Standard_B2s \
  --admin-username azureuser --generate-ssh-keys \
  --public-ip-sku Standard --nsg-rule SSH
```

In Azure Portal, restrict the VM's inbound SSH rule to your current public IP before connecting. The VM has a separate compute/disk/public-IP cost. Shut it down/deallocate when idle; delete it with the rest of the lab when done. For a one-time local test, running Compose on your Mac avoids this VM cost entirely.

For a production-style student setup, prefer AKS kubelet managed identity with scoped ACR pull permissions. ACR's standard RBAC permission mode supports `--attach-acr`; ABAC-enabled registries require the appropriate repository-reader role instead. This repository includes an optional image pull Secret path to meet the Kubernetes exercise requirement. It creates an ACR token restricted to `content/read` on the four app repositories, stores the 30-day token in a namespace-local Secret, and keeps credentials out of Git:

```bash
export ACR_LOGIN_SERVER="$(az acr show -n "$ACR_NAME" --query loginServer -o tsv)"
export POSTGRES_PASSWORD="$(openssl rand -hex 32)"
kubectl create namespace voting --dry-run=client -o yaml | kubectl apply -f -
kubectl -n voting create secret generic voting-secrets \
  --from-literal=POSTGRES_PASSWORD="$POSTGRES_PASSWORD" --dry-run=client -o yaml | kubectl apply -f -
./scripts/create-acr-pull-secret.sh
unset POSTGRES_PASSWORD
```

The script requires `ACR_NAME` and `ACR_LOGIN_SERVER`; it needs permission to manage registry scope maps/tokens. For AKS managed identity instead, remove `imagePullSecrets` from `k8s/apps.yaml` after confirming registry access. Microsoft's AKS guidance recommends managed identity where possible ([AKS and ACR integration](https://learn.microsoft.com/azure/aks/cluster-container-registry-integration)).

## Azure DevOps CI

Import this Git repository into Azure Repos or connect Azure Pipelines to GitHub. Create a self-hosted Ubuntu agent only if needed for Docker builds. In Azure DevOps, create an agent pool, choose **New agent → Linux**, and use the current download URL shown there; the tutorial's fixed 2024 agent package version is stale. Create an agent PAT with **Agent Pools (read, manage)** scope. On the Ubuntu VM:

```bash
sudo apt-get update
sudo apt-get install -y docker.io
sudo usermod -aG docker "$USER"
mkdir -p "$HOME/azdo-agent" && cd "$HOME/azdo-agent"
# Download the current Linux x64 tarball from the Azure DevOps agent dialog.
tar -xzf vsts-agent-linux-x64-*.tar.gz
export VSTS_AGENT_INPUT_TOKEN="$AZP_AGENT_PAT"
./config.sh --unattended --url "$AZP_ORG_URL" --auth pat \
  --pool "$AGENT_POOL" --agent "$HOSTNAME" --work _work --acceptTeeEula
unset VSTS_AGENT_INPUT_TOKEN AZP_AGENT_PAT
sudo ./svc.sh install "$USER"
sudo ./svc.sh start
docker version
```

Set `AZP_AGENT_PAT`, `AZP_ORG_URL` (for example `https://dev.azure.com/ORG`), and `AGENT_POOL` in the VM shell first. Log out and reconnect after the Docker group change so the agent service can access the daemon. Run the agent as a non-root user, restrict the pool to this project, and do not use the agent VM as a general-purpose host. Azure documents the [Linux self-hosted agent configuration and service commands](https://learn.microsoft.com/azure/devops/pipelines/agents/linux-agent?view=azure-devops).

Create an Azure Resource Manager service connection with least privilege for ACR push. Configure pipeline variables `AGENT_POOL`, `ACR_LOGIN_SERVER`, and `ACR_SERVICE_CONNECTION` in pipeline settings. Do not put service connection IDs, PATs, passwords, or subscription IDs into YAML.

Create four pipelines from `azure-pipelines/vote.yml`, `vote-processor.yml`, `worker.yml`, and `result.yml`. Shared template defines Build, Test and Push stages. Pipeline OAuth token must have repository contribute rights so `persistCredentials: true` can commit manifests. Enable **Allow scripts to access OAuth token** and grant the build identity `Contribute` to the manifest branch. Consider branch policies to prevent uncontrolled pipeline commits. The pipeline pushes unique `Build.BuildId` tags, then commits the new service image tag for Argo CD.

Run each pipeline once to build and push all four images before the initial Argo CD sync. Subsequent changes to a service directory trigger that service's pipeline; its successful test and push then commit just that service's image tag.

## Kubernetes and Argo CD

Before Argo CD sync, update `votingacr.azurecr.io` in `k8s/apps.yaml` to your actual ACR login server and set the repository URL in `argocd/application.yaml`. Create the password Secret separately as shown above. Install Argo CD using the pinned version you choose from the official Argo CD installation docs, then apply the Application manifest:

```bash
kubectl apply -n argocd -f argocd/application.yaml
kubectl -n voting get pods,svc,pvc
kubectl -n voting get svc vote
```

Install pinned Argo CD v3.6.3 and register a private Azure Repo using a read-only PAT:

```bash
./scripts/install-argocd.sh
export ARGOCD_REPO_URL="https://dev.azure.com/ORG/PROJECT/_git/REPO"
export ARGOCD_REPO_USERNAME="YOUR_AZURE_DEVOPS_USERNAME"
read -s ARGOCD_REPO_PASSWORD
export ARGOCD_REPO_PASSWORD
./scripts/connect-argocd-repo.sh
kubectl apply -n argocd -f argocd/application.yaml
unset ARGOCD_REPO_PASSWORD
```

Replace the placeholder `repoURL` in `argocd/application.yaml` with that same URL before applying. The script keeps the PAT in an Argo CD Secret, not Git. Use `kubectl port-forward -n argocd svc/argocd-server 8085:443` for private dashboard access; do not expose Argo CD via an unauthenticated NodePort. The [official v3.6.3 install procedure](https://github.com/argoproj/argo-cd/releases/tag/v3.6.3) is pinned in the install script. Vote has a LoadBalancer Service in AKS; wait for `EXTERNAL-IP` and browse to it. The voting frontend proxies `/results` to the internal results Service, keeping a single public application entry point. For direct results-service diagnosis, use `kubectl port-forward -n voting svc/result 8081:80`.

## GitOps tag update helper

```bash
./scripts/update-image-tag.sh vote 12345
git status --short
```

Script verifies service and tag, modifies precisely one corresponding image in `k8s/apps.yaml`, commits and pushes to the current branch. Run only in a clean CI checkout with authenticated Git push enabled. Argo CD polls the Git source and reconciles the change; automated sync and self-heal are set in the Application.

## End-to-end validation commands

```bash
# pipeline and image
az acr repository list -n "$ACR_NAME" -o table
az acr repository show-tags -n "$ACR_NAME" --repository voting/vote -o table

# GitOps and rollout
git log -1 --oneline
kubectl -n argocd get applications
kubectl -n voting rollout status deployment/vote
kubectl -n voting rollout status deployment/vote-processor
kubectl -n voting rollout status deployment/worker
kubectl -n voting rollout status deployment/result
kubectl -n voting get pods,svc,pvc

# Submit a vote through the public service (replace URL)
curl -i -X POST -d 'option=cats' http://VOTE_EXTERNAL_IP/vote
kubectl -n voting exec statefulset/postgres -- psql -U voting_app -d voting -c 'TABLE votes;'
```

## Troubleshooting

- `docker compose ps` / `docker compose logs SERVICE`: startup and dependency health.
- `docker compose exec redis redis-cli ping`: Redis should answer `PONG`.
- `docker compose exec postgres pg_isready -U voting_app -d voting`: database readiness.
- `kubectl -n voting describe pod POD` and `kubectl -n voting logs deploy/worker`: scheduling, image pull and application failures.
- `ImagePullBackOff`: verify ACR login server, AKS ACR attachment or pull secret, and tag existence.
- PVC pending: inspect `kubectl -n voting describe pvc`; check AKS storage class and quota.
- `kubectl -n argocd describe application voting-app`: Git URL, path, permissions and sync errors.
- No result update: inspect worker logs, Redis queue, Postgres readiness and DB URL Secret.

## Limitations before production

Example is intentionally compact. Redis is a single ephemeral Kubernetes pod; PostgreSQL is a single replica with a PVC but no backup/HA. Credentials in Kubernetes Secret objects are base64 encoded, not encrypted by that encoding; configure AKS secret encryption/Key Vault integration for stronger protection. Login/authentication, rate limits, vote deduplication, migrations, and election integrity are outside this learning example.
