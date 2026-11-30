import base64
import json
import os
import subprocess
import urllib.request
import uuid
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse
import yt_dlp

# Yahan apni Gemini API key dalein ya environment variable set karein
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "YOUR_GEMINI_API_KEY")

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>YT AI Clipper</title>
    <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-gray-950 text-white min-h-screen flex items-center justify-center p-6">
    <div class="bg-gray-900 border border-gray-800 p-8 rounded-2xl shadow-2xl w-full max-w-xl">
        <h1 class="text-2xl font-bold mb-1 text-blue-400">YouTube AI Clip Cutter</h1>
        <p class="text-xs text-gray-400 mb-6">Cut clips by custom length + Auto-burn AI Captions</p>
        
        <label class="block text-sm font-medium mb-1 text-gray-300">YouTube Video Link</label>
        <div class="flex gap-2 mb-4">
            <input id="url" type="text" placeholder="https://www.youtube.com/watch?v=..." 
                class="w-full p-2.5 rounded-lg bg-gray-800 border border-gray-700 focus:outline-none focus:border-blue-500 text-sm">
            <button onclick="fetchInfo()" class="bg-gray-700 hover:bg-gray-600 px-4 rounded-lg text-sm font-medium">Check</button>
        </div>

        <div id="video-info" class="hidden bg-gray-800/70 border border-gray-700 p-3 rounded-lg mb-5 text-xs">
            <p id="v-title" class="font-semibold text-white truncate"></p>
            <p id="v-duration" class="text-blue-400 mt-1"></p>
        </div>

        <div class="grid grid-cols-2 gap-2 bg-gray-800 p-1 rounded-lg mb-5">
            <button id="tab-auto" onclick="switchMode('auto_length')" 
                class="py-2 rounded-md text-sm font-medium bg-blue-600 text-white transition">Fixed Clip Length</button>
            <button id="tab-custom" onclick="switchMode('custom')" 
                class="py-2 rounded-md text-sm font-medium text-gray-400 hover:text-white transition">Custom Timestamps</button>
        </div>

        <div id="panel-auto" class="space-y-4 mb-5">
            <div>
                <label class="block text-sm mb-1 text-gray-300">Har Clip Ki Length (Seconds mein)</label>
                <div class="flex gap-2">
                    <input id="clip-duration" type="number" value="30" min="2"
                        class="w-full p-2.5 rounded-lg bg-gray-800 border border-gray-700 text-sm">
                    <button onclick="setDuration(15)" class="px-3 bg-gray-800 border border-gray-700 rounded-lg text-xs hover:bg-gray-700">15s</button>
                    <button onclick="setDuration(30)" class="px-3 bg-gray-800 border border-gray-700 rounded-lg text-xs hover:bg-gray-700">30s</button>
                    <button onclick="setDuration(60)" class="px-3 bg-gray-800 border border-gray-700 rounded-lg text-xs hover:bg-gray-700">60s</button>
                    <button onclick="setDuration(300)" class="px-3 bg-gray-800 border border-gray-700 rounded-lg text-xs hover:bg-gray-700">5m</button>
                </div>
            </div>
            <div class="grid grid-cols-2 gap-3">
                <div>
                    <label class="block text-xs mb-1 text-gray-400">From Time (Optional)</label>
                    <input id="range-start" type="text" placeholder="00:00:00" class="w-full p-2 rounded-lg bg-gray-800 border border-gray-700 text-sm">
                </div>
                <div>
                    <label class="block text-xs mb-1 text-gray-400">To Time (Optional)</label>
                    <input id="range-end" type="text" placeholder="End of video" class="w-full p-2 rounded-lg bg-gray-800 border border-gray-700 text-sm">
                </div>
            </div>
        </div>

        <div id="panel-custom" class="hidden mb-5">
            <div class="flex items-center justify-between mb-2">
                <span class="text-xs text-gray-400">Start & End Time (HH:MM:SS ya Seconds)</span>
                <button onclick="addRow()" class="text-xs bg-blue-600 hover:bg-blue-500 px-2.5 py-1 rounded">+ Add Clip</button>
            </div>
            <div id="clips-container" class="space-y-2 max-h-48 overflow-y-auto">
                <div class="flex gap-2 clip-row">
                    <input type="text" placeholder="Start (e.g. 00:01:10)" class="start w-1/2 p-2 rounded-lg bg-gray-800 border border-gray-700 text-sm">
                    <input type="text" placeholder="End (e.g. 00:01:45)" class="end w-1/2 p-2 rounded-lg bg-gray-800 border border-gray-700 text-sm">
                </div>
            </div>
        </div>

        <div class="space-y-2.5 mb-6">
            <label class="flex items-center gap-2 cursor-pointer text-sm text-gray-300">
                <input id="crop" type="checkbox" class="w-4 h-4 accent-blue-500 rounded">
                9:16 Vertical Crop (YouTube Shorts / Reels format)
            </label>
            <label class="flex items-center gap-2 cursor-pointer text-sm text-emerald-400 font-medium">
                <input id="captions" type="checkbox" checked class="w-4 h-4 accent-emerald-500 rounded">
                Add AI Auto-Captions (Burned-in Subtitles via Gemini)
            </label>
        </div>

        <button id="btn" onclick="processClips()" 
            class="w-full bg-green-600 hover:bg-green-500 font-semibold py-3 rounded-lg transition shadow-lg">
            Cut, Caption & Download
        </button>
        <p id="status" class="text-xs text-center mt-3 text-yellow-400 hidden">Processing video & generating AI captions... Please wait.</p>
    </div>

    <script>
        let currentMode = 'auto_length';
        function switchMode(mode) {
            currentMode = mode;
            document.getElementById('panel-auto').classList.toggle('hidden', mode !== 'auto_length');
            document.getElementById('panel-custom').classList.toggle('hidden', mode !== 'custom');
            document.getElementById('tab-auto').className = mode === 'auto_length' ? 'py-2 rounded-md text-sm font-medium bg-blue-600 text-white' : 'py-2 rounded-md text-sm font-medium text-gray-400';
            document.getElementById('tab-custom').className = mode === 'custom' ? 'py-2 rounded-md text-sm font-medium bg-blue-600 text-white' : 'py-2 rounded-md text-sm font-medium text-gray-400';
        }
        function setDuration(sec) { document.getElementById('clip-duration').value = sec; }
        function addRow() {
            const div = document.createElement('div');
            div.className = 'flex gap-2 clip-row';
            div.innerHTML = `<input type="text" placeholder="Start" class="start w-1/2 p-2 rounded-lg bg-gray-800 border border-gray-700 text-sm"><input type="text" placeholder="End" class="end w-1/2 p-2 rounded-lg bg-gray-800 border border-gray-700 text-sm">`;
            document.getElementById('clips-container').appendChild(div);
        }
        async function fetchInfo() {
            const url = document.getElementById('url').value.trim();
            if (!url) return alert('YouTube link paste karein!');
            const infoBox = document.getElementById('video-info');
            infoBox.classList.remove('hidden');
            document.getElementById('v-title').innerText = 'Fetching...';
            try {
                const res = await fetch('/info?url=' + encodeURIComponent(url));
                const data = await res.json();
                if (!res.ok) throw new Error(data.error);
                document.getElementById('v-title').innerText = data.title;
                document.getElementById('v-duration').innerText = `Duration: ${data.duration_string} (${data.duration}s)`;
            } catch (e) { document.getElementById('v-title').innerText = 'Error: ' + e.message; }
        }
        async function processClips() {
            const url = document.getElementById('url').value.trim();
            if (!url) return alert('YouTube link dalein!');
            const payload = {
                url, mode: currentMode,
                vertical_crop: document.getElementById('crop').checked,
                add_captions: document.getElementById('captions').checked,
                clip_duration: parseInt(document.getElementById('clip-duration').value) || 30,
                range_start: document.getElementById('range-start').value.trim(),
                range_end: document.getElementById('range-end').value.trim(),
                clips: []
            };
            if (currentMode === 'custom') {
                document.querySelectorAll('.clip-row').forEach(r => {
                    const s = r.querySelector('.start').value.trim(), e = r.querySelector('.end').value.trim();
                    if (s && e) payload.clips.push({ start: s, end: e });
                });
                if (!payload.clips.length) return alert('Kam se kam ek timestamp dalein!');
            }
            const btn = document.getElementById('btn'), status = document.getElementById('status');
            btn.disabled = true; status.classList.remove('hidden');
            try {
                const res = await fetch('/cut', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
                if (!res.ok) throw new Error(await res.text());
                const fname = res.headers.get('X-Filename') || 'yt_clips.zip';
                const blob = await res.blob();
                const a = document.createElement('a');
                a.href = URL.createObjectURL(blob); a.download = fname;
                document.body.appendChild(a); a.click(); a.remove();
            } catch (err) { alert('Error: ' + err.message); }
            finally { btn.disabled = false; status.classList.add('hidden'); }
        }
    </script>
</body>
</html>"""

def time_to_seconds(t):
    if not t: return 0.0
    parts = [float(p) for p in t.strip().split(":")]
    if len(parts) == 3: return parts[0]*3600 + parts[1]*60 + parts[2]
    if len(parts) == 2: return parts[0]*60 + parts[1]
    return parts[0]

def generate_srt_with_gemini(audio_path: str) -> str:
    if not GEMINI_API_KEY or GEMINI_API_KEY == "YOUR_GEMINI_API_KEY":
        raise Exception("GEMINI_API_KEY set nahi hai! app.py mein apni API key dalein.")

    with open(audio_path, "rb") as f:
        audio_b64 = base64.b64encode(f.read()).decode("utf-8")

    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
    prompt = (
        "Transcribe the spoken audio accurately into short, punchy video captions (max 4-6 words per subtitle block). "
        "Output ONLY valid SRT subtitle format with exact timestamps (00:00:00,000 --> 00:00:02,500). "
        "Do NOT wrap in markdown code fences or add any explanation."
    )

    payload = {
        "contents": [{
            "parts": [
                {"text": prompt},
                {"inline_data": {"mime_type": "audio/mp3", "data": audio_b64}}
            ]
        }]
    }

    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        result = json.loads(resp.read().decode("utf-8"))
        srt_text = result["candidates"][0]["content"]["parts"][0]["text"].strip()
        # Clean markdown fences if model includes them
        srt_text = srt_text.replace("```srt", "").replace("```", "").strip()
        return srt_text

class ClipperHandler(BaseHTTPRequestHandler):
    def send_json(self, code, data):
        body = json.dumps(data).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/":
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif parsed.path == "/info":
            url = parse_qs(parsed.query).get("url", [""])[0]
            try:
                with yt_dlp.YoutubeDL({"quiet": True}) as ydl:
                    info = ydl.extract_info(url, download=False)
                    self.send_json(200, {
                        "title": info.get("title"),
                        "duration": info.get("duration"),
                        "duration_string": info.get("duration_string"),
                    })
            except Exception as e:
                self.send_json(400, {"error": str(e)})

    def do_POST(self):
        if self.path != "/cut": return
        length = int(self.headers.get("Content-Length", 0))
        req = json.loads(self.rfile.read(length).decode("utf-8"))
        temp_files = []
        final_outputs = []
        session_id = uuid.uuid4().hex[:6]
        ydl_opts = {"format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best", "quiet": True}

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(req["url"], download=False)
                total_duration = info.get("duration", 0)
                has_sep = "requested_formats" in info
                v_url = info["requested_formats"][0]["url"] if has_sep else None
                a_url = info["requested_formats"][1]["url"] if has_sep else None
                s_url = None if has_sep else info["url"]

            ranges = []
            if req["mode"] == "auto_length":
                dur = int(req.get("clip_duration", 30))
                s_sec = time_to_seconds(req.get("range_start"))
                e_sec = time_to_seconds(req.get("range_end")) if req.get("range_end") else total_duration
                e_sec = min(e_sec, total_duration)
                curr = s_sec
                while curr < e_sec:
                    nxt = min(curr + dur, e_sec)
                    if nxt - curr >= 1: ranges.append((str(curr), str(nxt)))
                    curr = nxt
            else:
                ranges = [(c["start"], c["end"]) for c in req.get("clips", [])]

            for idx, (st, en) in enumerate(ranges[:30], start=1):
                raw_clip = f"raw_{session_id}_{idx:02d}.mp4"
                final_clip = f"clip_{session_id}_part{idx:02d}.mp4"
                temp_files.append(raw_clip)

                inputs = ["-ss", st, "-to", en, "-i", v_url, "-ss", st, "-to", en, "-i", a_url] if has_sep else ["-ss", st, "-to", en, "-i", s_url]
                vf_crop = ["-vf", "crop=ih*(9/16):ih"] if req.get("vertical_crop") else []

                # Step 1: Cut clip
                subprocess.run(["ffmpeg", "-y", *inputs, *vf_crop, "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", raw_clip], check=True)

                # Step 2: Generate & Burn AI Captions if enabled
                if req.get("add_captions"):
                    audio_mp3 = f"aud_{session_id}_{idx:02d}.mp3"
                    srt_file = f"sub_{session_id}_{idx:02d}.srt"
                    temp_files.extend([audio_mp3, srt_file, final_clip])

                    # Extract lightweight audio for fast API upload
                    subprocess.run(["ffmpeg", "-y", "-i", raw_clip, "-vn", "-ar", "16000", "-ac", "1", "-b:a", "48k", audio_mp3], check=True)
                    srt_content = generate_srt_with_gemini(audio_mp3)
                    with open(srt_file, "w", encoding="utf-8") as sf:
                        sf.write(srt_content)

                    # Burn bold Shorts-style captions
                    style = "FontName=Arial,FontSize=16,Bold=1,PrimaryColour=&H0000FFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,Alignment=2,MarginV=35"
                    subprocess.run([
                        "ffmpeg", "-y", "-i", raw_clip,
                        "-vf", f"subtitles={srt_file}:force_style='{style}'",
                        "-c:v", "libx264", "-preset", "veryfast", "-c:a", "copy", final_clip
                    ], check=True)
                    final_outputs.append(final_clip)
                else:
                    final_outputs.append(raw_clip)

            if len(final_outputs) == 1:
                final_path, dl_name, ctype = final_outputs[0], "yt_clip.mp4", "video/mp4"
            else:
                zip_name = f"yt_clips_{session_id}.zip"
                with zipfile.ZipFile(zip_name, "w") as zf:
                    for f in final_outputs: zf.write(f)
                temp_files.append(zip_name)
                final_path, dl_name, ctype = zip_name, "yt_clips.zip", "application/zip"

            with open(final_path, "rb") as f: file_bytes = f.read()
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("X-Filename", dl_name)
            self.send_header("Content-Length", str(len(file_bytes)))
            self.end_headers()
            self.wfile.write(file_bytes)
        except Exception as e:
            err = str(e).encode("utf-8")
            self.send_response(500)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(err)))
            self.end_headers()
            self.wfile.write(err)
        finally:
            for p in temp_files:
                if os.path.exists(p):
                    try: os.remove(p)
                    except Exception: pass

if __name__ == "__main__":
    print("Server running at http://127.0.0.1:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), ClipperHandler).serve_forever()
