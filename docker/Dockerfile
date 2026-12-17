# GatedRTL toolchain image: OpenROAD-flow-scripts (OpenROAD/OpenSTA/Yosys for PD) + OSS CAD Suite
# (Yosys/SBY/EQY/MCY/solvers/Verilator for lint, sim, formal) + Python deps.
# Every pin below is recorded into /opt/gatedrtl/tool_versions.json and copied into every metrics record.
ARG ORFS_TAG=26Q4-132-g6b305a712
FROM openroad/orfs:${ORFS_TAG}

ARG ORFS_TAG
ARG OSS_CAD_DATE=2026-10-13
ARG OSS_CAD_FILE=oss-cad-suite-linux-x64-20261013.tgz
ARG OSS_CAD_SHA256=8f6dbbc0050e7f6ad13fc0f220ef683ae4705f7ee16f5c7c9940c3b55cba2ddd

RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates python3-pip python3-venv make \
    && rm -rf /var/lib/apt/lists/*

RUN curl -fsSL -o /tmp/oss.tgz \
      https://github.com/YosysHQ/oss-cad-suite-build/releases/download/${OSS_CAD_DATE}/${OSS_CAD_FILE} \
    && echo "${OSS_CAD_SHA256}  /tmp/oss.tgz" | sha256sum -c - \
    && tar xzf /tmp/oss.tgz -C /opt && rm /tmp/oss.tgz

# Python environment for the gatedrtl package (system python of the ORFS image).
COPY docker/requirements.txt /tmp/requirements.txt
RUN python3 -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir -r /tmp/requirements.txt

# PATH order: venv, OSS CAD Suite (formal/sim tools), then ORFS tools. ORFS's own Yosys is invoked by absolute
# path (ORFS_YOSYS) for proxy synthesis so that proxy and PD flows share one synthesis frontend.
ENV FLOW_HOME=/OpenROAD-flow-scripts/flow \
    OPENROAD_EXE=/OpenROAD-flow-scripts/tools/install/OpenROAD/bin/openroad \
    YOSYS_EXE=/OpenROAD-flow-scripts/tools/install/yosys/bin/yosys \
    ORFS_YOSYS=/OpenROAD-flow-scripts/tools/install/yosys/bin/yosys \
    OSS_CAD=/opt/oss-cad-suite \
    PATH=/opt/venv/bin:/opt/oss-cad-suite/bin:/OpenROAD-flow-scripts/tools/install/OpenROAD/bin:${PATH}

COPY docker/record_versions.sh /opt/gatedrtl/record_versions.sh
RUN ORFS_TAG=${ORFS_TAG} OSS_CAD_DATE=${OSS_CAD_DATE} bash /opt/gatedrtl/record_versions.sh > /opt/gatedrtl/tool_versions.json \
    && cat /opt/gatedrtl/tool_versions.json

WORKDIR /work
