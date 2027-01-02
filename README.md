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

## Fedora 45 (x86_64)

Download the [Fedora RPM](https://github.com/thegreatkashif/downlink/releases/latest/download/downlink-1.0.1-1.x86_64.rpm). Open a terminal in the download folder and install it with DNF.

```sh
sudo dnf install ./downlink-1.0.1-1.x86_64.rpm
```

Launch **Downlink** from your applications menu or run `downlink` as your regular user. The RPM is unsigned. DNF installs the desktop dependencies, including Tkinter and Node.js. You can remove the package with `sudo dnf remove downlink`.

## Linux from source

Install Python 3.10 or newer with Tkinter, venv and ensurepip, Node.js 22 or newer, and xdg-utils. For CPUs other than x86_64, install FFmpeg and ffprobe with the codecs listed in `fedora_tools.py`.

```sh
git clone https://github.com/thegreatkashif/downlink.git
cd downlink
python3 Downlink.py
```

The Fedora RPM CI installs the package before provisioning extra test-only dependencies. It uses the full RPM Fusion FFmpeg and a local wheelhouse for yt-dlp, so the desktop smoke test does not depend on live GitHub release discovery or PyPI downloads. The test starts with an empty Downlink data directory, runs the normal setup, opens the GUI and converts a generated silent test clip into all supported formats. Private FFmpeg archive handling is covered separately by offline unit tests.

### First download on Linux

Downlink creates a private Python environment for [yt-dlp](https://github.com/yt-dlp/yt-dlp) under `$XDG_DATA_HOME/downlink` (normally `~/.local/share/downlink`). Use **Update downloader** to refresh yt-dlp. If the system FFmpeg lacks required encoders, Downlink on x86_64 downloads [FFmpeg and ffprobe](https://github.com/FFmpeg-Builds/FFmpeg-Builds) into the same data directory and verifies the archive against the SHA-256 digest reported by GitHub. This leaves system packages unchanged. Allow about 1 GB free for setup. Removing the RPM leaves this per-user data in place.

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
