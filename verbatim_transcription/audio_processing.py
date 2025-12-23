import tempfile

from pydub import AudioSegment


def convert_audio(m4a_path, uid):
    audio = AudioSegment.from_file(m4a_path, format="m4a")
    wav_tempfile = tempfile.NamedTemporaryFile(delete=False, suffix=f"_{uid}.wav")
    audio.export(wav_tempfile.name, format="wav")
    return wav_tempfile.name
