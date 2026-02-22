# Refine Claude Code Terminal Text

Fix clipboard content copied from Claude Code terminal.

## Problems it fixes

- Trailing whitespace padding (Claude Code pads lines to terminal width)
- Unicode box-drawing table characters (`┌─┬┐├┼┤└┴┘│`) → Markdown tables
- `⏺` symbols
- Multiple consecutive blank lines

## Usage

### One-shot: fix current clipboard

```bash
python fix_clipboard.py
```

Reads clipboard → fixes → writes back. Then just paste.

### Watch mode: auto-fix on copy

```bash
python fix_clipboard.py --watch
```

Monitors clipboard in background. When it detects Claude Code output, auto-fixes it.

## Requirements

- macOS (uses `pbpaste`/`pbcopy`)
- Python 3.6+
- No external dependencies
