#!/bin/bash
#
# Verbatim Medical Transcription - EC2 Setup Script
#
# This script sets up a complete environment for running the verbatim transcription
# service on an Amazon Linux EC2 instance.
#
# Prerequisites:
#   - Amazon Linux 2 or later
#   - SSH key configured at /home/ec2-user/.ssh/id_rsa
#   - REPO_URL environment variable set to your git repository
#
# Usage:
#   export REPO_URL='git@github.com:yourusername/verbatim-transcription.git'
#   sudo bash startup.sh
#

set -e  # Exit on error
set -u  # Exit on undefined variable

# Color output for better readability
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Ensure the script is run as root
if [ "$(id -u)" != "0" ]; then
   log_error "This script must be run as root"
   exit 1
fi

log_info "Starting Verbatim Transcription setup..."

#==============================================================================
# SYSTEM UPDATE
#==============================================================================
log_info "Updating system packages..."

if ! yum list installed dnf &>/dev/null; then
    log_warn "DNF not found. Reinstalling package manager..."
    yum reinstall -y yum
    yum reinstall -y dnf
fi

yum update -y

#==============================================================================
# USER SETUP
#==============================================================================
log_info "Creating service user and group..."

if ! id "transcriptionuser" &>/dev/null; then
    groupadd transcriptiongroup
    useradd -m -s /bin/bash -G transcriptiongroup transcriptionuser
    log_info "Created transcriptionuser"
else
    log_info "User transcriptionuser already exists"
fi

#==============================================================================
# DEPENDENCIES
#==============================================================================
log_info "Installing system dependencies..."

yum groupinstall -y "Development Tools"
yum install -y wget openssl-devel bzip2-devel libffi-devel git zlib-devel

#==============================================================================
# FFMPEG INSTALLATION
#==============================================================================
log_info "Installing FFmpeg from source..."

cd /usr/src
wget -q https://ffmpeg.org/releases/ffmpeg-4.4.tar.gz
tar xzf ffmpeg-4.4.tar.gz
cd ffmpeg-4.4

log_info "Configuring and compiling FFmpeg (this may take a while)..."
./configure --disable-x86asm > /dev/null
make -j$(nproc) > /dev/null
make install > /dev/null

# Verify installation
if command -v ffmpeg &>/dev/null && command -v ffprobe &>/dev/null; then
    log_info "FFmpeg installed successfully: $(ffmpeg -version | head -n1)"
else
    log_error "FFmpeg installation failed"
    exit 1
fi

#==============================================================================
# REPOSITORY SETUP
#==============================================================================
log_info "Setting up Git repository..."

# Validate environment variable
if [ -z "${REPO_URL:-}" ]; then
    log_error "REPO_URL environment variable not set"
    log_error "Please set it: export REPO_URL='git@github.com:yourusername/verbatim-transcription.git'"
    exit 1
fi

# Setup SSH for git
eval "$(ssh-agent -s)" > /dev/null
if ! ssh-add /home/ec2-user/.ssh/id_rsa 2>/dev/null; then
    log_error "SSH key not found at /home/ec2-user/.ssh/id_rsa"
    log_error "Please ensure your SSH key is properly configured"
    exit 1
fi

# Remove existing directory
APP_DIR="/var/www/verbatim_transcription"
if [ -d "$APP_DIR" ]; then
    log_warn "Removing existing directory: $APP_DIR"
    rm -rf "$APP_DIR"
fi

# Clone repository
log_info "Cloning repository from $REPO_URL..."
if ! git clone "$REPO_URL" "$APP_DIR"; then
    log_error "Failed to clone repository"
    exit 1
fi

cd "$APP_DIR"
git checkout main

# Set ownership
chown -R transcriptionuser:transcriptiongroup "$APP_DIR"
log_info "Repository cloned successfully"

#==============================================================================
# PYTHON INSTALLATION
#==============================================================================
log_info "Installing Python 3.11..."

cd /usr/src
wget -q https://www.python.org/ftp/python/3.11.7/Python-3.11.7.tgz
tar xzf Python-3.11.7.tgz
cd Python-3.11.7

log_info "Compiling Python (this may take a while)..."
./configure --enable-optimizations > /dev/null
make -j$(nproc) altinstall > /dev/null
ln -sf /usr/local/bin/python3.11 /usr/bin/python3

# Verify installation
PYTHON_VERSION=$(python3 --version)
log_info "Python installed: $PYTHON_VERSION"

# Install pip
log_info "Installing pip..."
curl -sS https://bootstrap.pypa.io/get-pip.py -o get-pip.py
python3 get-pip.py > /dev/null

#==============================================================================
# PYTHON ENVIRONMENT
#==============================================================================
log_info "Setting up Python virtual environment..."

cd "$APP_DIR"

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# Upgrade pip and install dependencies
pip install --upgrade pip > /dev/null
log_info "Installing Python dependencies from requirements.txt..."
pip install -r requirements.txt

log_info "Python environment setup complete"

#==============================================================================
# NGINX SETUP
#==============================================================================
log_info "Installing and configuring Nginx..."

yum install -y nginx

# Configure Nginx as a reverse proxy
log_info "Creating Nginx configuration..."
cat > /etc/nginx/conf.d/verbatim_transcription.conf <<EOF
server {
    listen 80;
    server_name _;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_read_timeout 300s;
        proxy_connect_timeout 75s;
    }
}
EOF

# Start and enable Nginx
systemctl start nginx
systemctl enable nginx
systemctl reload nginx

log_info "Nginx configured successfully"

#==============================================================================
# SYSTEMD SERVICE
#==============================================================================
log_info "Creating systemd service..."

cat > /etc/systemd/system/verbatim_transcription.service <<EOF
[Unit]
Description=Python Verbatim Transcription Service
After=network.target

[Service]
User=transcriptionuser
Group=transcriptiongroup
WorkingDirectory=/var/www/verbatim_transcription
Environment="PATH=/var/www/verbatim_transcription/venv/bin:$PATH"
ExecStart=/var/www/verbatim_transcription/venv/bin/python /var/www/verbatim_transcription/main.py

[Install]
WantedBy=multi-user.target
EOF

# Reload systemd and start service
systemctl daemon-reload
systemctl start verbatim_transcription.service
systemctl enable verbatim_transcription.service

# Verify service status
if systemctl is-active --quiet verbatim_transcription.service; then
    log_info "Service started successfully"
else
    log_error "Service failed to start. Check logs with: journalctl -u verbatim_transcription.service"
    exit 1
fi

#==============================================================================
# COMPLETE
#==============================================================================
log_info "=========================================="
log_info "Verbatim Transcription setup complete!"
log_info "=========================================="
log_info ""
log_info "Service status: $(systemctl is-active verbatim_transcription.service)"
log_info "Access the service at: http://$(curl -s ifconfig.me)"
log_info ""
log_info "Useful commands:"
log_info "  - Check status:  sudo systemctl status verbatim_transcription"
log_info "  - View logs:     sudo journalctl -u verbatim_transcription -f"
log_info "  - Restart:       sudo systemctl restart verbatim_transcription"
log_info ""
