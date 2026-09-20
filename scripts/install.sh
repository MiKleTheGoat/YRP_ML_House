set -Eeuo pipefail

  SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
  readonly SCRIPT_DIR

  PROJECT_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd -P)"
  readonly PROJECT_DIR

  VENV_DIR="$PROJECT_DIR/.venv"
  readonly VENV_DIR

  INSTALL_BIN="${YRP_INSTALL_BIN:-$HOME/.local/bin}"
  readonly INSTALL_BIN

  log() {
      printf '[YRP] %s\n' "$*"
  }

  die() {
      printf '[YRP] ERROR: %s\n' "$*" >&2
      exit 1
  }

  find_python() {
    local candidate=""
    local version=""


  if command -v python3.13 >/dev/null 2>&1; then
    candidate="$(command -v python3.13)"
  elif command -v python3 >/dev/null 2>&1; then
    candidate="$(command -v python3)"
  else
    die "Python was not found"
  fi

  version="$(
    "$candidate" -c \
      'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")'
  )"

  if [[ "$version" != "3.13" ]]; then
    die "Python 3.13 is required, but $candidate provides Python $version"
  fi

  printf '%s\n' "$candidate"
  }

  ensure_venv() {
    local -r python_bin="$1"
    local -r venv_python="$VENV_DIR/bin/python"


  if [[ -x "$venv_python" ]]; then
    log "Virtual environment already exists: $VENV_DIR"
    return 0
  fi

  if [[ -e "$VENV_DIR" ]]; then
    die "Path exists but is not valid virtual environment: $VENV_DIR"
  fi

  log "Creating virtual environment: $VENV_DIR"
  "$python_bin" -m venv "$VENV_DIR"

  if [[ ! -x "$venv_python" ]]; then
    die "Virtual environment was not created correctly: $VENV_DIR"
  fi

  log "Virtual environment created"
  }

  handle_error() {
      local -r exit_code=$?

      printf \
          '[YRP] Installation failed on line %s with exit code %s\n' \
          "$1" \
          "$exit_code" >&2

      exit "$exit_code"
  }

  trap 'handle_error "$LINENO"' ERR

  main() {
    local python_bin=""

    python_bin="$(find_python)"
    log "Python 3.13 found: $python_bin"

    ensure_venv "$python_bin"
  }

  main "$@"
