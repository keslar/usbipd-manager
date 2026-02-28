#!/bin/bash

# USB/IP Manager - Complete Auto-Install Script
# This script does everything: installs app, sets up service, and enables auto-start

set -e

echo "========================================="
echo "USB/IP Manager - Complete Installation"
echo "========================================="
echo ""
echo "This script will:"
echo "  1. Install the application to /opt/usbip-manager"
echo "  2. Install Python dependencies"
echo "  3. Set up systemd service for auto-start"
echo "  4. Start the service"
echo ""
read -p "Continue? (y/N): " -n 1 -r
echo ""

if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Installation cancelled."
    exit 0
fi

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo "ERROR: This script must be run as root (use sudo)"
    exit 1
fi

# ============================================================================
# Step 1: Install Application
# ============================================================================

echo ""
echo "========================================="
echo "Step 1: Installing Application"
echo "========================================="
echo ""

INSTALL_DIR="/opt/usbip-manager"
SOURCE_DIR="./src"

# Create installation directory
mkdir -p "$INSTALL_DIR"
mkdir -p "$INSTALL_DIR/templates"
mkdir -p "$INSTALL_DIR/static"
mkdir -p "$INSTALL_DIR/static/js"
mkdir -p "$INSTALL_DIR/static/style"

# Copy files
if [ -d "$SOURCE_DIR" ]; then
    echo "Copying application files..."
    
    [ -f "$SOURCE_DIR/app.py" ] && cp "$SOURCE_DIR/app.py" "$INSTALL_DIR/" && chmod +x "$INSTALL_DIR/app.py" && echo "  ✓ app.py"
    [ -f "$SOURCE_DIR/requirements.txt" ] && cp "$SOURCE_DIR/requirements.txt" "$INSTALL_DIR/" && echo "  ✓ requirements.txt"
    [ -f "$SOURCE_DIR/README.md" ] && cp "$SOURCE_DIR/README.md" "$INSTALL_DIR/" && echo "  ✓ README.md"
    [ -f "$SOURCE_DIR/templates/index.html" ] && cp "$SOURCE_DIR/templates/index.html" "$INSTALL_DIR/templates/" && echo "  ✓ templates/index.html"
    [ -f "$SOURCE_DIR/static/js/main.js" ] && cp "$SOURCE_DIR/static/js/main.js" "$INSTALL_DIR/static/js/" && echo "  ✓ static/js/main.js"
    [ -f "$SOURCE_DIR/static/css/style.css" ] && cp "$SOURCE_DIR/static/css/style.css" "$INSTALL_DIR/static/css/" && echo "  ✓ static/css/style.css"
else
    echo "ERROR: Source directory not found: $SOURCE_DIR"
    exit 1
fi

echo ""
echo "Installing Python dependencies..."

# Detect whether Python is "externally managed" (PEP 668)
is_externally_managed=0
if command -v python3 >/dev/null 2>&1; then
    if python3 -c 'import sysconfig, pathlib; p=sysconfig.get_path("stdlib"); exit(0 if (pathlib.Path(p).parent/"EXTERNALLY-MANAGED").exists() else 1)' \
        >/dev/null 2>&1
    then
        is_externally_managed=1
    fi
fi

if [ "$is_externally_managed" -eq 1 ]; then
    echo "  ⚠ Externally managed Python detected (PEP 668)"
    if command -v apt-get >/dev/null 2>&1; then
        sudo apt-get update -qq
        sudo apt-get install -y python3-flask >/dev/null
        echo "  ✓ Flask installed via apt (python3-flask)"
    else
        echo "  ⚠ apt-get not found. Please install Flask manually:"
        echo "    sudo apt install python3-flask"
    fi

else
    # Non-managed environment: pip is allowed
    if command -v pip3 >/dev/null 2>&1; then
        pip3 install -q flask
        echo "  ✓ Flask installed via pip3"
    elif command -v pip >/dev/null 2>&1; then
        pip install -q flask
        echo "  ✓ Flask installed via pip"
    else
        echo "  ⚠ pip not found. Please install Flask manually: pip install flask"
    fi
fi

# ============================================================================
# Step 2: Check USB/IP Tools
# ============================================================================

echo ""
echo "========================================="
echo "Step 2: Checking USB/IP Tools"
echo "========================================="
echo ""

if command -v usbip &> /dev/null; then
    echo "  ✓ usbip command found"
else
    echo "  ✗ usbip command NOT found"
    echo ""
    echo "Please install USB/IP tools:"
    echo "  Ubuntu/Debian: sudo apt-get install linux-tools-generic"
    echo "  Fedora/RHEL:   sudo dnf install usbip-utils"
    echo ""
    read -p "Continue anyway? (y/N): " -n 1 -r
    echo ""
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Load kernel module
echo "Loading usbip-host kernel module..."
modprobe usbip-host 2>/dev/null && echo "  ✓ Module loaded" || echo "  ⚠ Could not load module (may already be loaded)"

# ============================================================================
# Step 3: Install Systemd Services
# ============================================================================

echo ""
echo "========================================="
echo "Step 3: Installing Systemd Services"
echo "========================================="
echo ""

# Install usbipd service
USBIPD_SERVICE="/etc/systemd/system/usbipd.service"
if systemctl list-unit-files | grep -q "^usbipd.service"; then
    echo "  ℹ System usbipd.service already exists"
else
    if [ -f "$SOURCE_DIR/usbipd.service" ]; then
        cp "$SOURCE_DIR/usbipd.service" "$USBIPD_SERVICE"
        echo "  ✓ Installed usbipd.service"
    fi
fi

# Install usbip-manager service
MANAGER_SERVICE="/etc/systemd/system/usbip-manager.service"
if [ -f "$SOURCE_DIR/usbip-manager.service" ]; then
    cp "$SOURCE_DIR/usbip-manager.service" "$MANAGER_SERVICE"
    echo "  ✓ Installed usbip-manager.service"
else
    echo "  ✗ Service file not found"
    exit 1
fi

# Reload systemd
echo ""
echo "Reloading systemd daemon..."
systemctl daemon-reload
echo "  ✓ Daemon reloaded"

# ============================================================================
# Step 4: Enable and Start Services
# ============================================================================

echo ""
echo "========================================="
echo "Step 4: Enabling and Starting Services"
echo "========================================="
echo ""

# Enable services
echo "Enabling services for auto-start..."
systemctl enable usbipd 2>/dev/null && echo "  ✓ usbipd enabled" || echo "  ⚠ Could not enable usbipd"
systemctl enable usbip-manager && echo "  ✓ usbip-manager enabled"

echo ""
echo "Starting services..."

# Start usbipd
systemctl start usbipd 2>/dev/null && echo "  ✓ usbipd started" || echo "  ⚠ Could not start usbipd (may already be running)"
sleep 2

# Start usbip-manager
systemctl start usbip-manager && echo "  ✓ usbip-manager started" || {
    echo "  ✗ Failed to start usbip-manager"
    echo ""
    echo "Checking logs..."
    journalctl -u usbip-manager -n 20 --no-pager
    exit 1
}

# ============================================================================
# Step 5: Verify Installation
# ============================================================================

echo ""
echo "========================================="
echo "Step 5: Verifying Installation"
echo "========================================="
echo ""

# Check service status
if systemctl is-active --quiet usbip-manager; then
    echo "  ✓ Service is running"
else
    echo "  ✗ Service is not running"
fi

if systemctl is-enabled --quiet usbip-manager; then
    echo "  ✓ Auto-start enabled"
else
    echo "  ✗ Auto-start not enabled"
fi

# Test web interface
echo ""
echo "Testing web interface..."
sleep 2
if curl -s http://localhost:5000/api/devices > /dev/null 2>&1; then
    echo "  ✓ Web interface responding"
else
    echo "  ⚠ Web interface not responding (may take a moment to start)"
fi

# ============================================================================
# Installation Complete
# ============================================================================

echo ""
echo "========================================="
echo "Installation Complete!"
echo "========================================="
echo ""
echo "✓ Application installed to: $INSTALL_DIR"
echo "✓ Systemd service installed and enabled"
echo "✓ Service will auto-start on reboot"
echo ""
echo "Web Interface:"
echo "  Local:   http://localhost:5000"
echo "  Network: http://$(hostname -I | awk '{print $1}'):5000"
echo ""
echo "Useful Commands:"
echo "  Check status:  sudo systemctl status usbip-manager"
echo "  View logs:     sudo journalctl -u usbip-manager -f"
echo "  Restart:       sudo systemctl restart usbip-manager"
echo "  Stop:          sudo systemctl stop usbip-manager"
echo ""
echo "To test auto-start, reboot your system:"
echo "  sudo reboot"
echo ""
echo "========================================="
