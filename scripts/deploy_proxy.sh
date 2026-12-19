#!/bin/bash
# Deploy proxy to ishosting VPS
# Usage: ./deploy_proxy.sh [3proxy|python] [VPS_IP] [USERNAME] [PASSWORD]

set -e

PROXY_TYPE="${1:-3proxy}"
VPS_IP="${2}"
VPS_USER="${3:-root}"
PROXY_PASSWORD="${4}"

if [ -z "$VPS_IP" ]; then
    echo "Usage: $0 [3proxy|python] <VPS_IP> [username] [proxy_password]"
    echo ""
    echo "Example:"
    echo "  $0 3proxy 123.45.67.89 root mypassword123"
    echo "  $0 python 123.45.67.89 root mypassword123"
    exit 1
fi

if [ -z "$PROXY_PASSWORD" ]; then
    echo "⚠️  Warning: No proxy password provided!"
    echo "   You'll need to set it manually on the server."
    read -p "Continue? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

echo "=== Deploying $PROXY_TYPE proxy to $VPS_IP ==="
echo ""

# Copy files to VPS
echo "📦 Copying files to VPS..."
if [ "$PROXY_TYPE" = "3proxy" ]; then
    scp scripts/setup_proxy.sh ${VPS_USER}@${VPS_IP}:/root/
    echo "✅ setup_proxy.sh copied"
elif [ "$PROXY_TYPE" = "python" ]; then
    scp scripts/setup_python_proxy.py ${VPS_USER}@${VPS_IP}:/root/
    scp scripts/deploy_python_proxy.sh ${VPS_USER}@${VPS_IP}:/root/
    echo "✅ Python proxy files copied"
else
    echo "❌ Unknown proxy type: $PROXY_TYPE"
    echo "   Use '3proxy' or 'python'"
    exit 1
fi

echo ""
echo "🚀 Connecting to VPS to setup proxy..."
echo ""

# Run setup on VPS
if [ "$PROXY_TYPE" = "3proxy" ]; then
    ssh ${VPS_USER}@${VPS_IP} "PROXY_PASSWORD='${PROXY_PASSWORD}' bash /root/setup_proxy.sh"
elif [ "$PROXY_TYPE" = "python" ]; then
    ssh ${VPS_USER}@${VPS_IP} "PROXY_PASSWORD='${PROXY_PASSWORD}' bash /root/deploy_python_proxy.sh"
fi

echo ""
echo "=== Deployment complete! ==="
echo ""
echo "🔍 Getting proxy details..."

# Get VPS IP (if not provided, get from server)
VPS_PUBLIC_IP=$(ssh ${VPS_USER}@${VPS_IP} "curl -s ifconfig.me || hostname -I | awk '{print \$1}'")
PROXY_USER=$(ssh ${VPS_USER}@${VPS_IP} "whoami")

echo ""
echo "📋 Proxy configuration:"
echo "   Host: $VPS_PUBLIC_IP"
echo "   Port: 3128"
echo "   Username: $PROXY_USER"
echo "   Password: ${PROXY_PASSWORD:-<set on server>}"
echo ""
echo "Add to .env:"
if [ -n "$PROXY_PASSWORD" ]; then
    echo "   BUSFOR_PROXY=http://${PROXY_USER}:${PROXY_PASSWORD}@${VPS_PUBLIC_IP}:3128"
else
    echo "   BUSFOR_PROXY=http://${PROXY_USER}:<password>@${VPS_PUBLIC_IP}:3128"
fi
echo ""
echo "🧪 Test proxy:"
if [ -n "$PROXY_PASSWORD" ]; then
    echo "   curl -x http://${PROXY_USER}:${PROXY_PASSWORD}@${VPS_PUBLIC_IP}:3128 https://api.ipify.org"
else
    echo "   curl -x http://${PROXY_USER}:<password>@${VPS_PUBLIC_IP}:3128 https://api.ipify.org"
fi
echo ""
