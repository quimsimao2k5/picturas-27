#!/usr/bin/env bash
# Runs PictuRAS on a Google Compute Engine VM that is only on while in use.
#
#   cloud/picturas-vm.sh setup    create project, network, budget alert and VM (once)
#   cloud/picturas-vm.sh up       start the VM, send the code, run the app, open the tunnel
#   cloud/picturas-vm.sh deploy   send the code and rebuild what changed (VM already on)
#   cloud/picturas-vm.sh tunnel   only open the tunnel to https://localhost:8080
#   cloud/picturas-vm.sh ssh      open a shell on the VM (or run: ssh "<command>")
#   cloud/picturas-vm.sh status   show whether the VM is on
#   cloud/picturas-vm.sh down     stop the VM (keeps the disk and all data)
#   cloud/picturas-vm.sh destroy  delete the VM and its disk
#
# Settings come from cloud/.env (git-ignored), see cloud/.env.example.
# The active gcloud project is never used nor changed.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(dirname "$HERE")"

die() { echo "error: $*" >&2; exit 1; }
log() { echo "==> $*"; }

# rsync calls this script back as its remote shell: <script> __rsh <host> <command...>
# Without NumPy, gcloud limits uploads through the tunnel to about 2 MB/s
use_numpy() {
  local venv="${XDG_CACHE_HOME:-$HOME/.cache}/picturas-vm/venv"
  if [[ ! -e "$venv/ready" ]]; then
    log "Preparing a faster tunnel (once)" >&2
    { python3 -m venv "$venv" && "$venv/bin/pip" install -q numpy && touch "$venv/ready"; } >/dev/null 2>&1 ||
      { echo "warning: NumPy could not be installed, uploads will be slower" >&2; return 0; }
  fi
  export CLOUDSDK_PYTHON="$venv/bin/python3" CLOUDSDK_PYTHON_SITEPACKAGES=1
}
case "${1:-}" in up | deploy | tunnel | ssh) use_numpy ;; esac

if [[ "${1:-}" == "__rsh" ]]; then
  shift 2
  exec gcloud compute ssh "$VM_NAME" --tunnel-through-iap --quiet --command "$*"
fi

[[ -f "$HERE/.env" ]] || die "cloud/.env not found, copy cloud/.env.example"
set -a
# shellcheck disable=SC1091
source "$HERE/.env"
: "${PROJECT_ID:?set it in cloud/.env}" "${BILLING_ACCOUNT:?set it in cloud/.env}"
: "${ORGANIZATION_ID:=}" "${ZONE:=europe-west1-c}" "${VM_NAME:=picturas}"
: "${MACHINE_TYPE:=e2-standard-4}" "${DISK_GB:=80}" "${BUDGET:=25USD}"
: "${IDLE_MINUTES:=60}" "${MAX_RUN:=12h}"
CLOUDSDK_CORE_PROJECT="$PROJECT_ID"
CLOUDSDK_COMPUTE_ZONE="$ZONE"
set +a

NETWORK=picturas-net
REMOTE_DIR=picturas-27

vm_status() { gcloud compute instances describe "$VM_NAME" --format='value(status)'; }
remote() { gcloud compute ssh "$VM_NAME" --tunnel-through-iap --quiet --command "$1" </dev/null; }

setup() {
  log "Project $PROJECT_ID"
  if ! gcloud projects describe "$PROJECT_ID" >/dev/null 2>&1; then
    gcloud projects create "$PROJECT_ID" --name="PictuRAS" \
      ${ORGANIZATION_ID:+--organization="$ORGANIZATION_ID"}
  fi

  log "Billing account $BILLING_ACCOUNT"
  gcloud billing projects link "$PROJECT_ID" --billing-account="$BILLING_ACCOUNT" >/dev/null
  local linked
  linked="$(gcloud billing projects describe "$PROJECT_ID" --format='value(billingAccountName)')"
  [[ "$linked" == "billingAccounts/$BILLING_ACCOUNT" ]] ||
    die "project is billed to '$linked', not to $BILLING_ACCOUNT"

  log "APIs"
  gcloud services enable compute.googleapis.com iap.googleapis.com billingbudgets.googleapis.com

  # The budgets API needs a quota project, which must already exist.
  local -x CLOUDSDK_BILLING_QUOTA_PROJECT="$PROJECT_ID"
  # Credits are excluded, otherwise spending paid by the coupon would count as 0.
  log "Budget alert of $BUDGET (warns by email, does not stop spending)"
  if [[ -z "$(gcloud billing budgets list --billing-account="$BILLING_ACCOUNT" \
        --filter="displayName=$PROJECT_ID" --format='value(name)' 2>/dev/null)" ]]; then
    gcloud billing budgets create --billing-account="$BILLING_ACCOUNT" \
      --display-name="$PROJECT_ID" --budget-amount="$BUDGET" \
      --filter-projects="projects/$PROJECT_ID" \
      --credit-types-treatment=exclude-all-credits \
      --threshold-rule=percent=0.5 --threshold-rule=percent=0.9 --threshold-rule=percent=1.0 ||
      echo "warning: budget alert NOT created, create it in the console" >&2
  fi

  unset CLOUDSDK_BILLING_QUOTA_PROJECT

  # Only SSH through Google's IAP proxy gets in; the app is never on the internet.
  log "Network"
  gcloud compute networks describe "$NETWORK" >/dev/null 2>&1 ||
    gcloud compute networks create "$NETWORK" --subnet-mode=auto
  gcloud compute firewall-rules describe "$NETWORK-iap-ssh" >/dev/null 2>&1 ||
    gcloud compute firewall-rules create "$NETWORK-iap-ssh" --network="$NETWORK" \
      --allow=tcp:22 --source-ranges=35.235.240.0/20
  gcloud projects add-iam-policy-binding "$PROJECT_ID" --condition=None \
    --member="user:$(gcloud config get-value account 2>/dev/null)" \
    --role=roles/iap.tunnelResourceAccessor >/dev/null

  log "VM $VM_NAME ($MACHINE_TYPE, $DISK_GB GB)"
  if ! vm_status >/dev/null 2>&1; then
    gcloud compute instances create "$VM_NAME" --machine-type="$MACHINE_TYPE" \
      --image-family=ubuntu-2404-lts-amd64 --image-project=ubuntu-os-cloud \
      --boot-disk-size="${DISK_GB}GB" --boot-disk-type=pd-balanced \
      --network="$NETWORK" --no-service-account --no-scopes \
      --max-run-duration="$MAX_RUN" --instance-termination-action=STOP \
      --metadata="idle-minutes=$IDLE_MINUTES" \
      --metadata-from-file="startup-script=$HERE/vm-startup.sh"
  fi
  log "Done. The VM is ON: use 'up' to run the app or 'down' to stop it."
}

start() {
  local status
  status="$(vm_status)" || die "VM not found, run 'setup' first"
  if [[ "$status" != "RUNNING" ]]; then
    log "Starting the VM (was $status)"
    gcloud compute instances start "$VM_NAME"
  fi
  log "Waiting for SSH and Docker"
  local deadline=$((SECONDS + 420))
  until remote 'test -f /run/picturas-ready' >/dev/null 2>&1; do
    ((SECONDS < deadline)) || die "VM not ready after 7 min (it is still ON, see 'down')"
    sleep 5
  done
}

deploy() {
  log "Sending the code"
  export VM_NAME
  # --inplace keeps the inodes of files that are bind-mounted into containers.
  rsync -az --delete --inplace -e "$HERE/picturas-vm.sh __rsh" \
    --exclude=.git --exclude=node_modules --exclude=.venv --exclude=__pycache__ \
    --exclude=/backups --exclude=/cloud --exclude=.env \
    "$REPO/" "vm:$REMOTE_DIR/"
  log "Building and starting the containers (the first time takes 15-30 min)"
  remote "cd $REMOTE_DIR && sudo docker compose up -d --build && sudo docker compose restart nginx"
}

tunnel() {
  log "App at https://localhost:8080 (RabbitMQ at http://localhost:15672). Ctrl+C closes the tunnel."
  gcloud compute ssh "$VM_NAME" --tunnel-through-iap --quiet -- -N \
    -L 8080:localhost:8080 -L 15672:localhost:15672 \
    -o ExitOnForwardFailure=yes -o ServerAliveInterval=30
}

down() {
  log "Stopping the VM"
  gcloud compute instances stop "$VM_NAME"
  log "VM is $(vm_status)"
}

up() {
  start
  deploy
  trap ':' INT   # Ctrl+C ends the tunnel, not this script
  tunnel || true
  trap - INT
  local answer=""
  read -r -t 60 -p "Stop the VM now? [Y/n] (yes in 60 s) " answer || echo
  if [[ "$answer" =~ ^[Nn] ]]; then
    log "VM is still ON. Stop it with: cloud/picturas-vm.sh down"
  else
    down
  fi
}

case "${1:-}" in
  setup | up | tunnel | down) "$1" ;;
  deploy) deploy ;;
  ssh)
    if [[ -n "${2:-}" ]]; then remote "$2"; else gcloud compute ssh "$VM_NAME" --tunnel-through-iap; fi ;;
  status) vm_status ;;
  destroy) gcloud compute instances delete "$VM_NAME" ;;
  *) sed -n '2,/^set -/{/^#/s/^# \{0,1\}//p}' "${BASH_SOURCE[0]}"; exit 1 ;;
esac
