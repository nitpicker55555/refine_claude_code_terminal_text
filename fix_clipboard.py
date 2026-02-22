#!/usr/bin/env python3
"""
Fix Claude Code terminal output when copied to clipboard.

Fixes:
1. Strips trailing whitespace on each line
2. Removes ⏺ and other special symbols
3. Converts box-drawing tables to markdown tables
4. Removes excessive leading indentation
"""

import re
import subprocess
import sys


def get_clipboard():
    return subprocess.run(
        ["pbpaste"], capture_output=True, text=True
    ).stdout


def set_clipboard(text):
    subprocess.run(["pbcopy"], input=text, text=True)


def is_box_table_line(line):
    """Check if a line is part of a box-drawing table."""
    box_chars = set("┌┐└┘├┤┬┴┼─│")
    return any(c in box_chars for c in line)


def parse_box_table(lines):
    """Parse box-drawing table lines into a markdown table."""
    rows = []
    for line in lines:
        # Data row: │ cell │ cell │
        if "│" in line:
            cells = line.split("│")
            # Remove first and last empty splits
            cells = [c.strip() for c in cells[1:-1]]
            if any(c for c in cells):  # non-empty row
                rows.append(cells)
        # Separator rows (┌─┬─┐, ├─┼─┤, └─┴─┘) are skipped

    if not rows:
        return lines  # fallback: return original

    # Build markdown table
    result = []
    # Compute column widths
    n_cols = max(len(r) for r in rows)
    widths = [0] * n_cols
    for r in rows:
        for i, c in enumerate(r):
            if i < n_cols:
                widths[i] = max(widths[i], len(c))

    def fmt_row(row):
        parts = []
        for i in range(n_cols):
            cell = row[i] if i < len(row) else ""
            parts.append(f" {cell:<{widths[i]}} ")
        return "|" + "|".join(parts) + "|"

    # First row = header
    result.append(fmt_row(rows[0]))
    # Separator
    sep_parts = ["-" * (w + 2) for w in widths]
    result.append("|" + "|".join(sep_parts) + "|")
    # Remaining rows
    for row in rows[1:]:
        result.append(fmt_row(row))

    return result


def fix_text(text):
    lines = text.split("\n")

    # Step 1: strip trailing whitespace
    lines = [line.rstrip() for line in lines]

    # Step 2: remove leading/trailing blank lines
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()

    # Step 3: remove common leading indentation
    non_empty = [l for l in lines if l.strip()]
    if non_empty:
        min_indent = min(len(l) - len(l.lstrip()) for l in non_empty)
        if min_indent > 0:
            lines = [l[min_indent:] if len(l) >= min_indent else l for l in lines]

    # Step 4: remove special symbols
    cleaned = []
    for line in lines:
        line = line.replace("⏺", "").strip() if line.strip().startswith("⏺") else line
        cleaned.append(line)
    lines = cleaned

    # Step 5: convert box-drawing tables to markdown
    result = []
    i = 0
    while i < len(lines):
        if is_box_table_line(lines[i]):
            # Collect consecutive table lines
            table_lines = []
            while i < len(lines) and (is_box_table_line(lines[i]) or not lines[i].strip()):
                if lines[i].strip():  # skip blank lines within table
                    table_lines.append(lines[i])
                i += 1
            md_table = parse_box_table(table_lines)
            result.extend(md_table)
        else:
            result.append(lines[i])
            i += 1

    # Step 6: collapse multiple consecutive blank lines into one
    final = []
    prev_blank = False
    for line in result:
        if not line.strip():
            if not prev_blank:
                final.append("")
            prev_blank = True
        else:
            final.append(line)
            prev_blank = False

    return "\n".join(final)


def main():
    if "--watch" in sys.argv:
        # Watch mode: monitor clipboard changes
        import time
        print("Watching clipboard... (Ctrl+C to stop)")
        last = get_clipboard()
        while True:
            time.sleep(0.5)
            current = get_clipboard()
            if current != last:
                last = current
                if is_claude_code_output(current):
                    fixed = fix_text(current)
                    set_clipboard(fixed)
                    preview = fixed[:80].replace("\n", "\\n")
                    print(f"[fixed] {preview}...")
                else:
                    print("[skip] not Claude Code output")
    else:
        # One-shot: fix current clipboard
        text = get_clipboard()
        fixed = fix_text(text)
        set_clipboard(fixed)
        print("=== FIXED OUTPUT ===")
        print(fixed)


def is_claude_code_output(text):
    """Heuristic: detect if text looks like Claude Code terminal output."""
    box_chars = set("┌┐└┘├┤┬┴┼─│")
    has_box = any(c in box_chars for c in text)
    has_trailing_spaces = any(
        line.endswith("   ") for line in text.split("\n") if line
    )
    has_symbol = "⏺" in text
    return has_box or (has_trailing_spaces and has_symbol)


if __name__ == "__main__":
    main()
