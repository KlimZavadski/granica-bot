#!/bin/bash
# Setup Python proxy on VPS
# Run this script on VPS as root

set -e

echo "=== Setting up Python proxy on VPS ==="

# Install Python 3 if not present
if ! command -v python3 &> /dev/null; then
    echo "Installing Python 3..."
    if command -v apt-get &> /dev/null; then
        apt-get update
        apt-get install -y python3
    elif command -v yum &> /dev/null; then
        yum install -y python3
    else
        echo "❌ Cannot install Python 3. Please install manually."
        exit 1
    fi
fi

# Get proxy credentials
PROXY_USER="${PROXY_USER:-proxy}"
PROXY_PASS="${PROXY_PASSWORD}"

if [ -z "$PROXY_PASS" ]; then
    echo ""
    echo "⚠️  No PROXY_PASSWORD provided!"
    read -p "Enter proxy password: " -s PROXY_PASS
    echo ""
    if [ -z "$PROXY_PASS" ]; then
        echo "❌ Password cannot be empty"
        exit 1
    fi
fi

# Make script executable
chmod +x /root/setup_python_proxy.py

# Create systemd service
cat > /etc/systemd/system/python-proxy.service <<EOF
[Unit]
Description=Python HTTP Proxy Server
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/root
ExecStart=/usr/bin/python3 /root/setup_python_proxy.py --host 0.0.0.0 --port 3128 --user ${PROXY_USER} --password ${PROXY_PASS}
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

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
    echo "⚠️  No firewall manager found. Opening port manually..."
    if command -v iptables &> /dev/null; then
        iptables -A INPUT -p tcp --dport 3128 -j ACCEPT
        iptables-save > /etc/iptables/rules.v4 2>/dev/null || true
        echo "✅ iptables configured"
    else
        echo "⚠️  Please configure firewall manually to allow port 3128"
    fi
fi

# Enable and start service
echo ""
echo "🚀 Starting proxy service..."
systemctl daemon-reload
systemctl enable python-proxy
systemctl start python-proxy

# Wait a bit and check status
sleep 2
systemctl status python-proxy --no-pager

# Get server IP
SERVER_IP=$(curl -s ifconfig.me || hostname -I | awk '{print $1}')

echo ""
echo "=== Setup complete! ==="
echo ""
echo "📋 Proxy details:"
echo "   Host: $SERVER_IP"
echo "   Port: 3128"
echo "   Username: $PROXY_USER"
echo "   Password: ${PROXY_PASS}"
echo ""
echo "🔗 Proxy URL:"
echo "   http://${PROXY_USER}:${PROXY_PASS}@${SERVER_IP}:3128"
echo ""
echo "🧪 Test:"
echo "   curl -x http://${PROXY_USER}:${PROXY_PASS}@${SERVER_IP}:3128 https://api.ipify.org"
echo ""
echo "📊 Monitor logs:"
echo "   journalctl -u python-proxy -f"
echo ""
