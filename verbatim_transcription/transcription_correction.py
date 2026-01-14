import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline

from verbatim_transcription.utils.file_io_utils import clean_corrected_text
from verbatim_transcription.utils.transcription_utils import (
    add_icd_codes_to_notes,
    add_rxnorm_codes_to_medications,
)

from .constants import HF_MODEL_NAME, HF_TOKEN, DEVICE

# Global variables to cache the model and tokenizer
_model = None
_tokenizer = None
_pipe = None


def get_llm_pipeline():
    """Lazy-load and cache the Hugging Face model pipeline.

    Returns:
        Hugging Face text generation pipeline for medical transcription correction.
    """
    global _model, _tokenizer, _pipe

    if _pipe is None:
        print(f"Loading model {HF_MODEL_NAME}...")

        # Determine device
        if DEVICE == "cuda" and torch.cuda.is_available():
            device = "cuda"
            torch_dtype = torch.float16
        elif DEVICE == "mps" and torch.backends.mps.is_available():
            device = "mps"
            torch_dtype = torch.float16
        else:
            device = "cpu"
            torch_dtype = torch.float32

        # Load tokenizer and model
        _tokenizer = AutoTokenizer.from_pretrained(
            HF_MODEL_NAME,
            token=HF_TOKEN,
            trust_remote_code=True
        )

        _model = AutoModelForCausalLM.from_pretrained(
            HF_MODEL_NAME,
            token=HF_TOKEN,
            torch_dtype=torch_dtype,
            device_map="auto" if device != "cpu" else None,
            trust_remote_code=True
        )

        if device == "cpu":
            _model = _model.to(device)

        # Create pipeline
        _pipe = pipeline(
            "text-generation",
            model=_model,
            tokenizer=_tokenizer,
            device=device if device == "cpu" else None,
            max_new_tokens=5000,
            temperature=0.5,
            do_sample=True,
            top_p=0.95,
            repetition_penalty=1.1
        )

        print(f"Model loaded successfully on {device}")

    return _pipe


def correct_transcription(transcription):
    """Corrects a dermatology medical transcription and generates structured notes.

    Uses a local Hugging Face model to process raw transcription text into
    structured JSON format following medical documentation standards.

    Args:
        transcription (str): The raw medical transcription text from audio.

    Returns:
        dict: The structured notes as a dictionary containing patient info,
            diagnoses, symptoms, treatments, and medications.
    """
    # Build the prompt with instruction formatting
    system_message = "You are a medical assistant specialized in dermatology."

    user_prompt = f"""Your task is to:

1. Correct the following transcription.
2. Generate structured notes in JSON format following the provided schema.
3. Ensure medication names are valid and dosages are accurate and within common dermatology ranges.
4. Use the correct route of administration codes.

**Important:** The output must be in **valid JSON format**,
without any comments or annotations.

Use the following route of administration codes:
- Intralesional: C38250
- Topical: C38304
- Subcutaneous: C38299
- Oral: C38288

Schema:
{{
  "Structured Notes": {{
    "Patient Info": {{
      "CC_HPI": "...",
    }},
    "Diagnoses": [...],
    "Onset": "...",
    "Timing": "...",
    "Symptoms": {{
      "Locations Affected": [...],
      "Worsening Factors": [...],
      "Alleviating Factors": [...],
      "Associated Symptoms": [...],
    }},
    "Treatments": {{
      "Previous Treatments": [...],
      "Current Treatments": [...],
    }},
    "New Medications": [
      {{
        "Medication Name": "...",
        "Dosage": "...",
        "Application Instructions": "...",
        "Route of Administration Code": "..."
      }}
    ],
    "Follow-up": "..."
  }}
}}

Transcription:
{transcription}

Please output only valid JSON following the schema above."""

    # Format for instruction-tuned models (Mistral/Llama style)
    full_prompt = f"""<s>[INST] {system_message}

{user_prompt} [/INST]"""

    try:
        # Get the pipeline
        pipe = get_llm_pipeline()

        # Generate response
        response = pipe(
            full_prompt,
            return_full_text=False,
            truncation=True
        )

        # Extract generated text
        corrected_text = response[0]['generated_text']

        # Clean and return
        corrected_text = clean_corrected_text(corrected_text)
        return corrected_text

    except Exception as e:
        print(f"Model inference error: {e}")
        return None


import json

def post_process_transcription(notes):
    """Post-processes structured notes to add medical coding.

    Adds ICD-10 diagnostic codes and RxNorm medication codes to the
    transcription notes for standardized medical documentation.

    Args:
        notes (dict or str): The structured notes as a dictionary or JSON string.

    Returns:
        dict: The updated structured notes with ICD and RxNorm codes added.
    """
    # If notes is a string, try to parse it as JSON
    if isinstance(notes, str):
        try:
            notes = json.loads(notes)
        except json.JSONDecodeError:
            print("Error: Could not parse notes as JSON. Using an empty structure.")
            notes = {"Structured Notes": {}}

    # Ensure notes is a dictionary
    if not isinstance(notes, dict):
        print("Error: Notes is not a valid dictionary. Using an empty structure.")
        notes = {"Structured Notes": {}}

    structured_notes = notes.get("Structured Notes", {})

    # Add ICD codes to diagnoses
    structured_notes = add_icd_codes_to_notes(structured_notes)

    # Add RxNorm codes to medications
    structured_notes = add_rxnorm_codes_to_medications(structured_notes)

    return {"Structured Notes": structured_notes}
