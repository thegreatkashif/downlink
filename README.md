# Downlink

A Windows and Linux desktop app for saving a single YouTube video or extracting its audio. Choose a format, set a resolution limit, and pick a destination folder. Downlink defaults to Downloads and adds a number to duplicate filenames.

## Windows 10 and 11 (x64)

[Download Downlink.exe](https://github.com/thegreatkashif/downlink/releases/latest/download/Downlink.exe) from [GitHub Releases](https://github.com/thegreatkashif/downlink/releases/latest) and double-click it. Python is included. The executable is unsigned, so Windows may show a publisher warning. To check the file, compare the release checksum with the output of `Get-FileHash .\Downlink.exe -Algorithm SHA256` in PowerShell.

Your first download also installs [yt-dlp](https://github.com/yt-dlp/yt-dlp), [Node.js](https://nodejs.org/) and [FFmpeg](https://github.com/GyanD/codexffmpeg) under `%LOCALAPPDATA%\Downlink\tools-v1`. Downlink checks each download against a pinned SHA-256 hash. Allow a few minutes and about 1 GB of free space for setup. **Update downloader** runs the yt-dlp updater. To uninstall, delete the EXE and the `%LOCALAPPDATA%\Downlink` folder.

### Build from source on Windows

With Python 3.13 x64 and Tkinter installed, run these commands from the repository folder in PowerShell.

```powershell
py -3.13 -m pip install pyinstaller
py -3.13 -m PyInstaller --clean --onefile --windowed --noupx Downlink.py
Start-Process .\dist\Downlink.exe -ArgumentList '--smoke-test' -Wait -PassThru
```

The test opens the UI, installs the tools and converts a silent test clip into each format. It exits with code 0 on success. On failure, check `smoke-error.log`.

## Linux

Install Python 3.10 or newer with Tkinter and venv, FFmpeg with ffprobe, and Node.js 22 or newer. Make sure `python3`, `ffmpeg`, `ffprobe`, and `node` are on your PATH.

```sh
git clone https://github.com/thegreatkashif/downlink.git
cd downlink
python3 Downlink.py
```

The first download creates a local Python environment in `.downlink-env` and installs [yt-dlp](https://github.com/yt-dlp/yt-dlp) with its default dependencies. This requires an internet connection and a writable checkout. Use **Update downloader** to refresh yt-dlp if YouTube changes.

## Save a video or audio file

1. Paste a YouTube video or Shorts link.
2. Choose **Video** or **Audio only**, then select a format.
3. For video, choose **Best available** or a maximum resolution from 144p to 2160p.
4. Select a folder and click **Download**. Use **Open folder** to find the result.

| Video | Audio |
| --- | --- |
| MP4, MKV, WebM, MOV, AVI, WMV, OGV, TS, FLV | MP3, M4A, WAV, FLAC, Opus, OGG, AAC, AIFF, WMA |

MKV preserves the selected streams without re-encoding. Other formats may require conversion and depend on your FFmpeg build. The resolution limit selects an available stream. It does not upscale the source.

Playlists and ongoing live streams are unsupported. Only download content you have permission to save.
