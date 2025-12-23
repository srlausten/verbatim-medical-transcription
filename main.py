import base64
import json
import uuid

import boto3
from flask import Flask, jsonify, request

from verbatim_transcription.constants import BUCKET_NAME
from verbatim_transcription.transcription import transcribe_audio_whisper
from verbatim_transcription.transcription_correction import (
    correct_transcription,
    post_process_transcription,
)

app = Flask(__name__)


def generate_uid():
    return str(uuid.uuid4())


def run_verbatim(audio_file_path, uid):
    transcription = transcribe_audio_whisper(audio_file_path, uid)
    corrected_text = correct_transcription(transcription)

    if corrected_text:
        try:
            structured_notes = json.loads(corrected_text)
        except json.JSONDecodeError:
            print("Error decoding JSON from correct_transcription")
            structured_notes = {}
        processed_notes = post_process_transcription(structured_notes)
    else:
        processed_notes = {}

    return {"uid": uid, "notes": processed_notes}


@app.route("/transcribe", methods=["POST"])
def transcribe_audio():
    if "audio_file_path" in request.json and "uid" in request.json:
        audio_file_path = request.json["audio_file_path"]
        uid = request.json["uid"]
        # AWS credentials should be set via environment variables or AWS CLI config
        # AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_DEFAULT_REGION
        s3 = boto3.resource("s3")
        input_file_obj = s3.Object(BUCKET_NAME, audio_file_path)
        audio_file = input_file_obj.get()["Body"].read()
        tmp_file_path = f"/tmp/{uid}.m4a"
        with open(tmp_file_path, "wb") as binary_file:
            binary_file.write(base64.b64decode(audio_file))
        result = run_verbatim(tmp_file_path, uid)
        object = s3.Object(BUCKET_NAME, f"transcriptions/{uid}.json")
        object.put(Body=json.dumps(result["notes"], indent=2))
        return jsonify(result)
    else:
        return jsonify({"error": "Missing audio_file_path or uid in request"}), 400


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
