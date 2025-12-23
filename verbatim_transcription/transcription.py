import whisper

from verbatim_transcription.audio_processing import convert_audio

# Load the Whisper model
whisper_model = whisper.load_model("base")


def transcribe_audio_whisper(file_path, uid):
    wav_file_path = convert_audio(file_path, uid)  # Convert m4a to wav
    result = whisper_model.transcribe(wav_file_path)
    return result["text"]
