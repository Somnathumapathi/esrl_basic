from gtts.tts import gTTS
import os

class TTSModel:
    def generate_audio(self, text, output_path):
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        tts = gTTS(text=text, lang='en')
        tts.save(output_path)

        return output_path
