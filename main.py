#!/usr/bin/env python3
"""
Video to Audio Converter - macOS menu bar app using rumps.
Converts any video file to a selected audio format with ffmpeg.
"""

import os
import subprocess
import threading
import rumps
from tkinter import filedialog  # Used for file selection dialogs


class VideoToAudioConverter(rumps.App):
    def __init__(self):
        super().__init__("🎵", title="🎵")  # Menu bar icon and title
        self.video_path = None
        self.output_format = "mp3"  # default
        self.output_folder = None
        self.is_converting = False

        # Build menu items
        self.menu = [
            rumps.MenuItem("Select Video", callback=self.select_video),
            rumps.MenuItem("Output Format", [
                rumps.MenuItem("MP3", callback=self.set_format_mp3),
                rumps.MenuItem("M4A", callback=self.set_format_m4a),
                rumps.MenuItem("WAV", callback=self.set_format_wav),
                rumps.MenuItem("FLAC", callback=self.set_format_flac),
                rumps.MenuItem("AAC", callback=self.set_format_aac),
                rumps.MenuItem("OGG", callback=self.set_format_ogg),
            ]),
            rumps.MenuItem("Output Folder", callback=self.set_output_folder),
            rumps.MenuItem("Convert", callback=self.start_conversion),
            None,  # separator
            rumps.MenuItem("Quit", callback=rumps.quit_application),
        ]

        # Check for ffmpeg on startup
        self.check_ffmpeg()

    # --- Helper: check ffmpeg availability ---
    def check_ffmpeg(self):
        try:
            subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
        except (subprocess.SubprocessError, FileNotFoundError):
            rumps.alert(
                title="ffmpeg not found",
                message="Please install ffmpeg and ensure it's in your PATH.\n\n"
                        "You can install it via Homebrew:\nbrew install ffmpeg"
            )
            rumps.quit_application()

    # --- Callbacks for menu items ---
    def select_video(self, _):
        file_path = filedialog.askopenfilename(
            title="Select a Video File",
            filetypes=[("Video files", "*.mp4 *.mov *.avi *.mkv *.flv *.wmv *.webm *.m4v")]
        )
        if file_path:
            self.video_path = file_path
            self.title = f"🎬 {os.path.basename(file_path)[:15]}"
        else:
            self.title = "🎵"

    # Format setters
    def set_format_mp3(self, _): self.output_format = "mp3"
    def set_format_m4a(self, _): self.output_format = "m4a"
    def set_format_wav(self, _): self.output_format = "wav"
    def set_format_flac(self, _): self.output_format = "flac"
    def set_format_aac(self, _): self.output_format = "aac"
    def set_format_ogg(self, _): self.output_format = "ogg"

    def set_output_folder(self, _):
        folder = filedialog.askdirectory(title="Select Output Folder")
        if folder:
            self.output_folder = folder

    def start_conversion(self, _):
        if self.is_converting:
            rumps.notification("Conversion", "Already converting", "Please wait...")
            return
        if not self.video_path:
            rumps.alert("No Video Selected", "Please select a video file first.")
            return
        if not self.output_format:
            rumps.alert("No Format Selected", "Please choose an audio format.")
            return

        # Run conversion in a separate thread to keep UI responsive
        thread = threading.Thread(target=self.convert_video)
        thread.daemon = True
        thread.start()

    def convert_video(self):
        self.is_converting = True
        self.title = "⏳ Converting..."

        # Determine output file path
        base, _ = os.path.splitext(self.video_path)
        output_dir = self.output_folder if self.output_folder else os.path.dirname(self.video_path)
        output_filename = f"{os.path.basename(base)}.{self.output_format}"
        output_path = os.path.join(output_dir, output_filename)

        # Build ffmpeg command
        # -vn : no video
        # -acodec : audio codec appropriate for the format
        # For MP3: libmp3lame, for AAC/M4A: aac, etc.
        codec_map = {
            "mp3": "libmp3lame",
            "m4a": "aac",
            "aac": "aac",
            "wav": "pcm_s16le",
            "flac": "flac",
            "ogg": "libvorbis",
        }
        acodec = codec_map.get(self.output_format, "copy")

        cmd = [
            "ffmpeg",
            "-i", self.video_path,
            "-vn",
            "-acodec", acodec,
            "-y",  # overwrite output file if exists
            output_path
        ]

        try:
            # Run ffmpeg
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0:
                self.title = "✅ Done"
                rumps.notification(
                    title="Conversion Successful",
                    subtitle=f"Saved as {output_filename}",
                    message=f"Location: {output_dir}"
                )
            else:
                self.title = "❌ Failed"
                error_msg = result.stderr.strip() or "Unknown error"
                rumps.alert(
                    title="Conversion Failed",
                    message=f"ffmpeg error:\n{error_msg[:500]}"
                )
        except Exception as e:
            self.title = "❌ Error"
            rumps.alert("Conversion Error", str(e))
        finally:
            self.is_converting = False
            # Reset title after a short delay
            threading.Timer(3.0, lambda: self._set_title_from_video()).start()

    def _set_title_from_video(self):
        if self.video_path:
            self.title = f"🎬 {os.path.basename(self.video_path)[:15]}"
        else:
            self.title = "🎵"


if __name__ == "__main__":
    VideoToAudioConverter().run()