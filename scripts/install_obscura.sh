#!/usr/bin/env bash
# ==============================================================================
# Install Obscura Headless Browser (Rust/V8) for MintPilot AI Agents
# Source: https://github.com/h4ckf0r0day/obscura (Apache-2.0)
# Usage:
#   ./scripts/install_obscura.sh [--prefix /opt/obscura] [--bin-dir /usr/local/bin] [--stealth | --no-render | --no-render-stealth]
# ==============================================================================
set -euo pipefail

PREFIX="/opt/obscura"
BIN_DIR="/usr/local/bin"
VARIANT=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --prefix)
      PREFIX="$2"
      shift 2
      ;;
    --bin-dir)
      BIN_DIR="$2"
      shift 2
      ;;
    --stealth)
      VARIANT="-stealth"
      shift
      ;;
    --no-render)
      VARIANT="-no-render"
      shift
      ;;
    --no-render-stealth)
      VARIANT="-no-render-stealth"
      shift
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 1
      ;;
  esac
done

ARCH="$(uname -m)"
case "$ARCH" in
  x86_64|amd64)
    OBSCURA_ARCH="x86_64"
    ;;
  aarch64|arm64)
    OBSCURA_ARCH="aarch64"
    ;;
  *)
    echo "❌ Unsupported architecture: $ARCH (supported: x86_64, aarch64)" >&2
    exit 1
    ;;
esac

ARCHIVE="obscura-${OBSCURA_ARCH}-linux${VARIANT}.tar.gz"
URL="https://github.com/h4ckf0r0day/obscura/releases/latest/download/${ARCHIVE}"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

echo "🌐 Downloading Obscura (${OBSCURA_ARCH}${VARIANT:- default render}) from:"
echo "   $URL"
curl -fSL --retry 3 --connect-timeout 15 -o "${TMP_DIR}/${ARCHIVE}" "$URL"

mkdir -p "$PREFIX" "$BIN_DIR"
tar -xzf "${TMP_DIR}/${ARCHIVE}" -C "$TMP_DIR"

FOUND_BIN="$(find "$TMP_DIR" -maxdepth 3 -type f -name obscura | head -n 1)"
if [[ -z "$FOUND_BIN" ]]; then
  echo "❌ Failed to locate 'obscura' binary inside archive ${ARCHIVE}" >&2
  exit 1
fi

FOUND_DIR="$(dirname "$FOUND_BIN")"
cp -f "$FOUND_BIN" "${PREFIX}/obscura"
chmod 755 "${PREFIX}/obscura"
ln -sf "${PREFIX}/obscura" "${BIN_DIR}/obscura"

if [[ -f "${FOUND_DIR}/obscura-worker" ]]; then
  cp -f "${FOUND_DIR}/obscura-worker" "${PREFIX}/obscura-worker"
  chmod 755 "${PREFIX}/obscura-worker"
  ln -sf "${PREFIX}/obscura-worker" "${BIN_DIR}/obscura-worker"
fi

echo "✓ Obscura installed to ${PREFIX} and linked in ${BIN_DIR}"
"${BIN_DIR}/obscura" --version || true
