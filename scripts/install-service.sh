#!/bin/bash

# USB/IP Manager - Systemd Service Installation Script
# This script installs and enables the systemd service for automatic startup

set -e

echo "========================================="
echo "USB/IP Manager - Service Installation"
echo "========================================="
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo "ERROR: This script must be run as root (use sudo)"
    exit 1
fi

# Configuration
SERVICE_NAME="usbip-manager"
USBIPD_SERVICE_NAME="usbipd"
INSTALL_DIR="/opt/usbip-manager"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"
USBIPD_SERVICE_FILE="/etc/systemd/system/${USBIPD_SERVICE_NAME}.service"

echo "[1/7] Checking installation directory..."
if [ ! -d "$INSTALL_DIR" ]; then
    echo "ERROR: Installation directory not found: $INSTALL_DIR"
    echo "Please run the setup.sh script first to install the application"
    exit 1
fi

if [ ! -f "$INSTALL_DIR/app.py" ]; then
    echo "ERROR: app.py not found in $INSTALL_DIR"
    echo "Please run the setup.sh script first to install the application"
    exit 1
fi

echo "  ✓ Installation directory exists"

echo ""
echo "[2/7] Installing usbipd systemd service..."

# Check if usbipd service already exists in system
if systemctl list-unit-files | grep -q "^usbipd.service"; then
    echo "  ℹ System usbipd.service already exists, skipping custom service"
else
    # Copy our usbipd service file
    if [ -f "/mnt/user-data/outputs/usbipd.service" ]; then
        cp /mnt/user-data/outputs/usbipd.service "$USBIPD_SERVICE_FILE"
        echo "  ✓ Installed custom usbipd.service"
    else
        echo "  ⚠ usbipd.service file not found, will try to use system service"
    fi
fi

echo ""
echo "[3/7] Installing usbip-manager systemd service..."

# Copy service file to systemd directory
if [ -f "/mnt/user-data/outputs/usbip-manager.service" ]; then
    cp /mnt/user-data/outputs/usbip-manager.service "$SERVICE_FILE"
    echo "  ✓ Service file installed to $SERVICE_FILE"
else
    echo "ERROR: Service file not found at /mnt/user-data/outputs/usbip-manager.service"
    exit 1
fi

echo ""
echo "[4/7] Reloading systemd daemon..."
systemctl daemon-reload
echo "  ✓ Daemon reloaded"

echo ""
echo "[5/7] Enabling usbipd service..."
systemctl enable $USBIPD_SERVICE_NAME || echo "  ⚠ Could not enable usbipd service (may not be needed)"
echo "  ✓ usbipd service enabled"

echo ""
echo "[6/7] Enabling usbip-manager service..."
systemctl enable $SERVICE_NAME
echo "  ✓ usbip-manager service enabled"

echo ""
echo "[7/7] Starting services..."

# Start usbipd first
echo "  Starting usbipd..."
systemctl start $USBIPD_SERVICE_NAME || echo "  ⚠ Could not start usbipd (may already be running)"

# Wait a moment for usbipd to be ready
sleep 2

# Start usbip-manager
echo "  Starting usbip-manager..."
systemctl start $SERVICE_NAME

echo ""
echo "========================================="
echo "Installation Complete!"
echo "========================================="
echo ""
echo "Service Status:"
echo ""

# Show service status
systemctl status $USBIPD_SERVICE_NAME --no-pager || true
echo ""
systemctl status $SERVICE_NAME --no-pager || true

echo ""
echo "========================================="
echo "Useful Commands:"
echo "========================================="
echo ""
echo "Check service status:"
echo "  sudo systemctl status $SERVICE_NAME"
echo ""
echo "View logs:"
echo "  sudo journalctl -u $SERVICE_NAME -f"
echo ""
echo "Restart service:"
echo "  sudo systemctl restart $SERVICE_NAME"
echo ""
echo "Stop service:"
echo "  sudo systemctl stop $SERVICE_NAME"
echo ""
echo "Disable auto-start:"
echo "  sudo systemctl disable $SERVICE_NAME"
echo ""
echo "Check usbipd status:"
echo "  sudo systemctl status $USBIPD_SERVICE_NAME"
echo ""
echo "========================================="
echo ""
echo "The web interface should now be available at:"
echo "  http://localhost:5000"
echo "  http://$(hostname -I | awk '{print $1}'):5000"
echo ""
echo "Both services will start automatically on reboot."
echo ""
echo "========================================="
