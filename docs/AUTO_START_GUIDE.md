# Auto-Start on Reboot - Complete Guide

This guide explains how to set up the USB/IP Manager to automatically start when your server boots.

## Quick Installation

### Option 1: Automated Installation (Recommended)

Run the installation script that sets up everything:

```bash
cd /mnt/user-data/outputs
sudo bash install-service.sh
```

This script will:
1. ✅ Check that the application is installed in `/opt/usbip-manager`
2. ✅ Install the usbipd systemd service (if needed)
3. ✅ Install the usbip-manager systemd service
4. ✅ Enable both services for auto-start on boot
5. ✅ Start both services immediately

---

### Option 2: Manual Installation

If you prefer to install manually:

#### Step 1: Copy Service Files

```bash
# Copy the usbip-manager service file
sudo cp /mnt/user-data/outputs/usbip-manager.service /etc/systemd/system/

# Copy the usbipd service file (if not already present)
sudo cp /mnt/user-data/outputs/usbipd.service /etc/systemd/system/
```

#### Step 2: Reload Systemd

```bash
sudo systemctl daemon-reload
```

#### Step 3: Enable Services

```bash
# Enable usbipd to start on boot
sudo systemctl enable usbipd

# Enable usbip-manager to start on boot
sudo systemctl enable usbip-manager
```

#### Step 4: Start Services

```bash
# Start usbipd first
sudo systemctl start usbipd

# Then start usbip-manager
sudo systemctl start usbip-manager
```

---

## Verifying Installation

### Check Service Status

```bash
# Check usbip-manager status
sudo systemctl status usbip-manager

# Check usbipd status
sudo systemctl status usbipd
```

You should see `Active: active (running)` in green.

### Check if Enabled for Boot

```bash
# Should show "enabled"
systemctl is-enabled usbip-manager
systemctl is-enabled usbipd
```

### Test Auto-Start

```bash
# Reboot the system
sudo reboot

# After reboot, check if services are running
sudo systemctl status usbip-manager
sudo systemctl status usbipd
```

---

## Managing the Service

### Start/Stop/Restart

```bash
# Start the service
sudo systemctl start usbip-manager

# Stop the service
sudo systemctl stop usbip-manager

# Restart the service
sudo systemctl restart usbip-manager

# Reload after config changes (if app.py modified)
sudo systemctl restart usbip-manager
```

### View Logs

```bash
# View real-time logs
sudo journalctl -u usbip-manager -f

# View last 50 log lines
sudo journalctl -u usbip-manager -n 50

# View logs since last boot
sudo journalctl -u usbip-manager -b

# View logs for specific date
sudo journalctl -u usbip-manager --since "2024-01-01" --until "2024-01-02"
```

### Enable/Disable Auto-Start

```bash
# Enable auto-start on boot
sudo systemctl enable usbip-manager

# Disable auto-start on boot (but don't stop it now)
sudo systemctl disable usbip-manager

# Disable and stop immediately
sudo systemctl disable --now usbip-manager
```

---

## Uninstalling the Service

### Quick Uninstall

```bash
cd /mnt/user-data/outputs
sudo bash uninstall-service.sh
```

### Manual Uninstall

```bash
# Stop the service
sudo systemctl stop usbip-manager

# Disable auto-start
sudo systemctl disable usbip-manager

# Remove service file
sudo rm /etc/systemd/system/usbip-manager.service

# Reload systemd
sudo systemctl daemon-reload

# Reset any failed states
sudo systemctl reset-failed
```

---

## Service Configuration

### Service File Location

```
/etc/systemd/system/usbip-manager.service
```

### Customizing the Service

Edit the service file to customize behavior:

```bash
sudo nano /etc/systemd/system/usbip-manager.service
```

#### Change Port Number

Modify `app.py` to change the port, then restart:

```bash
sudo nano /opt/usbip-manager/app.py
# Change: app.run(host='0.0.0.0', port=5000, debug=True)
# To:     app.run(host='0.0.0.0', port=8080, debug=False)

sudo systemctl restart usbip-manager
```

#### Enable Production Mode

In `app.py`, change `debug=True` to `debug=False`:

```python
# Production mode
app.run(host='0.0.0.0', port=5000, debug=False)
```

Then restart:
```bash
sudo systemctl restart usbip-manager
```

---

## Troubleshooting

### Service Won't Start

**Check the logs:**
```bash
sudo journalctl -u usbip-manager -n 100 --no-pager
```

**Common issues:**

1. **Application not found**
   ```
   Error: /opt/usbip-manager/app.py not found
   ```
   Solution: Run `setup.sh` to install the application first

2. **Python not found**
   ```
   Error: /usr/bin/python3: No such file or directory
   ```
   Solution: Install Python 3 or update service file with correct Python path

3. **Port already in use**
   ```
   Error: Address already in use
   ```
   Solution: Change port in app.py or stop other service using port 5000

4. **Module not found**
   ```
   ModuleNotFoundError: No module named 'flask'
   ```
   Solution: Install Flask: `sudo pip3 install flask`

### Service Starts but Can't Access Web Interface

**Check if service is listening:**
```bash
sudo netstat -tlnp | grep 5000
# or
sudo ss -tlnp | grep 5000
```

**Check firewall:**
```bash
# UFW
sudo ufw allow 5000
sudo ufw status

# firewalld
sudo firewall-cmd --add-port=5000/tcp --permanent
sudo firewall-cmd --reload
```

### Service Crashes on Boot

**Check dependencies:**
```bash
# Make sure usbipd starts first
sudo systemctl status usbipd
```

**Increase restart delay:**
Edit the service file and increase `RestartSec`:
```ini
RestartSec=30
```

### View Crash Reports

```bash
# Check for coredumps
sudo coredumpctl list

# View specific crash
sudo coredumpctl info <PID>
```

---

## Advanced Configuration

### Running on Different Port

Edit `app.py`:
```python
# Change port to 8080
app.run(host='0.0.0.0', port=8080, debug=False)
```

Update firewall:
```bash
sudo ufw allow 8080
```

Restart service:
```bash
sudo systemctl restart usbip-manager
```

### Running with Virtual Environment

Modify service file to use venv:

```ini
[Service]
WorkingDirectory=/opt/usbip-manager
ExecStart=/opt/usbip-manager/venv/bin/python3 /opt/usbip-manager/app.py
```

### Adding Environment Variables

Edit service file:
```ini
[Service]
Environment="FLASK_ENV=production"
Environment="CUSTOM_VAR=value"
```

### Resource Limits

Add resource limits to the service:
```ini
[Service]
MemoryLimit=512M
CPUQuota=50%
```

---

## Service File Explained

```ini
[Unit]
Description=USB/IP Device Manager Web Application
After=network.target usbipd.service    # Start after network and usbipd
Wants=usbipd.service                   # Prefer usbipd to be running

[Service]
Type=simple                            # Simple foreground process
User=root                              # Run as root (required for usbip)
WorkingDirectory=/opt/usbip-manager    # Application directory
ExecStart=/usr/bin/python3 /opt/usbip-manager/app.py  # Command to run
Restart=always                         # Always restart if crashes
RestartSec=10                          # Wait 10 seconds before restart
StandardOutput=journal                 # Send output to systemd journal
StandardError=journal                  # Send errors to systemd journal

[Install]
WantedBy=multi-user.target            # Start in multi-user mode
```

---

## Monitoring

### Create a Monitoring Script

```bash
#!/bin/bash
# Save as /usr/local/bin/check-usbip-manager.sh

if ! systemctl is-active --quiet usbip-manager; then
    echo "USB/IP Manager is not running!"
    systemctl restart usbip-manager
    echo "Service restarted at $(date)" | mail -s "USB/IP Manager Restarted" admin@example.com
fi
```

### Add to Crontab

```bash
# Run check every 5 minutes
sudo crontab -e

# Add this line:
*/5 * * * * /usr/local/bin/check-usbip-manager.sh
```

---

## Testing Auto-Start

```bash
# Test 1: Reboot and verify
sudo reboot

# After reboot
sudo systemctl status usbip-manager
curl http://localhost:5000/api/devices

# Test 2: Simulate crash
sudo killall -9 python3

# Wait 10 seconds, should auto-restart
sleep 10
sudo systemctl status usbip-manager

# Test 3: Check boot time
systemd-analyze blame | grep usbip
```

---

## Best Practices

1. **Always use systemd** instead of rc.local or cron @reboot
2. **Enable logging** to troubleshoot issues
3. **Set appropriate restart policies** to handle crashes
4. **Test after installation** with a reboot
5. **Monitor the service** in production
6. **Keep logs rotated** to prevent disk space issues
7. **Use production mode** (debug=False) in production

---

## Quick Reference

```bash
# Status
sudo systemctl status usbip-manager

# Logs
sudo journalctl -u usbip-manager -f

# Restart
sudo systemctl restart usbip-manager

# Enable/Disable
sudo systemctl enable usbip-manager
sudo systemctl disable usbip-manager

# Manual start/stop
sudo systemctl start usbip-manager
sudo systemctl stop usbip-manager
```
