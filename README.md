# Downlink

A Linux desktop app for saving a single YouTube video or extracting its audio. Choose a format, set a resolution limit, and pick a destination folder. Downlink defaults to Downloads and adds a number to duplicate filenames.

## Run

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
