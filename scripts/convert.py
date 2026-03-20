#!/usr/bin/env python3
"""
MKV to MP4 Converter using Subler on macOS, with ffmpeg fallback.
"""

import os
import sys
import subprocess
import argparse
import shutil
from pathlib import Path

# ANSI colors for output
GREEN = '\033[92m'
YELLOW = '\033[93m'
RED = '\033[91m'
RESET = '\033[0m'

SUBLER_APP = "/Applications/Subler.app"
SUBLER_BIN = "/Applications/Subler.app/Contents/MacOS/Subler"
SUBLER_DOWNLOAD_URL = "https://github.com/SublerApp/Subler/releases/download/1.9.1/Subler-1.9.1.zip"

def info(msg):
    print(f"{GREEN}[INFO]{RESET} {msg}")

def warn(msg):
    print(f"{YELLOW}[WARN]{RESET} {msg}")

def error(msg):
    print(f"{RED}[ERROR]{RESET} {msg}")

def run_applescript(script):
    """Run an AppleScript and return (stdout, stderr, returncode)."""
    proc = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=30)
    return proc.stdout.strip(), proc.stderr.strip(), proc.returncode

def is_subler_installed():
    """Check if Subler app exists and is executable."""
    return os.path.isdir(SUBLER_APP) and os.access(SUBLER_BIN, os.X_OK)

def install_subler():
    """Download and install Subler."""
    import zipfile
    import tempfile
    import urllib.request

    info("Downloading Subler...")
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".zip") as tmp:
            urllib.request.urlretrieve(SUBLER_DOWNLOAD_URL, tmp.name)
            zip_path = tmp.name
    except Exception as e:
        error(f"Failed to download Subler: {e}")
        return False

    info("Extracting and installing...")
    try:
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall("/Applications")
    except Exception as e:
        error(f"Failed to extract Subler: {e}")
        return False
    finally:
        os.unlink(zip_path)

    if is_subler_installed():
        info("Subler installed successfully!")
        return True
    else:
        error("Subler installation failed - app not found after extraction.")
        return False

def verify_mp4_has_streams(filepath):
    """Check if MP4 file contains at least one video or audio stream using ffprobe."""
    if not os.path.exists(filepath):
        return False
    try:
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name", "-of", "csv=p=0", filepath],
            capture_output=True, text=True, timeout=10
        )
        # Also check audio
        result_audio = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=codec_name", "-of", "csv=p=0", filepath],
            capture_output=True, text=True, timeout=10
        )
        has_video = result.stdout.strip() != ""
        has_audio = result_audio.stdout.strip() != ""
        return has_video or has_audio
    except Exception:
        return False

def convert_with_ffmpeg(src, dst):
    """Use ffmpeg to convert MKV to MP4 (stream copy, no re-encode)."""
    try:
        # Ensure destination directory exists
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        # ffmpeg -i input.mkv -c copy -map 0 output.mp4
        result = subprocess.run(
            ["ffmpeg", "-y", "-i", str(src), "-c", "copy", "-map", "0", str(dst)],
            capture_output=True, text=True, timeout=300
        )
        if result.returncode == 0 and os.path.exists(dst) and verify_mp4_has_streams(dst):
            return True
        else:
            warn(f"ffmpeg failed: {result.stderr[-200:] if result.stderr else 'unknown error'}")
            if os.path.exists(dst):
                os.remove(dst)
            return False
    except Exception as e:
        warn(f"ffmpeg exception: {e}")
        return False

def convert_with_subler(src_path, dst_path):
    """Use Subler via AppleScript to convert."""
    src_abs = os.path.abspath(src_path)
    dst_abs = os.path.abspath(dst_path)

    src_escaped = src_abs.replace('"', '\\"')
    dst_escaped = dst_abs.replace('"', '\\"')

    script = f'''
    tell application "Subler"
        activate
        delay 0.5
        set srcFile to POSIX file "{src_escaped}"
        open srcFile
        delay 1
        set dstFile to POSIX file "{dst_escaped}"
        try
            save as dstFile
            delay 0.5
            close document 1
            return "OK"
        on error errMsg number errNum
            try
                close document 1
            end try
            return "ERROR: " & errMsg & " (" & errNum & ")"
        end try
    end tell
    '''

    try:
        stdout, stderr, code = run_applescript(script)
        if code == 0 and "ERROR" not in stdout and os.path.exists(dst_abs):
            # Verify output
            if verify_mp4_has_streams(dst_abs):
                return True, None
            else:
                # Output invalid, remove it
                os.remove(dst_abs)
                return False, "Subler output has no valid streams"
        else:
            return False, f"AppleScript error: {stdout} {stderr}"
    except Exception as e:
        return False, str(e)

def convert_mkv_to_mp4(src_path, dst_path, overwrite=False):
    """
    Convert MKV to MP4 using Subler, with ffmpeg fallback.
    Returns True on success, False on failure.
    """
    src_abs = os.path.abspath(src_path)
    dst_abs = os.path.abspath(dst_path)

    if not os.path.exists(src_abs):
        error(f"Source file does not exist: {src_abs}")
        return False

    if os.path.exists(dst_abs) and not overwrite:
        warn(f"Destination exists, skipping: {dst_abs}")
        return True

    # Try Subler first if available
    if is_subler_installed():
        info("Trying Subler...")
        success, msg = convert_with_subler(src_abs, dst_abs)
        if success:
            return True
        warn(f"Subler failed: {msg}")
    else:
        warn("Subler not installed, skipping.")

    # Fallback to ffmpeg
    if shutil.which("ffmpeg"):
        info("Using ffmpeg fallback (stream copy)...")
        if convert_with_ffmpeg(src_abs, dst_abs):
            return True
        else:
            error("ffmpeg conversion failed")
    else:
        error("ffmpeg not available and Subler failed/not installed")

    return False

def batch_convert(source_dir, dest_dir=None, overwrite=False, auto_install=False):
    """
    Batch convert all MKV files in source_dir to MP4 in dest_dir.
    """
    src_path = Path(source_dir).expanduser().resolve()
    if not src_path.exists() or not src_path.is_dir():
        error(f"Source directory does not exist: {src_path}")
        return False

    if dest_dir is None:
        dest_dir = str(src_path) + "-converted"
    dst_path = Path(dest_dir).expanduser().resolve()
    dst_path.mkdir(parents=True, exist_ok=True)

    info(f"Source: {src_path}")
    info(f"Destination: {dst_path}")

    # Find all MKV files (case-insensitive)
    mkv_files = list(src_path.glob("*.mkv")) + list(src_path.glob("*.MKV"))
    if not mkv_files:
        warn("No MKV files found in source directory.")
        return True

    info(f"Found {len(mkv_files)} MKV file(s) to convert.")

    # Check Subler
    if not is_subler_installed():
        warn("Subler is not installed.")
        if auto_install:
            info("Auto-install enabled. Installing Subler...")
            if not install_subler():
                error("Cannot proceed without Subler. Please install manually from https://subler.org/")
                return False
        else:
            response = input("Do you want me to download and install Subler now? (yes/no): ").strip().lower()
            if response == "yes":
                if not install_subler():
                    error("Installation failed. Aborting.")
                    return False
            else:
                error("Subler is required. Please install it from https://subler.org/ and re-run.")
                return False

    # Ensure Subler or ffmpeg is available
    if not is_subler_installed() and not shutil.which("ffmpeg"):
        error("Neither Subler nor ffmpeg is available. Cannot convert.")
        return False

    # Convert each file
    success_count = 0
    fail_count = 0
    for i, mkv_file in enumerate(mkv_files, 1):
        mp4_file = dst_path / (mkv_file.stem + ".mp4")
        info(f"[{i}/{len(mkv_files)}] Converting: {mkv_file.name}")
        if convert_mkv_to_mp4(mkv_file, mp4_file, overwrite):
            success_count += 1
        else:
            fail_count += 1

    # Summary
    print()
    info(f"Conversion complete: {success_count} succeeded, {fail_count} failed.")
    info(f"MP4 files are in: {dst_path}")
    return True

def main():
    parser = argparse.ArgumentParser(description="Convert MKV files to MP4 using Subler/ffmpeg")
    parser.add_argument("--source", "-s", required=True, help="Source directory containing MKV files")
    parser.add_argument("--dest", "-d", help="Destination directory for MP4 files (default: source-converted)")
    parser.add_argument("--overwrite", "-o", action="store_true", help="Overwrite existing MP4 files")
    parser.add_argument("--auto-install", "-a", action="store_true", help="Automatically install Subler if missing")

    args = parser.parse_args()

    try:
        batch_convert(args.source, args.dest, args.overwrite, args.auto_install)
    except KeyboardInterrupt:
        print("\nInterrupted.")
        sys.exit(1)
    except Exception as e:
        error(f"Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
