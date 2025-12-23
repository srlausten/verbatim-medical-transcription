import os
import sys
import json
import uuid
import pytest
import re
from pathlib import Path

# Function to dynamically find and add Poetry virtual environment site-packages to sys.path
def add_poetry_virtualenv_to_sys_path():
    # Find the home directory and look for virtual environments in Poetry's cache
    home_dir = Path.home()
    poetry_env_path = home_dir / "Library" / "Caches" / "pypoetry" / "virtualenvs"
    
    if poetry_env_path.exists() and poetry_env_path.is_dir():
        # Find the virtual environment directories under pypoetry/virtualenvs
        env_dirs = list(poetry_env_path.glob("verbatim-transcription-*"))
        if env_dirs:
            # Pick the first (or most relevant) environment directory and add its site-packages to sys.path
            for env_dir in env_dirs:
                site_packages_path = env_dir / "lib" / "python3.8" / "site-packages"
                if site_packages_path.exists():
                    sys.path.append(str(site_packages_path))
                    print(f"Added to sys.path: {site_packages_path}")
                    break
    else:
        print("Poetry virtualenv not found in expected location.")

# Call the function to add the path dynamically
add_poetry_virtualenv_to_sys_path()

# Now import the required modules after dynamically adding the paths
from verbatim_transcription.transcription import transcribe_audio_whisper
from verbatim_transcription.transcription_correction import correct_transcription, post_process_transcription

# Function to generate a unique identifier
def generate_uid():
    return str(uuid.uuid4())

# Function to simulate the transcription process
def run_verbatim_local(audio_file_path, uid):
    transcription = transcribe_audio_whisper(audio_file_path, uid)
    corrected_text = correct_transcription(transcription)

    if corrected_text:
        try:
            structured_notes = json.loads(corrected_text)
        except json.JSONDecodeError:
            structured_notes = {}

    processed_notes = post_process_transcription(structured_notes)
    return {"uid": uid, "notes": processed_notes}

# Define the test function using pytest
@pytest.fixture
def uid():
    return generate_uid()

@pytest.fixture
def audio_file_path():
    # Dynamically find the audio file relative to the current directory
    root_path = Path(__file__).parent.resolve()
    test_audio_path = root_path / 'data' / 'Lichen_simplex_chronicus.m4a'
    
    # Ensure the audio file exists before proceeding
    if not test_audio_path.exists():
        pytest.fail(f"Test audio file not found: {test_audio_path}")
    
    return str(test_audio_path)

def test_run_verbatim_local(uid, audio_file_path):
    # Call the function to test
    result = run_verbatim_local(audio_file_path, uid)

    # Assertions
    assert "uid" in result
    assert result["uid"] == uid
    assert "notes" in result
    assert isinstance(result["notes"], dict), "Notes should be a dictionary."

    # Print the final output for visual inspection
    print(json.dumps(result, indent=4))
