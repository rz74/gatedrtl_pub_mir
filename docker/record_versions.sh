#!/usr/bin/env bash
# Emit a JSON object with the version of every tool GatedRTL invokes.
set -euo pipefail
first() { "$@" 2>&1 | head -n1 | tr -d '"\\' ; }
cat <<EOF
{
  "orfs_tag": "${ORFS_TAG}",
  "oss_cad_suite": "${OSS_CAD_DATE}",
  "orfs_yosys": "$(first "${ORFS_YOSYS}" -V)",
  "openroad": "$(first "${OPENROAD_EXE}" -version)",
  "yosys": "$(first /opt/oss-cad-suite/bin/yosys -V)",
  "sby": "$(first /opt/oss-cad-suite/bin/sby --version 2>/dev/null || echo unknown)",
  "eqy": "$(first /opt/oss-cad-suite/bin/eqy --version 2>/dev/null || echo unknown)",
  "verilator": "$(first /opt/oss-cad-suite/bin/verilator --version)",
  "yices": "$(first /opt/oss-cad-suite/bin/yices --version)",
  "bitwuzla": "$(first /opt/oss-cad-suite/bin/bitwuzla --version)",
  "python": "$(first /opt/venv/bin/python --version)",
  "cocotb": "$(/opt/venv/bin/python -c 'import cocotb; print(cocotb.__version__)')"
}
EOF
