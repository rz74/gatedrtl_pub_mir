#!/bin/bash
# Container start for GPU pods: authorize the injected SSH key, start sshd, then idle (work happens over SSH).
set -e
if [ -n "${PUBLIC_KEY:-}" ]; then
    mkdir -p /root/.ssh && chmod 700 /root/.ssh
    echo "$PUBLIC_KEY" >> /root/.ssh/authorized_keys && chmod 600 /root/.ssh/authorized_keys
fi
ssh-keygen -A >/dev/null
/usr/sbin/sshd
mkdir -p /workspace
echo "[gatedrtl] ready: EDA env /opt/venv, RL env /opt/rl, tools $(cat /opt/gatedrtl/tool_versions.json | head -c 200)"
exec sleep infinity
