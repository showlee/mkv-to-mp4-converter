"""
Subler AppleScript control wrapper.
"""

import subprocess

def run_applescript(script: str) -> tuple[str, str, int]:
    """Execute AppleScript and return (stdout, stderr, returncode)."""
    proc = subprocess.run(
        ["osascript", "-e", script],
        capture_output=True,
        text=True,
        timeout=30
    )
    return proc.stdout.strip(), proc.stderr.strip(), proc.returncode

def is_subler_running() -> bool:
    """Check if Subler app is currently running."""
    script = 'application "Subler" is running'
    stdout, _, code = run_applescript(script)
    if code == 0:
        return stdout.strip() == "true"
    # osascript returns non-zero if app not running
        return False

def launch_subler() -> bool:
    """Launch Subler application."""
    script = 'tell application "Subler" to activate'
    _, _, code = run_applescript(script)
    return code == 0

def import_file(filepath: str) -> bool:
    """Import a file into Subler (opens it)."""
    # This is combined with save in convert_mkv_to_mp4 to minimize round trips
    return True  # Handled in main script

def save_document(dst_path: str) -> tuple[bool, str]:
    """Save the front document to dst_path."""
    script = f'''
    tell application "Subler"
        set dstFile to POSIX file "{dst_path}" as alias
        try
            save front document in dstFile
            return "OK"
        on error errMsg
            return "ERROR: " & errMsg
        end try
    end tell
    '''
    stdout, stderr, code = run_applescript(script)
    return (code == 0 and "ERROR" not in stdout), stdout

def close_front_document() -> bool:
    """Close the front document without saving."""
    script = '''
    tell application "Subler"
        try
            close front document
            return "OK"
        on error errMsg
            return "ERROR: " & errMsg
        end try
    end tell
    '''
    stdout, stderr, code = run_applescript(script)
    return code == 0 and "ERROR" not in stdout

def convert_file(src_path: str, dst_path: str, overwrite=False) -> bool:
    """
    Full conversion: open MKV, save as MP4, close.
    Returns True if successful.
    """
    src_abs = os.path.abspath(src_path)
    dst_abs = os.path.abspath(dst_path)

    if os.path.exists(dst_abs) and not overwrite:
        return True  # Skip

    script = f'''
    tell application "Subler"
        activate
        delay 0.5
        set srcFile to POSIX file "{src_abs}" as alias
        set dstFile to POSIX file "{dst_abs}" as alias
        try
            open srcFile
            delay 1
            save front document in dstFile
            delay 0.5
            close front document
            return "OK"
        on error errMsg
            try
                close front document
            end try
            return "ERROR: " & errMsg
        end try
    end tell
    '''
    stdout, stderr, code = run_applescript(script)
    return code == 0 and "ERROR" not in stdout
