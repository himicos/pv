"""Execute the AI backend (claude) and stream output."""

import re
import subprocess
import sys
import shutil

_MODEL_RE = re.compile(r"^[a-zA-Z0-9._-]+$")


def run_claude(prompt: str, model: str | None = None) -> int:
    """Pipe the prompt to `claude` CLI in non-interactive mode and stream output.

    Returns the exit code.
    """
    claude_bin = shutil.which("claude")
    if not claude_bin:
        print("Error: 'claude' CLI not found in PATH.", file=sys.stderr)
        return 1

    if model and not _MODEL_RE.match(model):
        print(f"Error: invalid model name: {model!r}", file=sys.stderr)
        return 1

    cmd = [claude_bin, "-p", prompt]
    if model:
        cmd.extend(["--model", model])

    proc = subprocess.run(cmd)
    return proc.returncode
