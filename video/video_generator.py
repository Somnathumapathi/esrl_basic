import os
import textwrap
import subprocess
from PIL import Image, ImageDraw, ImageFont


class VideoGenerator:

    def generate_video(self, script: str, audio_path: str) -> str:
        
        # ---- 1. Split script into slides ----
        slides = [line.strip() for line in script.split("\n") if line.strip()]

        # ---- 2. Get audio duration using ffprobe ----
        audio_duration = self._get_audio_duration(audio_path)

        duration_per_slide = audio_duration / len(slides)

        # ---- 3. Generate slide images ----
        os.makedirs("outputs/slides", exist_ok=True)
        slide_paths = []

        for idx, text in enumerate(slides):
            img_path = f"outputs/slides/slide_{idx}.png"
            self._generate_slide_image(text, img_path)
            slide_paths.append(img_path)

        # ---- 4. Write ffmpeg concat script ----
        ffmpeg_list_path = "outputs/slides/slides.txt"
        duration_per_slide = 2.5  # or however you set it

        with open(ffmpeg_list_path, "w") as f:
            for p in slide_paths:
                abs_path = os.path.abspath(p)   # always convert to absolute path
                f.write(f"file '{abs_path}'\n")
                f.write(f"duration {duration_per_slide}\n")

            # Repeat last slide so FFmpeg doesn't cut early
            last_abs = os.path.abspath(slide_paths[-1])
            f.write(f"file '{last_abs}'\n")


        # ---- 5. Encode video using FFmpeg ----
        output_path = "outputs/video/generated_video.mp4"
        os.makedirs("outputs/video", exist_ok=True)

        cmd = [
            "ffmpeg",
            "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", ffmpeg_list_path,
            "-i", audio_path,
            "-c:v", "libx264",
            "-c:a", "aac",
            "-pix_fmt", "yuv420p",
            "-shortest",
            output_path
        ]

        subprocess.run(cmd, check=True)
        return output_path


    def _get_audio_duration(self, audio_path: str) -> float:
        """Uses ffprobe to get audio duration without moviepy."""
        cmd = [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "csv=p=0",
            audio_path
        ]
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        return float(result.stdout.strip())


    def _generate_slide_image(self, text: str, path: str):
        """Generate a simple text slide."""
        img = Image.new("RGB", (1280, 720), color=(20, 20, 20))
        draw = ImageDraw.Draw(img)

        wrapped = textwrap.fill(text, width=40)

        try:
            font = ImageFont.truetype("Arial.ttf", 40)
        except:
            font = ImageFont.load_default()

        draw.text((50, 150), wrapped, fill="white", font=font)
        img.save(path)
