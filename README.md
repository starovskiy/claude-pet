# claude-pet

A tiny Spider-Man desktop pet for Windows that shows your **Claude Code usage limits**.

![preview](pet_preview.png)

## What it does

- Walks slowly back and forth along the bottom of your desktop.
- Every 20 seconds he stops, faces you and pulls a usage panel (5-hour and 7-day limits) towards himself with webs for 3 seconds, then the panel disappears.
- **Drag** with the left mouse button to move him.
- **Double-click** him to make him jump (web-swing pose).
- **Right-click** for a menu (Quit).
- Launch the file again while he is running and he closes (toggle), so double-clicking the shortcut twice shows and hides him.

## How the limits get in

`statusline.py` is a Claude Code `statusLine` command. It reads the JSON Claude Code sends on stdin, writes the rate-limit data to `usage.json` next to it, and prints a short status line. The pet reads `usage.json`.

Add it to `~/.claude/settings.json`:

```json
{
  "statusLine": {
    "type": "command",
    "command": "python C:/path/to/claude-pet/statusline.py"
  }
}
```

## Install

Requires Windows, Python 3.9+ with Tkinter, and Pillow.

```
pip install pillow
pythonw claude_pet.pyw
```

Or make a shortcut to `claude_pet.pyw` (icons: `spider.ico`, `spider_bug.ico`, `batman.ico`) and double-click it.

Generate preview frames with `python claude_pet.pyw --preview`.

## Files

| File | Purpose |
| --- | --- |
| `claude_pet.pyw` | The pet |
| `statusline.py` | Claude Code status line hook that saves usage data |
| `make_*_icon.py` | Scripts that draw the icons |

## Disclaimer

Fan project. Spider-Man is a trademark of Marvel; this is not affiliated with or endorsed by Marvel, Disney or Anthropic.

## License

MIT, see [LICENSE](LICENSE).
