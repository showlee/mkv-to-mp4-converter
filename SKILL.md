---
name: mkv-to-mp4-converter
description: Convert MKV video files to MP4 using Subler on macOS. Automatically checks for Subler installation and offers to install if missing. Batch convert multiple files from a source directory to a destination directory.
trigger: Use when user wants to convert MKV to MP4, mentions "convert mkv to mp4", "batch convert videos", "mkv to mp4 converter", or provides a folder with MKV files.
---

# MKV to MP4 Converter

Convert MKV video files to MP4 format using Subler on macOS.

## Prerequisites

- **macOS** only (Subler is macOS-only)
- **Subler** app (free, open source: https://subler.org/)
- If Subler is not installed, the skill can optionally download and install it automatically.

## Usage

### Basic Conversion

User: "Convert all MKV files in ~/Downloads/Videos to MP4"

The skill will:
1. Check if Subler is installed at `/Applications/Subler.app`
2. If missing, ask permission to download and install from https://subler.org/
3. Scan source directory for `.mkv` files
4. Use Subler (via AppleScript) to convert each file to MP4
5. Save MP4 files to destination directory (default: same as source with `-converted` suffix)

### Parameters

When calling the skill, you can specify:

- `source_dir`: Path to folder containing MKV files (required)
- `dest_dir`: Path where MP4 files will be saved (optional, defaults to `source_dir- converted`)
- `overwrite`: Whether to overwrite existing MP4 files (default: false)
- `auto_install`: If true, automatically download/install Subler if missing (default: ask user)

## Workflow

1. **Validate** source directory exists and contains MKV files
2. **Check Subler**:
   - If `/Applications/Subler.app` exists → use it
   - If not, check `auto_install` flag:
     - `true` → download ZIP from https://github.com/SublerApp/Subler/releases and install
     - `false` → ask user to install manually, then retry
3. **Convert each file**:
   - Use AppleScript to tell Subler to:
     - Open the MKV file
     - Save as MP4 to destination
     - Close document
   - Show progress (file N of M)
4. **Report results**:
   - Number of files converted
   - List any failures
   - Output directory path

## AppleScript Integration

Subler supports AppleScript automation through its scripting dictionary (`Subler Automation Suite`):

- `import file` — Load a file into Subler
- `save as` — Save the document to a new file (MP4)
- `close document` — Close the document

We use `osascript` to control Subler without requiring manual GUI interaction.

## Error Handling

- If Subler crashes during conversion, report the error and suggest checking the file
- If a file already exists in destination and `overwrite=false`, skip with warning
- If source file is not valid MKV, log and continue with next file

## Example Commands

```bash
# Convert all MKV files in a folder
python scripts/convert.py --source ~/Videos --dest ~/Videos/MP4

# Auto-install Subler if missing
python scripts/convert.py --source ~/Videos --auto-install yes
```

## Notes

- Subler uses QuickTime-compatible codecs by default (H.264 video, AAC audio)
- Conversion preserves metadata (title, description, etc.) where possible
- Large files may take time; progress is shown per file
- Ensure you have enough disk space for both source and destination files
