#!/bin/bash
# Setup 3proxy on VPS (ishosting.com)
# Run this script on your VPS as root

set -e

echo "=== Setting up 3proxy on VPS ==="

# Install dependencies
if command -v apt-get &> /dev/null; then
    apt-get update
    apt-get install -y build-essential wget
elif command -v yum &> /dev/null; then
    yum install -y gcc wget
else
    echo "Unknown package manager. Install gcc and wget manually."
    exit 1
fi

# Download and compile 3proxy
cd /tmp
wget https://github.com/z3APA3A/3proxy/archive/refs/heads/master.zip
unzip master.zip
cd 3proxy-master

# Compile
make -f Makefile.Linux

# Install
mkdir -p /usr/local/3proxy/{bin,logs,conf}
cp bin/3proxy /usr/local/3proxy/bin/
cp scripts/init.d/3proxy.sh /etc/init.d/3proxy
chmod +x /etc/init.d/3proxy

# Generate password hash
echo ""
echo "=== Generate password hash ==="
if [ -z "$PROXY_PASSWORD" ]; then
    read -p "Enter proxy password: " -s PROXY_PASSWORD
    echo ""
    if [ -z "$PROXY_PASSWORD" ]; then
        echo "❌ Password cannot be empty"
        exit 1
    fi
fi

# Generate MD5 hash
PASSWORD_HASH=$(echo -n "$PROXY_PASSWORD" | md5sum | awk '{print $1}')
echo "✅ Password hash generated"

# Create config
cat > /usr/local/3proxy/conf/3proxy.cfg <<EOF
# 3proxy configuration
daemon
maxconn 200
nserver 8.8.8.8
nserver 8.8.4.4

# Logging
log /usr/local/3proxy/logs/3proxy.log D
logformat "- %U %C:%c %R:%r %O %I %h %T"

# Authentication
users $(whoami):CL:${PASSWORD_HASH}

# HTTP proxy on port 3128
proxy -p3128 -a

# Allow connections from anywhere (adjust if needed)
allow * * * 80-443,8080,3128
allow * * * 22

# Deny everything else
deny * * *
EOF

# Set permissions
chmod 600 /usr/local/3proxy/conf/3proxy.cfg

# Create systemd service
cat > /etc/systemd/system/3proxy.service <<EOF
[Unit]
Description=3proxy Proxy Server
After=network.target

[Service]
Type=forking
ExecStart=/usr/local/3proxy/bin/3proxy /usr/local/3proxy/conf/3proxy.cfg
ExecStop=/bin/kill -TERM \$MAINPID
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Enable and start
systemctl daemon-reload
systemctl enable 3proxy
systemctl start 3proxy

# Check status
systemctl status 3proxy

# Setup firewall
echo ""
echo "🔥 Configuring firewall..."
if command -v ufw &> /dev/null; then
    ufw allow 3128/tcp
    ufw reload
    echo "✅ UFW configured"
elif command -v firewall-cmd &> /dev/null; then
    firewall-cmd --permanent --add-port=3128/tcp
    firewall-cmd --reload
    echo "✅ firewalld configured"
else
    if command -v iptables &> /dev/null; then
        iptables -A INPUT -p tcp --dport 3128 -j ACCEPT
        iptables-save > /etc/iptables/rules.v4 2>/dev/null || iptables-save
        echo "✅ iptables configured"
    else
        echo "⚠️  Please configure firewall manually to allow port 3128"
    fi
fi

# Get server IP
SERVER_IP=$(curl -s ifconfig.me || hostname -I | awk '{print $1}')
PROXY_USER=$(whoami)

echo ""
echo "=== Setup complete! ==="
echo ""
echo "📋 Proxy details:"
echo "   Host: $SERVER_IP"
echo "   Port: 3128"
echo "   Username: $PROXY_USER"
echo "   Password: ${PROXY_PASSWORD}"
echo ""
echo "🔗 Proxy URL:"
echo "   http://${PROXY_USER}:${PROXY_PASSWORD}@${SERVER_IP}:3128"
echo ""
echo "Add to .env:"
echo "   BUSFOR_PROXY=http://${PROXY_USER}:${PROXY_PASSWORD}@${SERVER_IP}:3128"
echo ""
echo "🧪 Test:"
echo "   curl -x http://${PROXY_USER}:${PROXY_PASSWORD}@${SERVER_IP}:3128 https://api.ipify.org"
echo ""
echo "📊 Monitor logs:"
echo "   tail -f /usr/local/3proxy/logs/3proxy.log"
echo ""
