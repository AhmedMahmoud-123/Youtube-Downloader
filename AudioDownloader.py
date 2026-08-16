import os, subprocess, json, threading, re
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

class YTDlpGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("YT-DLP Video & Audio Downloader")
        self.root.geometry("580x430")
        self.root.resizable(False, False)

        self.format_map = {}
        self.save_dir_var = tk.StringVar(value=os.path.join(os.path.expanduser("~"), "Downloads"))
        self.media_type_var = tk.StringVar(value="v")
        self.progress_var = tk.DoubleVar()

        self.setup_ui()
        self.check_ytdlp()

    def check_ytdlp(self):
        try:
            subprocess.run(["yt-dlp", "--version"], capture_output=True, check=True)
        except Exception:
            messagebox.showwarning("Warning", "yt-dlp was not found in system PATH.")

    def setup_ui(self):
        # URL Input
        tk.Label(self.root, text="Video URL:", font=("Arial", 10, "bold")).pack(pady=(15, 2))
        self.url_entry = tk.Entry(self.root, width=65, font=("Arial", 10))
        self.url_entry.pack(pady=2)

        # Directory Selector
        f_dir = tk.Frame(self.root)
        f_dir.pack(pady=6)
        tk.Label(f_dir, text="Save to:", font=("Arial", 9, "bold")).pack(side=tk.LEFT, padx=4)
        tk.Entry(f_dir, textvariable=self.save_dir_var, width=42, font=("Arial", 9), state="readonly").pack(side=tk.LEFT, padx=4)
        tk.Button(f_dir, text="Browse...", command=self.browse_folder, font=("Arial", 9)).pack(side=tk.LEFT)

        # Media Type Radio Buttons
        f_type = tk.Frame(self.root)
        f_type.pack(pady=4)
        tk.Radiobutton(f_type, text="Video ", variable=self.media_type_var, value="v", font=("Arial", 9)).pack(side=tk.LEFT, padx=10)
        tk.Radiobutton(f_type, text="Audio ", variable=self.media_type_var, value="a", font=("Arial", 9)).pack(side=tk.LEFT, padx=10)

        # Fetch Button & Format Selection
        self.fetch_btn = tk.Button(self.root, text="Fetch Formats", command=self.start_fetch, bg="#4CAF50", fg="white", font=("Arial", 9, "bold"))
        self.fetch_btn.pack(pady=6)

        tk.Label(self.root, text="Select Format:", font=("Arial", 9)).pack()
        self.format_combo = ttk.Combobox(self.root, state="disabled", width=55, font=("Arial", 9))
        self.format_combo.pack(pady=2)

        # Download Button
        self.download_btn = tk.Button(self.root, text="Download", command=self.start_download, state=tk.DISABLED, bg="#2196F3", fg="white", font=("Arial", 10, "bold"))
        self.download_btn.pack(pady=10)

        # Progress & Status
        ttk.Progressbar(self.root, variable=self.progress_var, maximum=100, length=480).pack(pady=(10, 5))
        self.status_label = tk.Label(self.root, text="Status: Waiting for input...", font=("Arial", 9), fg="#555")
        self.status_label.pack()

    def browse_folder(self):
        if folder := filedialog.askdirectory(initialdir=self.save_dir_var.get(), title="Select Directory"):
            self.save_dir_var.set(folder)

    def update_status(self, text):
        self.root.after(0, lambda: self.status_label.config(text=text))

    def run_thread(self, target, *args):
        threading.Thread(target=target, args=args, daemon=True).start()

    def start_fetch(self):
        url = self.url_entry.get().strip()
        if not url:
            return messagebox.showwarning("Warning", "Please enter a URL first.")

        self.fetch_btn.config(state=tk.DISABLED)
        self.download_btn.config(state=tk.DISABLED)
        self.format_combo.config(state="disabled")
        self.format_combo.set("")
        self.update_status("Fetching media info... Please wait.")
        self.run_thread(self.fetch_formats, url)

    def fetch_formats(self, url):
        media_type = self.media_type_var.get()
        try:
            res = subprocess.run(["yt-dlp", url, "--dump-json"], capture_output=True, text=True, check=True)
            info = json.loads(res.stdout)
        except Exception:
            self.update_status("Status: Fetch failed.")
            self.root.after(0, lambda: [messagebox.showerror("Error", "Failed to fetch video details."), self.fetch_btn.config(state=tk.NORMAL)])
            return

        self.format_map.clear()
        display_list = []

        for f in info.get("formats", []):
            vcodec, acodec = f.get("vcodec"), f.get("acodec")
            if media_type == "a" and vcodec == "none" and acodec != "none":
                abr = f.get("abr")
                bitrate = f"{int(abr)}kbps" if abr else "Unknown Bitrate"
                disp = f"Audio ({bitrate}) - {f.get('ext', 'N/A')}"
            elif media_type == "v" and vcodec != "none" and acodec != "none":
                res_str = f"{f.get('height')}p" if f.get("height") else f.get("resolution", "Unknown")
                disp = f"{res_str} - {f.get('ext', 'N/A')} [Video + Audio]"
            else:
                continue

            if disp not in self.format_map:
                self.format_map[disp] = f["format_id"]
                display_list.append(disp)

        def update_ui():
            if display_list:
                self.format_combo["values"] = display_list
                self.format_combo.config(state="readonly")
                self.format_combo.current(0)
                self.download_btn.config(state=tk.NORMAL)
                self.update_status("Status: Formats loaded! Select one to download.")
            else:
                self.update_status("Status: No matching formats found.")
            self.fetch_btn.config(state=tk.NORMAL)

        self.root.after(0, update_ui)

    def start_download(self):
        url, sel = self.url_entry.get().strip(), self.format_combo.get()
        if not url or not sel or sel not in self.format_map:
            return messagebox.showerror("Error", "Invalid selection.")

        self.progress_var.set(0)
        self.fetch_btn.config(state=tk.DISABLED)
        self.download_btn.config(state=tk.DISABLED)
        self.run_thread(self.download_media, url, self.format_map[sel], self.save_dir_var.get())

    def download_media(self, url, format_id, save_dir):
        media_type = self.media_type_var.get()
        out_tmpl = os.path.join(save_dir, "%(title)s.%(ext)s")

        if media_type == "a":
            cmd = [
                "yt-dlp", url, "-f", format_id, "-o", out_tmpl,
                "-x", 
                "--audio-format", "m4a",  
                "--convert-thumbnails", "jpg", 
                "--embed-thumbnail",
                "--embed-metadata", 
                "--parse-metadata", "%(uploader|)s:%(meta_artist)s",
                
                "--postprocessor-args", "ThumbnailsConvertor:-vf crop=ih:ih",
                
                "--postprocessor-args", "ExtractAudio+ffmpeg_o:-id3v2_version 3",
                
                "--newline"
            ]
        else:
            cmd = ["yt-dlp", url, "-f", format_id, "-o", out_tmpl, "--newline"]

        try:
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
            for line in proc.stdout:
                if "[download]" in line and "%" in line:
                    p = re.search(r"([\d\.]+)%", line)
                    s = re.search(r"of\s+~?([\d\.]+\w+)", line)
                    sp = re.search(r"at\s+([\d\.]+\w+/s)", line)
                    e = re.search(r"ETA\s+([\d:]+)", line)
                    if p:
                        pct = float(p.group(1))
                        self.root.after(0, lambda val=pct: self.progress_var.set(val))
                        txt = f"Downloading: {pct}% | Size: {s.group(1) if s else '?'} | Speed: {sp.group(1) if sp else '?'} | ETA: {e.group(1) if e else '?'}"
                        self.update_status(txt)
                elif "thumbnail" in line.lower():
                    self.update_status("Processing thumbnail...")
                elif "metadata" in line.lower():
                    self.update_status("Adding music metadata...")
                elif any(k in line for k in ["ExtractAudio", "Converting", "Post-process"]):
                    self.update_status("Converting audio...")

            proc.wait()
            success = proc.returncode == 0
            
            def finish():
                if success:
                    self.progress_var.set(100)
                    self.update_status("Status: ✅ Complete!")
                    messagebox.showinfo("Success", f"{'Audio' if media_type == 'a' else 'Video'} download completed successfully!\n\nSaved to:\n{save_dir}")
                else:
                    self.update_status("Status: ❌ Download failed.")
                    messagebox.showerror("Error", "Download failed. Verify yt-dlp and FFmpeg installation.")
                self.fetch_btn.config(state=tk.NORMAL)
                self.download_btn.config(state=tk.NORMAL)

            self.root.after(0, finish)

        except Exception as e:
            self.update_status(f"Error: {e}")
            self.root.after(0, lambda: [messagebox.showerror("Error", str(e)), self.fetch_btn.config(state=tk.NORMAL), self.download_btn.config(state=tk.NORMAL)])

if __name__ == "__main__":
    root = tk.Tk()
    app = YTDlpGUI(root)
    root.mainloop()