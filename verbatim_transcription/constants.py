import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Hugging Face model configuration
HF_MODEL_NAME = os.getenv("HF_MODEL_NAME", "mistralai/Mistral-7B-Instruct-v0.2")
HF_TOKEN = os.getenv("HF_TOKEN")  # Optional: only needed for gated models
DEVICE = os.getenv("DEVICE", "cuda")  # cuda, cpu, or mps for Mac

# API configurations
RXNORM_API_BASE_URL = "https://rxnav.nlm.nih.gov/REST"

# AWS S3 configuration
BUCKET_NAME = os.getenv("AWS_S3_BUCKET", "my-transcription-bucket")

# File paths
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ICD_10_CSV = os.path.join(ROOT_DIR, "tests", "data", "icd_10.csv")
