import os
import subprocess
import json
import threading
import re
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

class YTDlpGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("YT-DLP Video & Audio Downloader")
        self.root.geometry("600x500")
        self.root.resizable(False, False)

        # Format String -> Format ID
        self.format_map = {}

        self.setup_ui()
        self.check_ytdlp()

    def setup_ui(self):

        # URL 
        tk.Label(
            self.root,
            text="Video URL:",
            font=("Arial", 11, "bold")
        ).pack(pady=(20, 5))

        self.url_entry = tk.Entry(
            self.root,
            width=60,
            font=("Arial", 10)
        )
        self.url_entry.pack(pady=5)

        #  Save Directory 
        dir_frame = tk.Frame(self.root)
        dir_frame.pack(pady=(5, 10))

        tk.Label(
            dir_frame,
            text="Save to:",
            font=("Arial", 10, "bold")
        ).pack(side=tk.LEFT, padx=5)

        default_dir = os.path.join(
            os.path.expanduser("~"),
            "Downloads"
        )

        self.save_dir_var = tk.StringVar(
            value=default_dir
        )

        self.dir_entry = tk.Entry(
            dir_frame,
            textvariable=self.save_dir_var,
            width=45,
            font=("Arial", 9),
            state="readonly"
        )
        self.dir_entry.pack(side=tk.LEFT, padx=5)

        self.browse_btn = tk.Button(
            dir_frame,
            text="Browse...",
            command=self.browse_folder,
            font=("Arial", 9)
        )
        self.browse_btn.pack(side=tk.LEFT, padx=5)

        #  Media Type 
        self.media_type_var = tk.StringVar(value="v")

        type_frame = tk.Frame(self.root)
        type_frame.pack(pady=5)

        tk.Radiobutton(
            type_frame,
            text="Video (Must have Audio)",
            variable=self.media_type_var,
            value="v",
            font=("Arial", 10)
        ).pack(side=tk.LEFT, padx=10)

        tk.Radiobutton(
            type_frame,
            text="Audio Only",
            variable=self.media_type_var,
            value="a",
            font=("Arial", 10)
        ).pack(side=tk.LEFT, padx=10)

        #  Fetch Formats 
        self.fetch_btn = tk.Button(
            self.root,
            text="Fetch Formats",
            command=self.start_fetch_thread,
            bg="#4CAF50",
            fg="white",
            font=("Arial", 10, "bold")
        )
        self.fetch_btn.pack(pady=10)

        #  Format Selection 
        tk.Label(
            self.root,
            text="Select Format:",
            font=("Arial", 11)
        ).pack(pady=(5, 0))

        self.format_combo = ttk.Combobox(
            self.root,
            state="disabled",
            width=55,
            font=("Arial", 10)
        )
        self.format_combo.pack(pady=5)

        #  Download Button 
        self.download_btn = tk.Button(
            self.root,
            text="Download",
            command=self.start_download_thread,
            state=tk.DISABLED,
            bg="#2196F3",
            fg="white",
            font=("Arial", 10, "bold")
        )
        self.download_btn.pack(pady=10)

        #  Progress Bar
        self.progress_var = tk.DoubleVar()

        self.progress_bar = ttk.Progressbar(
            self.root,
            variable=self.progress_var,
            maximum=100,
            length=500
        )
        self.progress_bar.pack(pady=(15, 5))

        #  Status 
        self.status_label = tk.Label(
            self.root,
            text="Status: Waiting for input...",
            font=("Arial", 9),
            fg="#555"
        )
        self.status_label.pack(pady=5)

    # Browse Folder
    def browse_folder(self):
        folder = filedialog.askdirectory(
            initialdir=self.save_dir_var.get(),
            title="Select Download Directory"
        )

        if folder:
            self.save_dir_var.set(folder)

    # Update Status
    def update_status(self, text):
        self.root.after(
            0,
            lambda: self.status_label.config(text=text)
        )

    # Start Fetch Thread
    def start_fetch_thread(self):

        url = self.url_entry.get().strip()

        if not url:
            messagebox.showwarning(
                "Warning",
                "Please enter a URL first."
            )
            return

        self.fetch_btn.config(state=tk.DISABLED)
        self.download_btn.config(state=tk.DISABLED)

        self.format_combo.config(state="disabled")
        self.format_combo.set("")

        self.update_status(
            "Fetching media info... Please wait."
        )

        threading.Thread(
            target=self.fetch_formats,
            args=(url,),
            daemon=True
        ).start()

    # Fetch Formats
    def fetch_formats(self, url):

        media_type = self.media_type_var.get()

        try:
            output = subprocess.run(
                [
                    "yt-dlp",
                    url,
                    "--dump-json"
                ],
                capture_output=True,
                text=True,
                check=True
            )

            info = json.loads(output.stdout)

        except subprocess.CalledProcessError:
            self.root.after(
                0,
                lambda: messagebox.showerror(
                    "Error",
                    "Failed to fetch video details.\n"
                    "Check the URL and try again."
                )
            )

            self.update_status(
                "Status: Fetch failed."
            )

            self.root.after(
                0,
                lambda: self.fetch_btn.config(
                    state=tk.NORMAL
                )
            )

            return

        except json.JSONDecodeError:
            self.update_status(
                "Status: Invalid JSON received from yt-dlp."
            )

            self.root.after(
                0,
                lambda: self.fetch_btn.config(
                    state=tk.NORMAL
                )
            )

            return

        if "formats" not in info:

            self.update_status(
                "Status: No formats found."
            )

            self.root.after(
                0,
                lambda: self.fetch_btn.config(
                    state=tk.NORMAL
                )
            )

            return

        filtered_formats = []
        self.format_map.clear()
        display_list = []

        # Filter Formats
        for f in info["formats"]:

            if media_type == "a":

                # Audio only
                if (
                    f.get("vcodec") == "none"
                    and f.get("acodec") != "none"
                ):
                    filtered_formats.append(f)

            else:

                # Video + Audio
                if (
                    f.get("vcodec") != "none"
                    and f.get("acodec") != "none"
                ):
                    filtered_formats.append(f)

        # Create Display Strings
        for f in filtered_formats:

            ext = f.get("ext", "N/A")
            format_id = f["format_id"]

            if media_type == "a":

                abr = f.get("abr")

                if abr:
                    bitrate = f"{int(abr)}kbps"
                else:
                    bitrate = "Unknown Bitrate"

                display_str = (
                    f"Audio ({bitrate}) - {ext}"
                )

            else:

                height = f.get("height")

                if height:
                    res_str = f"{height}p"
                else:
                    res_str = str(
                        f.get(
                            "resolution",
                            "Unknown"
                        )
                    )

                display_str = (
                    f"{res_str} - {ext} "
                    "[Video + Audio]"
                )

            # Prevent duplicate entries
            if display_str not in self.format_map:

                self.format_map[
                    display_str
                ] = format_id

                display_list.append(
                    display_str
                )

        # Show Formats
        if not display_list:

            self.update_status(
                "Status: No matching formats found."
            )

        else:

            self.update_status(
                "Status: Formats loaded! Select one to download."
            )

            self.root.after(
                0,
                lambda: self.populate_combobox(
                    display_list
                )
            )

        self.root.after(
            0,
            lambda: self.fetch_btn.config(
                state=tk.NORMAL
            )
        )

    # Populate ComboBox
    def populate_combobox(self, display_list):

        self.format_combo["values"] = display_list

        self.format_combo.config(
            state="readonly"
        )

        if display_list:
            self.format_combo.current(0)

        self.download_btn.config(
            state=tk.NORMAL
        )

    # Start Download Thread
    def start_download_thread(self):

        url = self.url_entry.get().strip()
        selected_display = self.format_combo.get()
        save_directory = self.save_dir_var.get()

        if not url or not selected_display:
            return

        format_id = self.format_map.get(
            selected_display
        )

        if not format_id:

            messagebox.showerror(
                "Error",
                "Invalid format selected."
            )

            return

        self.progress_var.set(0)

        self.fetch_btn.config(
            state=tk.DISABLED
        )

        self.download_btn.config(
            state=tk.DISABLED
        )

        threading.Thread(
            target=self.download_media,
            args=(
                url,
                format_id,
                save_directory
            ),
            daemon=True
        ).start()

    # Download Media
    def download_media(
        self,
        url,
        format_id,
        save_directory
    ):

        media_type = self.media_type_var.get()

        output_template = os.path.join(
            save_directory,
            "%(title)s.%(ext)s"
        )

        # AUDIO DOWNLOAD
        if media_type == "a":

            cmd = [
                "yt-dlp",

                url,

                # Selected audio format
                "-f",
                format_id,

                # Output filename
                "-o",
                output_template,

                # Extract audio
                "-x",

                # Convert to MP3
                "--audio-format",
                "mp3",

                # Highest quality MP3 conversion
                "--audio-quality",
                "0",

                # THUMBNAIL
               
                "--convert-thumbnails",
                "jpg",

                # Embed thumbnail into MP3 as cover art
                "--embed-thumbnail",

                "--postprocessor-args",
                "EmbedThumbnail+ffmpeg_o:-id3v2_version 3 "
                "-metadata:s:v title='Album cover' "
                "-metadata:s:v comment='Cover (front)'",

                # METADATA
                
                # Embed metadata
                "--embed-metadata",

                # Use uploader/channel as artist
                "--parse-metadata",
                "%(uploader|)s:%(meta_artist)s",

                "--newline"
            ]

        # VIDEO DOWNLOAD
        else:

            cmd = [
                "yt-dlp",

                url,

                # Selected video format
                "-f",
                format_id,

                # Output filename
                "-o",
                output_template,

                "--newline"
            ]

        # Run Process
        try:

            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1
            )

            for line in process.stdout:

                # Download progress
                if "[download]" in line and "%" in line:

                    percent_match = re.search(
                        r"([0-9\.]+)%",
                        line
                    )

                    size_match = re.search(
                        r"of\s+~?([0-9\.]+[a-zA-Z]+)",
                        line
                    )

                    speed_match = re.search(
                        r"at\s+([0-9\.]+[a-zA-Z]+/s)",
                        line
                    )

                    eta_match = re.search(
                        r"ETA\s+([0-9:]+)",
                        line
                    )

                    if percent_match:

                        percent = float(
                            percent_match.group(1)
                        )

                        self.root.after(
                            0,
                            lambda p=percent:
                            self.progress_var.set(p)
                        )

                        size = (
                            size_match.group(1)
                            if size_match
                            else "Unknown"
                        )

                        speed = (
                            speed_match.group(1)
                            if speed_match
                            else "Unknown"
                        )

                        eta = (
                            eta_match.group(1)
                            if eta_match
                            else "Unknown"
                        )

                        status_text = (
                            f"Downloading: "
                            f"{percent}% | "
                            f"Size: {size} | "
                            f"Speed: {speed} | "
                            f"ETA: {eta}"
                        )

                        self.update_status(
                            status_text
                        )

                # Thumbnail processing
                elif (
                    "Embedding thumbnail" in line
                    or "thumbnail" in line.lower()
                ):

                    self.update_status(
                        "Processing thumbnail..."
                    )

                # Metadata processing
                elif "metadata" in line.lower():

                    self.update_status(
                        "Adding music metadata..."
                    )

                # Audio conversion
                elif (
                    "ExtractAudio" in line
                    or "Converting" in line
                    or "Post-process" in line
                ):

                    self.update_status(
                        "Converting audio..."
                    )

            process.wait()

            # SUCCESS
            if process.returncode == 0:

                self.progress_var.set(100)

                if media_type == "a":

                    self.update_status(
                        "Status: ✅ Audio downloaded successfully!"
                    )

                    success_message = (
                        "Audio download completed successfully!\n\n"
                        f"Saved to:\n{save_directory}"
                    )

                else:

                    self.update_status(
                        "Status: ✅ Video downloaded successfully!"
                    )

                    success_message = (
                        "Video download completed successfully!\n\n"
                        f"Saved to:\n{save_directory}"
                    )

                self.root.after(
                    0,
                    lambda msg=success_message:
                    messagebox.showinfo(
                        "Success",
                        msg
                    )
                )

            # ERROR
            else:

                self.update_status(
                    "Status: ❌ Download failed."
                )

                self.root.after(
                    0,
                    lambda: messagebox.showerror(
                        "Error",
                        "Download failed.\n\n"
                        "Make sure yt-dlp and FFmpeg are "
                        "installed correctly."
                    )
                )

        except Exception as e:

            self.update_status(
                f"Status: Exception occurred - {str(e)}"
            )

            self.root.after(
                0,
                lambda err=str(e):
                messagebox.showerror(
                    "Error",
                    f"An unexpected error occurred:\n\n{err}"
                )
            )

        # Re-enable Buttons
        self.root.after(
            0,
            lambda: self.fetch_btn.config(
                state=tk.NORMAL
            )
        )

        self.root.after(
            0,
            lambda: self.download_btn.config(
                state=tk.NORMAL
            )
        )


# MAIN
if __name__ == "__main__":

    root = tk.Tk()

    app = YTDlpGUI(root)

    root.mainloop()