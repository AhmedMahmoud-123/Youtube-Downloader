# 🎬 YT-DLP Downloader

A simple **Python GUI for downloading videos and audio using yt-dlp**.

## ✨ Features

* 🎥 Download videos in available formats
* 🎵 Download and convert audio to M4A
* 🖼️ Embed thumbnails into audio files
* 🎤 Add artist/uploader metadata
* 📊 Show download progress, speed, size, and ETA
* 📁 Choose your download location
* ⚡ Responsive GUI using background threads

## 🛠️ Built With

* Python
* Tkinter
* yt-dlp
* FFmpeg

## 📋 Requirements

* Python 3.9+
* [yt-dlp](https://github.com/yt-dlp/yt-dlp)
* [FFmpeg](https://ffmpeg.org/)

Install yt-dlp:

```bash
pip install -U yt-dlp
```

Make sure both `yt-dlp` and `ffmpeg` are available in your system `PATH`.

## 🚀 Usage

Clone the repository:

```bash
git clone https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
cd YOUR-REPOSITORY
```

Run the application:

```bash
python main.py
```

Then:

1. Paste the video URL.
2. Choose where to save the file.
3. Select **Video** or **Audio**.
4. Click **Fetch Formats**.
5. Select a format.
6. Click **Download**.

## 🎵 Audio

Audio downloads are automatically processed with:

* M4A conversion
* Thumbnail embedding
* Artist/uploader metadata
* Audio metadata
