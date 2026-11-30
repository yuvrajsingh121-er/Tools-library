# 🎬 YT AI Clipper

A lightweight, local-first web application built with **Python**, **yt-dlp**, **FFmpeg**, and **Google Gemini API** that downloads YouTube videos, splits them into custom-length or timestamp-specific clips, crops them to `9:16` vertical format for Shorts/Reels, and burns AI-generated captions directly into the video.

Designed with **zero external DLL dependencies** (using Python's built-in `ThreadingHTTPServer`) to run smoothly on Windows 11 without triggering Smart App Control / Application Control policy blocks.

---

## ✨ Features

* **YouTube Metadata Preview:** Fetch video title and exact duration directly from any YouTube link (`watch`, `shorts`, or `youtu.be`).
* **Two Clipping Modes:**
  * **Fixed Clip Length:** Automatically splits an entire video (or a specific `From` – `To` range) into equal-duration clips (`15s`, `30s`, `60s`, `5m`, or custom seconds).
  * **Custom Timestamps:** Add multiple `(Start, End)` pairs to extract specific segments in one batch.
* **AI Auto-Captions (Gemini 2.5 Flash):** Extracts lightweight mono audio, transcribes speech into punchy SRT subtitles (supports English, Hindi, and Hinglish), and hard-burns Shorts-style bold yellow captions onto the video.
* **9:16 Vertical Crop:** One-click center crop to convert standard `16:9` horizontal videos into `9:16` vertical clips for YouTube Shorts and Instagram Reels.
* **Smart Packaging & Cleanup:** Downloads a single `.mp4` if one clip is generated, or bundles multiple clips into a `.zip` archive—automatically cleaning up temporary files afterward.

---

## 🛠️ Tech Stack

* **Backend:** Python 3.10+ (`http.server`, `subprocess`, `urllib.request`, `zipfile`)
* **Frontend:** HTML5, Tailwind CSS (CDN), Vanilla JavaScript
* **Media Engine:** `yt-dlp` & `FFmpeg`
* **AI Transcription:** Google Gemini 2.5 Flash REST API

---

## 📋 Prerequisites (Windows 11)

1. **Python 3.10+** installed and added to PATH.
2. **FFmpeg** installed on your system:
   ```powershell
   winget install Gyan.FFmpeg
