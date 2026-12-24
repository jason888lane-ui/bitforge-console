#!/usr/bin/env bash
set -Eeuo pipefail

exec > >(tee -a /var/log/bitforge-startup.log | logger -t bitforge-startup -s 2>/dev/console) 2>&1

DATA_DEVICE="/dev/disk/by-id/google-bitforge-data"
DATA_MOUNT="/var/lib/bitforge"

apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y ca-certificates curl git gnupg lsb-release xfsprogs

mkdir -p "$DATA_MOUNT"
for _ in $(seq 1 60); do
  [[ -b "$DATA_DEVICE" ]] && break
  sleep 2
done
[[ -b "$DATA_DEVICE" ]] || { echo "Persistent data disk not found"; exit 1; }

if ! blkid "$DATA_DEVICE" >/dev/null 2>&1; then
  mkfs.ext4 -F "$DATA_DEVICE"
fi
UUID="$(blkid -s UUID -o value "$DATA_DEVICE")"
grep -q "$UUID" /etc/fstab || echo "UUID=$UUID $DATA_MOUNT ext4 defaults,nofail 0 2" >> /etc/fstab
mount "$DATA_MOUNT" || mount -a

install -m 0755 -d /etc/docker
cat > /etc/docker/daemon.json <<EOF
{
  "data-root": "$DATA_MOUNT/docker",
  "log-driver": "json-file",
  "log-opts": {"max-size": "50m", "max-file": "3"}
}
EOF

curl -fsSL https://get.docker.com | sh
systemctl enable docker
systemctl restart docker
usermod -aG docker ubuntu

mkdir -p "$DATA_MOUNT/bitforge"
chown -R ubuntu:ubuntu "$DATA_MOUNT/bitforge"
echo "BITFORGE host ready. No pool code or secrets were deployed by this startup script."
