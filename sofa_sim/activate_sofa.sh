#!/usr/bin/env bash
# Activate isolated SOFA v26.06 + SofaPython3 (CPU-only) environment
_SOFA_SIM_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export SOFA_ROOT="${_SOFA_SIM_DIR}/SOFA"
export SOFAPYTHON3_ROOT="${SOFA_ROOT}/plugins/SofaPython3"
export PATH="${SOFA_ROOT}/bin:${PATH}"
export PYTHONPATH="${SOFAPYTHON3_ROOT}/lib/python3/site-packages:${PYTHONPATH:-}"
export LD_LIBRARY_PATH="${SOFA_ROOT}/lib:${SOFAPYTHON3_ROOT}/lib:${LD_LIBRARY_PATH:-}"

# shellcheck disable=SC1091
source "${_SOFA_SIM_DIR}/.venv/bin/activate"
