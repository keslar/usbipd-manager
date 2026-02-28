#!/usr/bin/env python3
"""
USB/IP Device Management Web Application
=========================================

A Flask-based web application for managing USB/IP devices on a Linux server.

Requirements:
- Python 3.6+
- Flask: pip install flask
- usbip tools installed on the system (usually from linux-tools package)
- Run usbipd daemon separately: sudo usbipd -D

Usage:
    # Install dependencies
    pip install flask

    # Run the application (requires sudo for usbip commands)
    sudo python3 app.py

    # Access the web interface at:
    http://localhost:5000

Note: This application requires root/sudo privileges to run usbip commands.
"""

from flask import Flask, render_template, jsonify, request
import subprocess
import re
import logging
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# ============================================================================
# Helper Functions
# ============================================================================

def parse_usbip_list_output(output):
    """
    Parse the output of 'usbip list --local' command.
    
    Expected format:
     - busid 1-1.2 (0403:6001)
       Standard Microsystems Corp. : unknown product (0403:6001)
    
    Or for bound devices:
     - busid 1-1.2 (0403:6001)
       Standard Microsystems Corp. : unknown product (0403:6001)
       (usbip-host)  <- This indicates device is bound
    
    Args:
        output (str): Raw output from usbip list --local
    
    Returns:
        list: List of dictionaries containing device information
    """
    devices = []
    lines = output.strip().split('\n')
    
    # Get list of currently bound devices for faster lookup
    bound_devices = get_bound_devices()
    logger.debug(f"Found {len(bound_devices)} bound devices: {bound_devices}")
    
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        
        # Look for busid lines (starting with "- busid")
        if line.startswith('- busid'):
            # Parse busid line: "- busid 1-1.2 (0403:6001)"
            match = re.match(r'-\s+busid\s+(\S+)\s+\(([0-9a-fA-F:]+)\)', line)
            if match:
                busid = match.group(1)
                vid_pid = match.group(2)
                
                # Next line typically contains the description
                description = "Unknown Device"
                state_from_output = None
                
                # Look ahead for description and state
                if i + 1 < len(lines):
                    desc_line = lines[i + 1].strip()
                    # Remove leading/trailing whitespace and clean up
                    if desc_line and not desc_line.startswith('-'):
                        description = desc_line
                        
                        # Check if there's a driver indication on the next line
                        if i + 2 < len(lines):
                            driver_line = lines[i + 2].strip()
                            # Look for (usbip-host) or similar indicator
                            if 'usbip' in driver_line.lower():
                                state_from_output = "Shared"
                
                # Determine state with multiple methods (in priority order):
                # 1. Check if in bound_devices set (most reliable)
                # 2. Check from usbip list output
                # 3. Check sysfs
                if busid in bound_devices:
                    state = "Shared"
                elif state_from_output:
                    state = state_from_output
                else:
                    state = get_device_state(busid)
                
                devices.append({
                    'busid': busid,
                    'vid_pid': vid_pid,
                    'description': description,
                    'state': state
                })
                
                i += 2  # Skip to next device
                continue
        
        i += 1
    
    return devices


def get_bound_devices():
    """
    Get a set of currently bound (exported) device bus IDs.
    Uses 'usbip port' command to check which devices are currently exported.
    
    Returns:
        set: Set of bound device busids
    """
    bound_devices = set()
    
    try:
        # Run usbip port to see exported devices
        result = subprocess.run(
            ['usbip', 'port'],
            capture_output=True,
            text=True,
            timeout=5,
            check=False
        )
        
        # Parse output looking for busid
        # Format is typically:
        # Port 00: <Port in Use> at Full Speed(12Mbps)
        #        unknown vendor : unknown product (0000:0000)
        #        1-1 -> usbip://localhost:3240/1-1
        for line in result.stdout.split('\n'):
            # Look for lines with busid format (e.g., "1-1" or "1-1.2")
            match = re.search(r'\b(\d+-[\d\.]+)\b', line)
            if match and '->' in line:
                bound_devices.add(match.group(1))
                
    except Exception as e:
        logger.debug(f"Could not get bound devices via usbip port: {e}")
    
    return bound_devices


def get_device_connections():
    """
    Get information about remote clients connected to USB/IP devices.
    
    Parses the output of 'usbip list --local' and checks sysfs for connection info.
    Also can check usbipd status files or network connections.
    
    Returns:
        dict: Dictionary mapping busid -> connection info
              {
                  'busid': {
                      'remote_host': str,
                      'remote_port': int,
                      'connected': bool
                  }
              }
    """
    connections = {}
    
    try:
        # Method 1: Check sysfs for connection information
        # When a device is attached, sysfs shows the connection details
        device_dir = '/sys/devices/platform/vhci_hcd.0'
        
        if os.path.exists(device_dir):
            # Check status file
            status_path = os.path.join(device_dir, 'status')
            if os.path.exists(status_path):
                with open(status_path, 'r') as f:
                    lines = f.readlines()
                    
                    # Parse status output
                    # Format varies, but typically shows port, status, speed, and socket info
                    for line in lines[1:]:  # Skip header
                        parts = line.split()
                        if len(parts) >= 6:
                            # Extract connection info if device is connected
                            port = parts[0]
                            status = parts[1]
                            if status != '4':  # 4 means available/not used
                                # Device is connected
                                # More parsing needed based on kernel version
                                pass
        
        # Method 2: Check network connections to usbipd port (3240)
        # Use netstat or ss to see active connections
        result = subprocess.run(
            ['ss', '-tn', 'sport', '=', ':3240'],
            capture_output=True,
            text=True,
            timeout=5,
            check=False
        )
        
        if result.returncode == 0:
            # Parse ss output to get remote IPs
            for line in result.stdout.split('\n')[1:]:  # Skip header
                parts = line.split()
                if len(parts) >= 5:
                    # Extract remote address
                    remote = parts[4]
                    if ':' in remote:
                        remote_ip = remote.rsplit(':', 1)[0]
                        # Store connection info
                        # Note: We can't easily map this to specific busid without more info
                        
        # Method 3: Parse /sys/kernel/debug/usbip/usbip-host if available
        debug_path = '/sys/kernel/debug/usbip/usbip-host'
        if os.path.exists(debug_path):
            try:
                with open(debug_path, 'r') as f:
                    content = f.read()
                    # Parse debug info for connection details
                    # Format includes socket info and remote address
            except (PermissionError, IOError):
                pass
                
    except Exception as e:
        logger.debug(f"Error getting device connections: {e}")
    
    return connections


def get_active_connections():
    """
    Get list of active network connections to the usbipd daemon (port 3240).
    
    Returns:
        list: List of connection dictionaries with remote_ip, local_ip, state
    """
    connections = []
    
    try:
        # Use ss command to check connections on port 3240
        result = subprocess.run(
            ['ss', '-tnp', 'sport', '=', ':3240'],
            capture_output=True,
            text=True,
            timeout=5,
            check=False
        )
        
        if result.returncode == 0:
            lines = result.stdout.strip().split('\n')
            
            # Parse output (skip header)
            for line in lines[1:]:
                parts = line.split()
                if len(parts) >= 5:
                    state = parts[0]
                    local_addr = parts[3]
                    remote_addr = parts[4]
                    
                    # Extract IP and port
                    if ':' in remote_addr:
                        remote_ip, remote_port = remote_addr.rsplit(':', 1)
                        
                        connections.append({
                            'state': state,
                            'remote_ip': remote_ip.strip('[]'),  # Remove brackets from IPv6
                            'remote_port': remote_port,
                            'local_addr': local_addr
                        })
    
    except Exception as e:
        logger.debug(f"Error getting active connections: {e}")
    
    return connections


def get_device_state(busid):
    """
    Determine if a device is currently bound (shared) or not.
    
    A device is bound if it's using the usbip-host driver.
    We check this by reading the driver symlink in sysfs.
    
    Args:
        busid (str): Device bus ID
    
    Returns:
        str: "Shared" if bound, "Not shared" otherwise
    """
    try:
        # Method 1: Check the driver symlink
        driver_path = f'/sys/bus/usb/devices/{busid}/driver'
        
        if os.path.islink(driver_path):
            # Read the symlink to see what driver is bound
            driver_link = os.readlink(driver_path)
            if 'usbip' in driver_link:
                return "Shared"
        
        # Method 2: Check usbip_status file (some systems have this)
        status_path = f'/sys/bus/usb/devices/{busid}/usbip_status'
        if os.path.exists(status_path):
            with open(status_path, 'r') as f:
                status = f.read().strip()
                if status == '6':  # SDEV_ST_USED means device is exported
                    return "Shared"
        
        # Method 3: Check if usbip-host module has claimed this device
        # by looking at the uevent file
        uevent_path = f'/sys/bus/usb/devices/{busid}/uevent'
        if os.path.exists(uevent_path):
            with open(uevent_path, 'r') as f:
                uevent = f.read()
                if 'DRIVER=usbip-host' in uevent:
                    return "Shared"
                    
    except (OSError, IOError, PermissionError) as e:
        logger.debug(f"Error checking device state for {busid}: {e}")
    
    return "Not shared"


def run_usbip_command(args):
    """
    Safely run a usbip command without shell=True.
    
    Args:
        args (list): Command arguments as a list
    
    Returns:
        tuple: (success: bool, output: str, error: str)
    """
    try:
        result = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=10,
            check=False  # Don't raise exception on non-zero exit
        )
        
        success = result.returncode == 0
        return success, result.stdout, result.stderr
    
    except subprocess.TimeoutExpired:
        logger.error(f"Command timed out: {' '.join(args)}")
        return False, "", "Command timed out"
    
    except Exception as e:
        logger.error(f"Error running command: {e}")
        return False, "", str(e)


# ============================================================================
# API Endpoints
# ============================================================================

@app.route('/api/connections', methods=['GET'])
def get_connections():
    """
    GET /api/connections
    
    Get information about active remote connections to the usbipd daemon.
    
    Returns:
        JSON: {
            "success": bool,
            "connections": [
                {
                    "remote_ip": str,
                    "remote_port": str,
                    "state": str,
                    "local_addr": str
                }
            ]
        }
    """
    logger.info("Fetching active connections")
    
    try:
        connections = get_active_connections()
        
        return jsonify({
            'success': True,
            'connections': connections,
            'count': len(connections)
        })
    
    except Exception as e:
        logger.error(f"Error fetching connections: {e}")
        return jsonify({
            'success': False,
            'connections': [],
            'message': str(e)
        }), 500


@app.route('/api/debug/device-state/<busid>', methods=['GET'])
def debug_device_state(busid):
    """
    GET /api/debug/device-state/<busid>
    
    Debug endpoint to show all state detection methods for a device.
    
    Returns:
        JSON: Detailed state information from multiple detection methods
    """
    result = {
        'busid': busid,
        'checks': {}
    }
    
    # Check 1: Driver symlink
    try:
        driver_path = f'/sys/bus/usb/devices/{busid}/driver'
        if os.path.islink(driver_path):
            driver_link = os.readlink(driver_path)
            result['checks']['driver_symlink'] = {
                'exists': True,
                'target': driver_link,
                'is_usbip': 'usbip' in driver_link
            }
        else:
            result['checks']['driver_symlink'] = {'exists': False}
    except Exception as e:
        result['checks']['driver_symlink'] = {'error': str(e)}
    
    # Check 2: usbip_status
    try:
        status_path = f'/sys/bus/usb/devices/{busid}/usbip_status'
        if os.path.exists(status_path):
            with open(status_path, 'r') as f:
                status = f.read().strip()
                result['checks']['usbip_status'] = {
                    'exists': True,
                    'value': status,
                    'is_exported': status == '6'
                }
        else:
            result['checks']['usbip_status'] = {'exists': False}
    except Exception as e:
        result['checks']['usbip_status'] = {'error': str(e)}
    
    # Check 3: uevent
    try:
        uevent_path = f'/sys/bus/usb/devices/{busid}/uevent'
        if os.path.exists(uevent_path):
            with open(uevent_path, 'r') as f:
                uevent = f.read()
                result['checks']['uevent'] = {
                    'exists': True,
                    'content': uevent,
                    'has_usbip_driver': 'DRIVER=usbip-host' in uevent
                }
        else:
            result['checks']['uevent'] = {'exists': False}
    except Exception as e:
        result['checks']['uevent'] = {'error': str(e)}
    
    # Check 4: In bound devices list
    bound_devices = get_bound_devices()
    result['checks']['bound_devices_list'] = {
        'all_bound': list(bound_devices),
        'is_in_list': busid in bound_devices
    }
    
    # Final computed state
    result['computed_state'] = get_device_state(busid)
    
    return jsonify(result)


@app.route('/api/devices', methods=['GET'])
def get_devices():
    """
    GET /api/devices
    
    List all local USB devices using 'usbip list --local'.
    
    Returns:
        JSON: {
            "success": bool,
            "devices": [
                {
                    "busid": str,
                    "vid_pid": str,
                    "description": str,
                    "state": str
                },
                ...
            ],
            "message": str (optional, on error)
        }
    """
    logger.info("Fetching local USB devices")
    
    success, output, error = run_usbip_command(['usbip', 'list', '--local'])
    
    if not success:
        logger.error(f"Failed to list devices: {error}")
        return jsonify({
            'success': False,
            'devices': [],
            'message': f"Failed to list devices: {error}"
        }), 500
    
    if not output.strip():
        logger.info("No USB devices found")
        return jsonify({
            'success': True,
            'devices': [],
            'message': "No USB devices found"
        })
    
    devices = parse_usbip_list_output(output)
    logger.info(f"Found {len(devices)} USB devices")
    
    # Get active connections to add to device info
    connections = get_active_connections()
    
    return jsonify({
        'success': True,
        'devices': devices,
        'connections': connections,
        'connection_count': len(connections)
    })


@app.route('/api/bind', methods=['POST'])
def bind_device():
    """
    POST /api/bind
    
    Bind (share) a USB device using 'usbip bind --busid=<BUSID>'.
    
    Request Body:
        {
            "busid": str  // e.g., "1-1.2"
        }
    
    Returns:
        JSON: {
            "success": bool,
            "message": str
        }
    """
    data = request.get_json()
    
    if not data or 'busid' not in data:
        return jsonify({
            'success': False,
            'message': 'Missing required field: busid'
        }), 400
    
    busid = data['busid']
    
    # Validate busid format (basic validation)
    if not re.match(r'^[\d\-\.]+$', busid):
        return jsonify({
            'success': False,
            'message': f'Invalid busid format: {busid}'
        }), 400
    
    logger.info(f"Binding device: {busid}")
    
    success, output, error = run_usbip_command([
        'usbip', 'bind', '--busid', busid
    ])
    
    if success:
        logger.info(f"Successfully bound device: {busid}")
        return jsonify({
            'success': True,
            'message': f'Successfully bound device {busid}'
        })
    else:
        logger.error(f"Failed to bind device {busid}: {error}")
        return jsonify({
            'success': False,
            'message': f'Failed to bind device: {error or output}'
        }), 500


@app.route('/api/unbind', methods=['POST'])
def unbind_device():
    """
    POST /api/unbind
    
    Unbind (unshare) a USB device using 'usbip unbind --busid=<BUSID>'.
    
    Request Body:
        {
            "busid": str  // e.g., "1-1.2"
        }
    
    Returns:
        JSON: {
            "success": bool,
            "message": str
        }
    """
    data = request.get_json()
    
    if not data or 'busid' not in data:
        return jsonify({
            'success': False,
            'message': 'Missing required field: busid'
        }), 400
    
    busid = data['busid']
    
    # Validate busid format (basic validation)
    if not re.match(r'^[\d\-\.]+$', busid):
        return jsonify({
            'success': False,
            'message': f'Invalid busid format: {busid}'
        }), 400
    
    logger.info(f"Unbinding device: {busid}")
    
    success, output, error = run_usbip_command([
        'usbip', 'unbind', '--busid', busid
    ])
    
    if success:
        logger.info(f"Successfully unbound device: {busid}")
        return jsonify({
            'success': True,
            'message': f'Successfully unbound device {busid}'
        })
    else:
        logger.error(f"Failed to unbind device {busid}: {error}")
        return jsonify({
            'success': False,
            'message': f'Failed to unbind device: {error or output}'
        }), 500


# ============================================================================
# Web Interface Routes
# ============================================================================

@app.route('/')
def index():
    """
    Serve the main web interface.
    """
    return render_template('index.html')


# ============================================================================
# Main Entry Point
# ============================================================================

if __name__ == '__main__':
    print("""
    ========================================
    USB/IP Device Management Server
    ========================================
    
    Server starting on http://0.0.0.0:5000
    
    Note: This application requires root/sudo privileges
          to run usbip commands.
    
    Make sure usbipd daemon is running:
        sudo usbipd -D
    
    ========================================
    """)
    
    # Run Flask application
    # host='0.0.0.0' makes it accessible from other machines
    # debug=True enables auto-reload during development (disable in production)
    app.run(host='0.0.0.0', port=5000, debug=True)
