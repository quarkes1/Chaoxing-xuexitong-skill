"""Capture an Android screen or stage an ordered page set via ADB."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys


def adb(*arguments, serial=None, capture=False, timeout=30):
    device = ["-s", serial] if serial else []
    return subprocess.run(
        ["adb", *device, *map(str, arguments)], check=True,
        stdout=subprocess.PIPE if capture else None, timeout=timeout,
    ).stdout


def stage_pages(folder, album, serial):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", album):
        raise ValueError("Use an album name of up to 64 letters, digits, hyphens or underscores")
    page_map = json.loads((folder / "page-map.json").read_text(encoding="utf-8"))
    if not isinstance(page_map, dict) or not page_map:
        raise ValueError("The output folder has no question-to-page mapping")
    filenames = set()
    for pages in page_map.values():
        if not isinstance(pages, list) or not pages:
            raise ValueError("Each mapped question must contain at least one page")
        for name in pages:
            if not isinstance(name, str) or not re.fullmatch(r"page-[0-9]{3,}\.jpg", name):
                raise ValueError("Unexpected page name in page-map.json")
            filenames.add(name)

    files = [folder / name for name in sorted(filenames, key=lambda item: int(item[5:-4]))]
    if any(not path.is_file() for path in files):
        raise ValueError("At least one mapped JPG is missing")
    target = f"/sdcard/Pictures/{album}"
    adb("shell", "mkdir", "-p", target, serial=serial)
    for path in files:
        destination = f"{target}/{path.name}"
        adb("push", path, destination, serial=serial, timeout=90)
        adb("shell", "am", "broadcast", "-a", "android.intent.action.MEDIA_SCANNER_SCAN_FILE",
            "-d", f"file://{destination}", serial=serial)
    print(f"Staged {len(files)} images in {target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serial", help="ADB device serial if multiple devices are connected")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("devices")
    screenshot = sub.add_parser("screenshot")
    screenshot.add_argument("output", type=Path)
    stage = sub.add_parser("stage")
    stage.add_argument("folder", type=Path)
    stage.add_argument("--album", required=True)
    args = parser.parse_args()

    if args.command == "devices":
        adb("devices", "-l")
    elif args.command == "screenshot":
        image = adb("exec-out", "screencap", "-p", serial=args.serial, capture=True)
        if not image.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("ADB did not return a PNG. Check the connection and screen.")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(image)
    else:
        stage_pages(args.folder, args.album, args.serial)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))
