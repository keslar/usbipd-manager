# USB/IP Device Manager

> **Repository layout** (after restructure)
> ```
> usbip-manager/
> ├── src/
> │   ├── app.py                  # Flask backend
> │   ├── static/
> │   │   ├── css/style.css
> │   │   └── js/main.js
> │   └── templates/index.html
> ├── scripts/
> │   ├── install.sh              # Full one-shot installer
> │   ├── install-service.sh      # Service-only installer
> │   └── uninstall-service.sh
> ├── systemd/
> │   ├── usbip-manager.service
> │   └── usbipd.service
> ├── tests/
> │   └── test_app.py
> ├── docs/
> │   └── AUTO_START_GUIDE.md
> ├── .github/
> │   ├── workflows/ci.yml
> │   ├── ISSUE_TEMPLATE/
> │   └── PULL_REQUEST_TEMPLATE.md
> ├── .env.example
> ├── .gitignore
> ├── CHANGELOG.md
> ├── CONTRIBUTING.md
> ├── LICENSE
> ├── README.md
> └── requirements.txt
> ```

A modern web application for managing USB/IP devices on a Linux server. This application provides a simple REST API and web interface to list, bind, and unbind USB devices for sharing over the network using USB/IP.

## Features

- 🔌 **Device Management**: List all local USB devices with detailed information
- 🌐 **Web Interface**: Clean, modern UI for easy device management
- 🔄 **Real-time Updates**: Refresh device list and status with one click
- 🚀 **REST API**: Full API for programmatic access
- 🔒 **Safe Execution**: Runs usbip commands without shell injection vulnerabilities
- 📱 **Responsive Design**: Works on desktop, tablet, and mobile devices

## Prerequisites

### System Requirements

- Linux operating system (Ubuntu, Debian, Fedora, etc.)
- Python 3.6 or higher
- USB/IP tools installed
- Root/sudo privileges (required for usbip commands)

### Installing USB/IP Tools

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install linux-tools-generic usbip
```

**Fedora/RHEL:**
```bash
sudo dnf install usbip-utils
```

**Arch Linux:**
```bash
sudo pacman -S usbip
```

## Installation

1. **Clone or download this repository:**
   ```bash
   cd /opt
   sudo git clone <repository-url> usbip-manager
   cd usbip-manager
   ```

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
   
   Or install Flask directly:
   ```bash
   pip install flask
   ```

3. **Start the usbipd daemon:**
   ```bash
   sudo modprobe usbip-host
   sudo usbipd -D
   ```
   
   To make usbipd start automatically on boot, create a systemd service (see below).

## Usage

### Running the Application

**Basic usage (requires sudo):**
```bash
sudo python3 app.py
```

The server will start on `http://0.0.0.0:5000`

**Access the web interface:**
- Local: http://localhost:5000
- Network: http://YOUR_SERVER_IP:5000

### REST API Endpoints

#### 1. List Devices
```http
GET /api/devices
```

**Response:**
```json
{
  "success": true,
  "devices": [
    {
      "busid": "1-1.2",
      "vid_pid": "0403:6001",
      "description": "FTDI USB Serial Device",
      "state": "Not shared"
    }
  ]
}
```

#### 2. Bind Device
```http
POST /api/bind
Content-Type: application/json

{
  "busid": "1-1.2"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Successfully bound device 1-1.2"
}
```

#### 3. Unbind Device
```http
POST /api/unbind
Content-Type: application/json

{
  "busid": "1-1.2"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Successfully unbound device 1-1.2"
}
```

## Project Structure

```
usbip-manager/
├── app.py                 # Flask backend application
├── requirements.txt       # Python dependencies
├── templates/
│   └── index.html        # Main web interface template
└── static/
    ├── main.js           # Frontend JavaScript
    └── style.css         # CSS styles
```

## Running as a System Service

To run the USB/IP Manager as a systemd service that starts automatically on boot:

1. **Create a systemd service file:**
   ```bash
   sudo nano /etc/systemd/system/usbip-manager.service
   ```

2. **Add the following content:**
   ```ini
   [Unit]
   Description=USB/IP Device Manager Web Interface
   After=network.target

   [Service]
   Type=simple
   User=root
   WorkingDirectory=/opt/usbip-manager
   ExecStart=/usr/bin/python3 /opt/usbip-manager/app.py
   Restart=always
   RestartSec=10

   [Install]
   WantedBy=multi-user.target
   ```

3. **Enable and start the service:**
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable usbip-manager
   sudo systemctl start usbip-manager
   ```

4. **Check service status:**
   ```bash
   sudo systemctl status usbip-manager
   ```

## Client-Side Usage

After binding a device on the server, clients can attach to it:

**On the client machine:**

1. **Install USB/IP tools:**
   ```bash
   sudo apt-get install linux-tools-generic usbip
   ```

2. **Load the kernel module:**
   ```bash
   sudo modprobe vhci-hcd
   ```

3. **List available devices:**
   ```bash
   usbip list --remote=SERVER_IP
   ```

4. **Attach a device:**
   ```bash
   sudo usbip attach --remote=SERVER_IP --busid=1-1.2
   ```

5. **Detach a device:**
   ```bash
   sudo usbip detach --port=0
   ```

## Security Considerations

⚠️ **Important Security Notes:**

- This application does **not** include authentication or authorization
- It is designed for use on **trusted networks only**
- Anyone with network access can bind/unbind devices
- Consider using a reverse proxy with authentication (nginx, Apache) for production use
- Use firewall rules to restrict access to port 5000

### Adding Authentication (Optional)

To add basic authentication, consider using:
- Flask-HTTPAuth for HTTP Basic Auth
- Nginx reverse proxy with authentication
- VPN access to the management interface

## Troubleshooting

### "Permission denied" errors
- Make sure you're running the application with `sudo`
- Check that your user has permissions to run usbip commands

### "usbip: command not found"
- Install the linux-tools package for your kernel version
- On some systems, the command might be in `/usr/lib/linux-tools/`

### Devices not showing up
- Check if USB devices are properly connected: `lsusb`
- Verify usbipd is running: `sudo systemctl status usbipd`
- Check kernel modules: `lsmod | grep usbip`

### "Device or resource busy"
- The device might be in use by another driver
- Try unbinding the device first
- Check `dmesg` for kernel messages

### Cannot access from other machines
- Check firewall settings: `sudo ufw allow 5000`
- Verify the Flask app is binding to 0.0.0.0, not 127.0.0.1
- Ensure port 3240 (usbipd) is also open

## Development

### Running in Development Mode

The application runs in debug mode by default when started with `python3 app.py`. This enables:
- Auto-reload on code changes
- Detailed error messages
- Flask debug toolbar

For production, modify `app.py` to set `debug=False`.

### Making Changes

1. **Backend changes:** Edit `app.py`
2. **Frontend UI:** Edit `templates/index.html`
3. **Frontend logic:** Edit `static/main.js`
4. **Styling:** Edit `static/style.css`

## License

This project is provided as-is for educational and personal use.

## Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.

## Author

Created for USB/IP device management on Linux servers.

## Acknowledgments

- USB/IP project for the excellent USB device sharing protocol
- Flask framework for the web application foundation
