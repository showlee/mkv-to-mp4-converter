# MKV to MP4 Converter

A simple OpenClaw skill to batch convert MKV video files to MP4 using Subler on macOS.

## Features

- Batch convert all `.mkv` files in a directory to `.mp4`
- Automatically checks for Subler installation
- Option to auto-install Subler if missing (downloads from GitHub releases)
- **ffmpeg fallback**: If Subler fails or produces invalid output, automatically uses ffmpeg stream copy
- Preserves metadata when possible
- Progress reporting
- Safe overwrite control

## Requirements

- macOS (Subler is macOS-only)
- **Subler app** (free, open source: https://subler.org/) - optional, will use ffmpeg if missing
- **ffmpeg** (recommended as fallback, most macOS have it pre-installed or via Homebrew)
  - Install: `brew install ffmpeg`

## Installation

This skill is installed at:
```
~/.openclaw/workspace/skills/mkv-to-mp4-converter/
```

No additional Python packages required (uses only stdlib).

## Usage

### Via OpenClaw

Simply ask:
```
Convert all MKV files in ~/Downloads/Videos to MP4
```

The agent will:
1. Check for Subler
2. Convert files
3. Save to `~/Downloads/Videos-converted/` by default

### Direct CLI

```bash
python scripts/convert.py --source ~/path/to/mkv/files [--dest output_dir] [--overwrite] [--auto-install]
```

Examples:

```bash
# Basic conversion (auto-create destination)
python scripts/convert.py --source ~/Videos

# Specify destination
python scripts/convert.py --source ~/Videos --dest ~/Videos/MP4

# Overwrite existing MP4 files
python scripts/convert.py --source ~/Videos --overwrite

# Auto-install Subler if missing
python scripts/convert.py --source ~/Videos --auto-install
```

## How It Works

1. Scans source directory for `.mkv` and `.MKV` files
2. Checks if Subler is installed at `/Applications/Subler.app`
3. If missing, offers to download and install (default: ask)
4. For each MKV file:
   - **First try Subler**: Uses AppleScript to open MKV, save as MP4, close
   - **Verify output**: Checks if MP4 has valid video/audio streams
   - **If Subler fails or output invalid**: Automatically falls back to `ffmpeg -c copy` (stream copy, no re-encode)
5. Reports success/failure for each file

## Subler Automation

This skill uses Subler's built-in AppleScript support (`Subler Automation Suite`):

- `import file` — Opens a file
- `save as` — Saves document to new format
- `close document` — Closes document

No third-party automation tools needed.

## Notes

- Conversion speed depends on file size and system performance
- Ensure sufficient disk space (MKV + MP4 during conversion)
- Subler defaults to H.264 video and AAC audio in MP4 container
- Some MKV files with exotic codecs may not convert correctly

## Troubleshooting

**Subler not found**
- Install from https://subler.org/
- Or use `--auto-install yes` to auto-download
- Note: ffmpeg fallback works without Subler

**Conversion fails for a specific file**
- Check if the MKV file is corrupted or uses unsupported codecs
- Try opening the file manually in Subler to verify
- ffmpeg fallback handles most codecs automatically

**AppleScript errors**
- Ensure Subler is properly installed in `/Applications`
- Grant necessary permissions if macOS asks for Accessibility access
- Restart Subler and try again

**ffmpeg not found**
- Install ffmpeg: `brew install ffmpeg`
- The skill needs ffmpeg for fallback conversion

## License

MIT
