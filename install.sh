#!/usr/bin/env bash
# PromptVelocity — one-liner install for any server with Python 3.10+
# Usage: curl -sSL https://raw.githubusercontent.com/himicos/pv/main/install.sh | bash
set -euo pipefail

PV_DIR="${PV_INSTALL_DIR:-$HOME/.pv-tool}"
BIN_DIR="${PV_BIN_DIR:-$HOME/.local/bin}"

echo "==> Installing PromptVelocity to $PV_DIR"

# Clone or update
if [ -d "$PV_DIR/.git" ]; then
    git -C "$PV_DIR" pull --ff-only
else
    rm -rf "$PV_DIR"
    git clone https://github.com/himicos/pv.git "$PV_DIR"
fi

# Create venv and install
python3 -m venv "$PV_DIR/.venv"
"$PV_DIR/.venv/bin/pip" install --upgrade pip >/dev/null 2>&1
"$PV_DIR/.venv/bin/pip" install "$PV_DIR" >/dev/null 2>&1

# Symlink binary
mkdir -p "$BIN_DIR"
ln -sf "$PV_DIR/.venv/bin/pv" "$BIN_DIR/pv"

# Verify
if command -v pv >/dev/null 2>&1; then
    echo "==> pv installed successfully! Run 'pv --help' to get started."
else
    echo "==> Installed. Add $BIN_DIR to your PATH:"
    echo "    export PATH=\"$BIN_DIR:\$PATH\""
fi
