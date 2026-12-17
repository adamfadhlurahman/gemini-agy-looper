"""Native OS clipboard and OSC 52 terminal clipboard helpers (stdlib only)."""

from __future__ import annotations

import base64
import os
import shutil
import subprocess
import sys


def detect_clipboard_tool() -> str | None:
    """Detect available native clipboard command without modifying the clipboard."""
    if sys.platform.startswith("win") or os.name == "nt":
        candidates = ("powershell", "clip")
    elif sys.platform == "darwin":
        candidates = ("pbcopy",)
    else:
        candidates = ("wl-copy", "xclip", "xsel")
    for tool in candidates:
        if shutil.which(tool):
            return tool
    return None


def encode_osc52(text: str, in_tmux: bool = False) -> str:
    """Encode text into an OSC 52 terminal clipboard escape sequence."""
    payload = base64.b64encode(text.encode("utf-8")).decode("ascii")
    seq = f"\x1b]52;c;{payload}\x07"
    if in_tmux:
        return f"\x1bPtmux;\x1b{seq}\x1b\\"
    return seq


def _try_osc52(text: str, force: bool = False) -> tuple[bool, str]:
    """Emit OSC 52 sequence when in a remote/TTY session or explicitly forced."""
    is_ssh = bool(os.environ.get("SSH_TTY") or os.environ.get("SSH_CONNECTION"))
    if not force and not (is_ssh and sys.stdout.isatty()):
        return False, "OSC 52 skipped (not a remote TTY; pass --osc52 to force)"

    if not sys.stdout.isatty() and not force:
        return False, "stdout is not a TTY"

    seq = encode_osc52(text, in_tmux=bool(os.environ.get("TMUX")))
    try:
        sys.stdout.write(seq)
        sys.stdout.flush()
        return True, "osc52"
    except OSError as exc:
        return False, f"osc52 write failed: {exc}"


def copy_to_clipboard(text: str, use_osc52: bool = False) -> tuple[bool, str]:
    """Copy text to the OS clipboard using native commands or OSC 52 fallback."""
    if use_osc52:
        return _try_osc52(text, force=True)

    if sys.platform.startswith("win") or os.name == "nt":
        candidates = [
            [
                "powershell",
                "-NoProfile",
                "-Command",
                (
                    "[Console]::InputEncoding = [System.Text.Encoding]::UTF8; "
                    "$t = [Console]::In.ReadToEnd(); "
                    "Set-Clipboard -Value $t"
                ),
            ],
            ["clip"],
        ]
    elif sys.platform == "darwin":
        candidates = [["pbcopy"]]
    else:
        candidates = [
            ["wl-copy"],
            ["xclip", "-selection", "clipboard"],
            ["xsel", "--clipboard", "--input"],
        ]

    last_error = "No native clipboard command available"
    for cmd in candidates:
        try:
            result = subprocess.run(
                cmd,
                input=text,
                text=True,
                encoding="utf-8",
                errors="replace",
                capture_output=True,
                check=False,
            )
            if result.returncode == 0:
                return True, cmd[0]
            err = (result.stderr or result.stdout or "").strip()
            last_error = f"{cmd[0]} exited with {result.returncode}" + (f": {err}" if err else "")
        except FileNotFoundError:
            last_error = f"{cmd[0]} not found"
        except (OSError, subprocess.SubprocessError) as exc:
            last_error = f"{cmd[0]} failed: {exc}"

    ok_osc, osc_info = _try_osc52(text, force=False)
    if ok_osc:
        return True, osc_info

    return False, last_error


def read_from_clipboard() -> tuple[bool, str]:
    """Read text from the OS clipboard using native commands."""
    if sys.platform.startswith("win") or os.name == "nt":
        candidates = [
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; Get-Clipboard -Raw",
            ],
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; Get-Clipboard",
            ],
        ]
    elif sys.platform == "darwin":
        candidates = [["pbpaste"]]
    else:
        candidates = [
            ["wl-paste"],
            ["xclip", "-selection", "clipboard", "-o"],
            ["xsel", "--clipboard", "--output"],
        ]

    last_error = "No native clipboard command available"
    for cmd in candidates:
        try:
            result = subprocess.run(
                cmd,
                text=True,
                encoding="utf-8",
                errors="replace",
                capture_output=True,
                check=False,
            )
            if result.returncode == 0:
                return True, result.stdout
            err = (result.stderr or "").strip()
            last_error = f"{cmd[0]} exited with {result.returncode}" + (f": {err}" if err else "")
        except FileNotFoundError:
            last_error = f"{cmd[0]} not found"
        except (OSError, subprocess.SubprocessError) as exc:
            last_error = f"{cmd[0]} failed: {exc}"

    return False, last_error
