# pv — PromptVelocity

Measure your **thought-to-action speed** with AI CLIs. A terminal wrapper that captures keystroke-level metrics every time you prompt an AI.

## Metrics Tracked

| Metric | What it measures |
|--------|-----------------|
| **TTFK** | Time to First Keystroke — how long you think before typing |
| **WPM** | Words per minute during active typing |
| **Velocity** | Words/sec wall-clock (includes think time) |
| **Friction** | Backspace ratio — struggling to articulate? |
| **Pauses** | Number of >1s gaps mid-typing |

## Install

**One-liner** (any server with Python 3.10+ and git):

```bash
curl -sSL https://raw.githubusercontent.com/himicos/pv/main/install.sh | bash
```

**Manual:**

```bash
git clone https://github.com/himicos/pv.git ~/.pv-tool
cd ~/.pv-tool
python3 -m venv .venv
.venv/bin/pip install .
ln -s ~/.pv-tool/.venv/bin/pv ~/.local/bin/pv
```

## Usage

```bash
pv                    # Capture prompt + metrics, forward to claude
pv --dry-run          # Metrics only, no AI call
pv loop               # Keep prompting without restart
pv stats              # Dashboard: sparklines, daily breakdown, hourly heatmap
pv stats --days 30    # Wider lookback
pv recent             # Last 10 sessions
pv recent -n 25       # More sessions
pv --model sonnet     # Override claude model
```

## Security

- **No plaintext prompts stored** — only a SHA-256 hash for deduplication
- Database dir (`~/.pv/`) locked to `0700`, DB file to `0600`
- All SQL uses parameterized queries (no injection)
- Subprocess uses list-form (no shell injection)
- Model name validated against `[a-zA-Z0-9._-]+`
- Prompt length capped at 100KB
- All DB connections use `try/finally` cleanup
- Pinned dependency ranges to prevent supply-chain drift
- `PV_DATA_DIR` env var to override storage location

## Requirements

- Python 3.10+
- `claude` CLI in PATH (for AI forwarding)

## License

MIT
