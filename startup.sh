#!/bin/bash

# Ensure the script is run as root
if [ "$(id -u)" != "0" ]; then
   echo "This script must be run as root" 1>&2
   exit 1
fi

# Update system
if ! yum list installed dnf; then
    echo "dnf not found. Trying to fix yum/dnf."
    yum reinstall -y yum
    yum reinstall -y dnf
fi

yum update -y

# Create service user and group
if ! id "transcriptionuser" &>/dev/null; then
    groupadd transcriptiongroup
    useradd -m -s /bin/bash -G transcriptiongroup transcriptionuser
fi

# Install necessary tools and libraries
yum groupinstall -y "Development Tools"
yum install -y wget openssl-devel bzip2-devel libffi-devel git

# Install FFmpeg from source
cd /usr/src
wget https://ffmpeg.org/releases/ffmpeg-4.4.tar.gz
tar xzf ffmpeg-4.4.tar.gz
cd ffmpeg-4.4
./configure
make
make install

# Verify installation and paths
which ffmpeg
which ffprobe

# Create symbolic links if needed
if [ ! -f /usr/local/bin/ffmpeg ]; then
    echo "Creating symbolic link for ffmpeg."
    ln -sf /usr/bin/ffmpeg /usr/local/bin/ffmpeg
fi

if [ ! -f /usr/local/bin/ffprobe ]; then
    echo "Creating symbolic link for ffprobe."
    ln -sf /usr/bin/ffprobe /usr/local/bin/ffprobe
fi

# Clone the repository using SSH
# Ensure SSH key is available at /home/ec2-user/.ssh/id_rsa
eval "$(ssh-agent -s)"
ssh-add /home/ec2-user/.ssh/id_rsa || { echo "SSH key not found at /home/ec2-user/.ssh/id_rsa"; exit 1; }

# Remove existing directory before cloning
if [ -d "/var/www/verbatim_transcription" ]; then
    rm -rf /var/www/verbatim_transcription
fi

# Clone the repository
REPO_URL="git@github.com:srlausten/verbatim-transcription.git"
git clone $REPO_URL /var/www/verbatim_transcription || { echo "Failed to clone repository"; exit 1; }
cd /var/www/verbatim_transcription
git checkout origin/main

# Make sure service owns transcription directory
chown -R transcriptionuser:transcriptiongroup /var/www/verbatim_transcription

# Install Python 3.9
cd /usr/src
wget https://www.python.org/ftp/python/3.9.6/Python-3.9.6.tgz
tar xzf Python-3.9.6.tgz
cd Python-3.9.6
./configure --enable-optimizations
make altinstall
ln -sf /usr/local/bin/python3.9 /usr/bin/python3

# Install pip
curl https://bootstrap.pypa.io/get-pip.py -o get-pip.py
python3 get-pip.py

cd /var/www/verbatim_transcription

# Set up virtual environment
pip install virtualenv
virtualenv venv
source venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt

# Install and configure Nginx
yum install -y nginx
systemctl start nginx
systemctl enable nginx

# Configure Nginx as a reverse proxy
cat > /etc/nginx/conf.d/verbatim_transcription.conf <<EOF
server {
    listen 80;
    server_name _;

    location / {
        proxy_pass http://127.0.0.1:5000; # Ensure this matches the port your app runs on
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
}
EOF

# Reload Nginx to apply configuration
systemctl reload nginx

# Create a systemd service to start the Python app on boot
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

# Start and enable the service
systemctl daemon-reload
systemctl start verbatim_transcription.service
systemctl enable verbatim_transcription.service

echo "Verbatim Transcription setup complete!"
