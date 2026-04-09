#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Install helper for gr-ieee802_11 in a radioconda environment.

Usage:
  tools/install_radioconda.sh [options]

Options:
  --env-name <name>         Conda environment name (default: radioconda)
  --repo-root <path>        Path to gr-ieee802_11 repo (default: parent of this script)
  --workspace <path>        Workspace for external repos (default: parent of repo-root)
  --gr-foo-dir <path>       Path for gr-foo clone/build (default: <workspace>/gr-foo)
  --prefix <path>           Install prefix (default: $CONDA_PREFIX)
  --jobs <n>                Parallel build jobs (default: nproc or 4)
  --generator <name>        CMake generator (default: Ninja if available, else Unix Makefiles)
  --skip-conda-install      Skip dependency installation via conda/mamba
  --skip-gr-foo             Skip clone/build/install of gr-foo
  --skip-grcc               Skip grcc generation of examples/polar_codec.py
  -h, --help                Show this message
EOF
}

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
WORKSPACE="$(cd "${REPO_ROOT}/.." && pwd)"
GR_FOO_DIR=""
CONDA_ENV_NAME="radioconda"
PREFIX="${CONDA_PREFIX:-}"
PREFIX_SET_BY_USER=0
JOBS="$(command -v nproc >/dev/null 2>&1 && nproc || echo 4)"
GENERATOR=""
SKIP_CONDA_INSTALL=0
SKIP_GR_FOO=0
SKIP_GRCC=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --env-name)
      CONDA_ENV_NAME="$2"
      shift 2
      ;;
    --repo-root)
      REPO_ROOT="$2"
      shift 2
      ;;
    --workspace)
      WORKSPACE="$2"
      shift 2
      ;;
    --gr-foo-dir)
      GR_FOO_DIR="$2"
      shift 2
      ;;
    --prefix)
      PREFIX="$2"
      PREFIX_SET_BY_USER=1
      shift 2
      ;;
    --jobs)
      JOBS="$2"
      shift 2
      ;;
    --generator)
      GENERATOR="$2"
      shift 2
      ;;
    --skip-conda-install)
      SKIP_CONDA_INSTALL=1
      shift
      ;;
    --skip-gr-foo)
      SKIP_GR_FOO=1
      shift
      ;;
    --skip-grcc)
      SKIP_GRCC=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage
      exit 2
      ;;
  esac
done

if ! command -v conda >/dev/null 2>&1; then
  echo "ERROR: conda not found in PATH; install conda or activate your conda shell setup first." >&2
  exit 1
fi

CONDA_BASE="$(conda info --base 2>/dev/null || true)"
if [[ -z "${CONDA_BASE}" || ! -f "${CONDA_BASE}/etc/profile.d/conda.sh" ]]; then
  echo "ERROR: unable to locate conda.sh from conda base path." >&2
  exit 1
fi

# shellcheck source=/dev/null
source "${CONDA_BASE}/etc/profile.d/conda.sh"
if [[ "${CONDA_DEFAULT_ENV:-}" != "${CONDA_ENV_NAME}" ]]; then
  echo "==> Activating conda env: ${CONDA_ENV_NAME}"
  if ! conda activate "${CONDA_ENV_NAME}"; then
    echo "ERROR: failed to activate conda env '${CONDA_ENV_NAME}'." >&2
    exit 1
  fi
fi

if [[ "${PREFIX_SET_BY_USER}" -eq 0 ]]; then
  PREFIX="${CONDA_PREFIX:-}"
fi
if [[ -z "${PREFIX}" ]]; then
  echo "ERROR: install prefix is empty; pass --prefix or ensure CONDA_PREFIX is set." >&2
  exit 1
fi

if [[ -z "${GR_FOO_DIR}" ]]; then
  GR_FOO_DIR="${WORKSPACE}/gr-foo"
fi

if [[ ! -d "${REPO_ROOT}" ]]; then
  echo "ERROR: repo root does not exist: ${REPO_ROOT}" >&2
  exit 1
fi

if [[ ! -f "${REPO_ROOT}/CMakeLists.txt" ]]; then
  echo "ERROR: ${REPO_ROOT} does not look like gr-ieee802_11 root (missing CMakeLists.txt)" >&2
  exit 1
fi

if [[ -z "${GENERATOR}" ]]; then
  if command -v ninja >/dev/null 2>&1; then
    GENERATOR="Ninja"
  else
    GENERATOR="Unix Makefiles"
  fi
fi

if [[ "${GENERATOR}" == "Ninja" ]] && ! command -v ninja >/dev/null 2>&1; then
  echo "ERROR: generator is Ninja but ninja is not installed/in PATH" >&2
  exit 1
fi

if ! command -v python >/dev/null 2>&1; then
  echo "ERROR: python not found in PATH" >&2
  exit 1
fi

DEPENDENCY_SPECS=(
  cmake
  ninja
  pkg-config
  make
  compilers
  gnuradio=3.10
  uhd
  boost-cpp
  libboost-devel
  pybind11
  swig
  numpy
  pyqt
  pyqtgraph
  opencv
)

if command -v mamba >/dev/null 2>&1; then
  CONDA_SOLVER="mamba"
elif command -v conda >/dev/null 2>&1; then
  CONDA_SOLVER="conda"
else
  echo "ERROR: neither mamba nor conda found in PATH" >&2
  exit 1
fi

conda_package_installed() {
  local package_name="$1"
  "${CONDA_SOLVER}" list -n "${CONDA_ENV_NAME}" "${package_name}" 2>/dev/null \
    | awk -v pkg="${package_name}" '$1 == pkg { found=1 } END { exit(found ? 0 : 1) }'
}

install_missing_conda_dependencies() {
  local missing_specs=()
  local spec
  local package_name
  for spec in "${DEPENDENCY_SPECS[@]}"; do
    package_name="${spec%%[<>=!]*}"
    if ! conda_package_installed "${package_name}"; then
      missing_specs+=("${spec}")
    fi
  done

  if [[ "${#missing_specs[@]}" -eq 0 ]]; then
    echo "==> All required conda dependencies already available in '${CONDA_ENV_NAME}'"
    return
  fi

  echo "==> Installing missing conda dependencies: ${missing_specs[*]}"
  "${CONDA_SOLVER}" install -n "${CONDA_ENV_NAME}" -c conda-forge -y "${missing_specs[@]}"
}

has_gr_foo_install() {
  if compgen -G "${PREFIX}/lib/libgnuradio-foo.so*" >/dev/null 2>&1; then
    return 0
  fi
  python - <<'PY' >/dev/null 2>&1
import importlib.util
import sys
sys.exit(0 if importlib.util.find_spec("foo") else 1)
PY
}

has_ieee80211_install() {
  if compgen -G "${PREFIX}/lib/libgnuradio-ieee802_11.so*" >/dev/null 2>&1; then
    return 0
  fi
  python - <<'PY' >/dev/null 2>&1
import importlib.util
import sys
sys.exit(0 if importlib.util.find_spec("ieee802_11") else 1)
PY
}

build_oot_module() {
  local src_dir="$1"
  local build_dir="${src_dir}/build"

  mkdir -p "${build_dir}"
  pushd "${build_dir}" >/dev/null

  cmake -G "${GENERATOR}" .. \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_INSTALL_PREFIX="${PREFIX}" \
    -DCMAKE_PREFIX_PATH="${PREFIX}" \
    -DPYTHON_EXECUTABLE="$(command -v python)" \
    -DPYBIND11_FINDPYTHON=OFF

  if [[ "${GENERATOR}" == "Ninja" ]]; then
    ninja -j"${JOBS}"
    ninja install
  else
    make -j"${JOBS}"
    make install
  fi

  popd >/dev/null
}

echo "==> Repo root     : ${REPO_ROOT}"
echo "==> Workspace     : ${WORKSPACE}"
echo "==> gr-foo dir    : ${GR_FOO_DIR}"
echo "==> Conda env     : ${CONDA_ENV_NAME}"
echo "==> Prefix        : ${PREFIX}"
echo "==> Generator     : ${GENERATOR}"
echo "==> Jobs          : ${JOBS}"
echo "==> Solver        : ${CONDA_SOLVER}"

if [[ "${SKIP_CONDA_INSTALL}" -eq 0 ]]; then
  install_missing_conda_dependencies
else
  echo "==> Skipping conda dependency install (--skip-conda-install)"
fi

if [[ "${SKIP_GR_FOO}" -eq 0 ]]; then
  if has_gr_foo_install; then
    echo "==> Detected existing gr-foo installation in ${PREFIX}; skipping gr-foo build"
  else
    if [[ ! -d "${GR_FOO_DIR}" ]]; then
      echo "==> Cloning gr-foo into ${GR_FOO_DIR}"
      git clone https://github.com/bastibl/gr-foo.git "${GR_FOO_DIR}"
    else
      echo "==> Using existing gr-foo at ${GR_FOO_DIR}"
    fi
    echo "==> Building/installing gr-foo"
    build_oot_module "${GR_FOO_DIR}"
  fi
else
  echo "==> Skipping gr-foo build (--skip-gr-foo)"
fi

if has_ieee80211_install; then
  echo "==> Existing gr-ieee802_11 install detected in ${PREFIX}; rebuilding from current checkout"
fi
echo "==> Building/installing gr-ieee802_11"
build_oot_module "${REPO_ROOT}"

if [[ "${SKIP_GRCC}" -eq 0 ]]; then
  if command -v grcc >/dev/null 2>&1; then
    if [[ -f "${REPO_ROOT}/grc/polar_codec.grc" ]]; then
      echo "==> Generating examples/polar_codec.py from grc/polar_codec.grc"
      grcc -d "${REPO_ROOT}/examples" "${REPO_ROOT}/grc/polar_codec.grc"
    else
      echo "==> WARNING: ${REPO_ROOT}/grc/polar_codec.grc not found, skipping grcc generation"
    fi
  else
    echo "==> WARNING: grcc not found in PATH, skipping polar_codec.py generation"
  fi
else
  echo "==> Skipping grcc generation (--skip-grcc)"
fi

echo "==> Done."
echo "Run demo with:"
echo "   cd ${REPO_ROOT}/examples"
echo "   PYTHONPATH=\"\$PWD:\${PYTHONPATH:-}\" python globecom_demo_alpha.py"
