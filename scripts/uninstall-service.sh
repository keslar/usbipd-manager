#!/bin/bash

# USB/IP Manager - Service Uninstall Script
# This script removes the systemd service

set -e

echo "========================================="
echo "USB/IP Manager - Service Uninstall"
echo "========================================="
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo "ERROR: This script must be run as root (use sudo)"
    exit 1
fi

SERVICE_NAME="usbip-manager"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"

echo "[1/5] Stopping service..."
systemctl stop $SERVICE_NAME 2>/dev/null || echo "  Service not running"

echo ""
echo "[2/5] Disabling service..."
systemctl disable $SERVICE_NAME 2>/dev/null || echo "  Service not enabled"

echo ""
echo "[3/5] Removing service file..."
if [ -f "$SERVICE_FILE" ]; then
    rm "$SERVICE_FILE"
    echo "  ✓ Service file removed"
else
    echo "  Service file not found"
fi

echo ""
echo "[4/5] Reloading systemd daemon..."
systemctl daemon-reload
echo "  ✓ Daemon reloaded"

echo ""
echo "[5/5] Resetting failed state..."
systemctl reset-failed 2>/dev/null || true

echo ""
echo "========================================="
echo "Service uninstalled successfully!"
echo "========================================="
echo ""
echo "Note: The application files in /opt/usbip-manager"
echo "have NOT been removed. To remove them completely:"
echo "  sudo rm -rf /opt/usbip-manager"
echo ""
echo "The usbipd service was NOT removed."
echo "To stop it: sudo systemctl stop usbipd"
echo ""
