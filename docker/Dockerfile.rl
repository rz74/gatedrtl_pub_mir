# GatedRTL RL image: the EDA toolchain image plus a separate GPU Python environment (vLLM, TRL, peft) for Exp 3.
# One container holds both sides, so a rented GPU pod (which cannot run Docker itself) can generate, train and
# score designs locally. The EDA side keeps /opt/venv; the RL side lives in /opt/rl so their pins never interact.
#
#   docker build -f docker/Dockerfile.rl -t gatedrtl/rl:dev .        (after building gatedrtl/flow:dev)
ARG BASE=gatedrtl/flow:dev
FROM ${BASE}

# sshd: Runpod injects the account's public key as $PUBLIC_KEY; docker/rl_start.sh installs it and starts sshd.
RUN apt-get update && apt-get install -y --no-install-recommends openssh-server git tmux rsync \
    && rm -rf /var/lib/apt/lists/* && mkdir -p /run/sshd

COPY --from=ghcr.io/astral-sh/uv:0.9.5 /uv /usr/local/bin/uv
COPY docker/requirements-rl-gpu.txt /tmp/requirements-rl-gpu.txt
ENV UV_PYTHON_INSTALL_DIR=/opt/uv-python UV_LINK_MODE=copy
RUN uv venv /opt/rl --python 3.12 \
    && VIRTUAL_ENV=/opt/rl uv pip install --no-cache -r /tmp/requirements-rl-gpu.txt \
    && VIRTUAL_ENV=/opt/rl uv pip freeze > /opt/gatedrtl/rl_freeze.txt \
    && grep -iE "^(torch|vllm|trl|peft|transformers)==" /opt/gatedrtl/rl_freeze.txt

COPY docker/rl_start.sh /opt/gatedrtl/rl_start.sh
# FlashInfer's sampler JIT-compiles with nvcc (no CUDA toolkit in the image): use vLLM's PyTorch sampler
ENV HF_HOME=/workspace/hf VLLM_USE_FLASHINFER_SAMPLER=0
CMD ["bash", "/opt/gatedrtl/rl_start.sh"]
