# Verbatim Medical Transcription

AI-powered medical transcription system that converts dermatology visit recordings into structured clinical notes with automated medical coding.

![Demo](demo.gif)

> **Note:** This repository contains the backend transcription engine. The iOS app is maintained separately.

## ⚠️ Note

This is a research project for dermatology transcription. Not intended for production healthcare use without additional security and compliance measures.

## Overview

This system processes audio files from dermatology visits, transcribes the content using OpenAI Whisper, structures the transcription using open-source language models, validates medical codes (ICD-10, RxNorm), and uploads the results to AWS S3.

## Installation

### Clone the Repository:
```bash
git clone https://github.com/yourusername/verbatim-transcription.git
cd verbatim-transcription
```

### Setup on Amazon EC2:
To deploy this application on an Amazon EC2 instance, follow these steps:

1. **Launch an Amazon Linux 2 EC2 instance.**
2. **Connect to your instance via SSH.**
3. **Set your repository URL and run the setup script:**
   ```bash
   export REPO_URL='git@github.com:yourusername/verbatim-transcription.git'
   chmod +x startup.sh
   sudo bash startup.sh
   ```

This script will install Python 3.11, set up a virtual environment, install Nginx, and configure all necessary services to run the application automatically.

### Local Setup Using Pyenv and Poetry (Optional):
If you wish to set up the project locally or on a different type of server:

1. **Install Python 3.11:**
   ```bash
   # Use your system's package manager or pyenv
   pyenv install 3.11.7
   pyenv global 3.11.7
   ```

2. **Install Poetry:**
   ```bash
   curl -sSL https://raw.githubusercontent.com/python-poetry/poetry/master/get-poetry.py | python -
   source $HOME/.poetry/env
   ```

3. **Install Dependencies:**
   ```bash
   poetry shell
   poetry install
   ```

## Configuration

### Environment Variables

Create a `.env` file based on `.env.example`:

```bash
cp .env.example .env
```

Configure the following:
- `HF_MODEL_NAME`: Hugging Face model for transcription correction (default: mistralai/Mistral-7B-Instruct-v0.2)
- `HF_TOKEN`: Your Hugging Face API token (for gated models)
- `DEVICE`: Inference device (cuda, cpu, or mps)
- `AWS_S3_BUCKET`: Your S3 bucket name
- `AWS_ACCESS_KEY_ID`: AWS access key
- `AWS_SECRET_ACCESS_KEY`: AWS secret key
- `AWS_DEFAULT_REGION`: AWS region

## Deployment

The application is configured to start automatically with Nginx serving as a reverse proxy. Ensure everything is running correctly:
```bash
systemctl status nginx
systemctl status verbatim_transcription.service
```

Check logs if any issues are detected:
```bash
journalctl -u verbatim_transcription.service
```

## Usage

### Local Testing
To test the application locally or after any changes, run the Python script within the virtual environment:
```bash
python verbatim_transcription/main.py
```

### Direct Access via EC2
Access the application through the EC2 instance's public DNS/IP address, assuming HTTP access is allowed in security group settings.

## License

This project is licensed under the MIT License - see the [LICENSE.md](LICENSE.md) file for details.

## Disclaimer

This software is provided as-is for research purposes. It has been tested for dermatology transcription specifically. If you plan to use this with real patient data, you'll need to implement proper security, HIPAA compliance, and clinical validation on your end.
