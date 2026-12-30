#!/bin/bash
# Runs as root on every boot of the VM: installs Docker (first boot only) and a
# timer that powers the VM off when nobody has been connected for a while.
set -euo pipefail

IDLE_MINUTES="$(curl -sf -H 'Metadata-Flavor: Google' \
  http://metadata.google.internal/computeMetadata/v1/instance/attributes/idle-minutes || echo 60)"

cat >/usr/local/sbin/idle-poweroff <<EOF
#!/bin/bash
# Open SSH connections (shell, deploy or tunnel) count as activity.
stamp=/run/last-activity
if [[ ! -e \$stamp ]] || ss -Htn state established '( sport = :22 )' | grep -q .; then
  touch \$stamp
elif (( \$(date +%s) - \$(stat -c %Y \$stamp) > $IDLE_MINUTES * 60 )); then
  logger "idle for $IDLE_MINUTES min, powering off"
  systemctl poweroff
fi
EOF
chmod +x /usr/local/sbin/idle-poweroff

cat >/etc/systemd/system/idle-poweroff.service <<'EOF'
[Service]
Type=oneshot
ExecStart=/usr/local/sbin/idle-poweroff
EOF
cat >/etc/systemd/system/idle-poweroff.timer <<'EOF'
[Timer]
OnBootSec=2min
OnUnitActiveSec=1min
[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload
systemctl enable --now idle-poweroff.timer

if ! docker compose version >/dev/null 2>&1; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get update
  apt-get install -y docker.io docker-compose-v2 docker-buildx rsync
fi
systemctl enable --now docker
touch /run/picturas-ready
