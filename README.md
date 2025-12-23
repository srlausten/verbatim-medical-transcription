# Verbatim Transcription

This project processes audio files from dermatology visits, transcribes the content, corrects the transcription, validates RxNorm codes, and uploads the results to an AWS S3 bucket using an Amazon EC2 instance.

## Installation

### Clone the Repository:
```bash
git clone https://github.com/srlausten/verbatim-transcription.git
cd verbatim-transcription
```

### Setup on Amazon EC2:
To deploy this application on an Amazon EC2 instance, follow these steps:

1. **Launch an Amazon Linux 2 EC2 instance.**
2. **Connect to your instance via SSH.**
3. **Upload or create the `startup.sh` script to your EC2 instance, ensuring it is executable:**
   ```bash
   chmod +x startup.sh
   ./startup.sh
   ```

This script will install Python 3.9, set up a virtual environment, install Nginx, and configure all necessary services to run the application automatically.

### Local Setup Using Pyenv and Poetry (Optional):
If you wish to set up the project locally or on a different type of server:

1. **Install pyenv:**
   ```bash
   curl https://pyenv.run | bash
   exec "$SHELL"
   pyenv install 3.9.6
   pyenv global 3.9.6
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

### AWS Configuration:
Ensure your AWS credentials are configured to allow access to necessary AWS services:
```bash
aws configure
```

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
