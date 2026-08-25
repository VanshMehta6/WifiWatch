import subprocess
import re
import platform
import socket

def ping_host(host, timeout=2):
    """
    Returns latency in milliseconds, or None on failure.
    """
    try:
        if platform.system().lower() == 'windows':
            timeout_ms = int(timeout * 1000)
            cmd = ['ping', '-n', '1', '-w', str(timeout_ms), host]
        else:
            cmd = ['ping', '-c', '1', '-W', str(timeout), host]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout+1)
        if result.returncode != 0:
            return None
        output = result.stdout
        if platform.system().lower() == 'windows':
            match = re.search(r'time[= ](\d+)ms', output, re.IGNORECASE)
        else:
            match = re.search(r'time[= ](\d+\.?\d*) ms', output, re.IGNORECASE)
        if match:
            return float(match.group(1))
        return None
    except:
        return None

def get_wifi_info():
    info = {'ssid': None, 'interface': None}
    try:
        if platform.system().lower() == 'windows':
            output = subprocess.check_output(['netsh', 'wlan', 'show', 'interfaces'], universal_newlines=True)
            ssid_match = re.search(r'SSID\s+:\s(.+)', output)
            if ssid_match:
                info['ssid'] = ssid_match.group(1).strip()
            interface_match = re.search(r'Name\s+:\s(.+)', output)
            if interface_match:
                info['interface'] = interface_match.group(1).strip()
        else:
            output = subprocess.check_output(['iwgetid', '-r'], universal_newlines=True)
            info['ssid'] = output.strip()
    except Exception as e:
        print(f"Wi-Fi info error: {e}")
    return info

def get_ip_gateway():
    """
    Returns (ip_address, gateway) for the active IPv4 default route.
    Uses 'route print' on Windows to reliably extract the gateway.
    """
    ip_addr = None
    gateway = None

    try:
        if platform.system().lower() == 'windows':
            # Use 'route print' to get the default gateway
            output = subprocess.check_output(['route', 'print', '-4'], universal_newlines=True)
            lines = output.splitlines()
            # Find the line with "0.0.0.0" destination
            in_route_table = False
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                # The route table starts after a header like "Network Destination" etc.
                if 'Network Destination' in line or 'Netmask' in line:
                    in_route_table = True
                    continue
                if not in_route_table:
                    continue
                # Check for a line starting with 0.0.0.0
                parts = re.split(r'\s+', line)
                if len(parts) >= 5 and parts[0] == '0.0.0.0':
                    # parts: [dest, netmask, gateway, interface, metric]
                    candidate_gw = parts[2]
                    # filter out IPv6 and 0.0.0.0
                    if candidate_gw and candidate_gw != '0.0.0.0' and not candidate_gw.startswith('fe80:'):
                        gateway = candidate_gw
                        # Now find the interface IP for this gateway
                        # We can get it by running ipconfig and matching the interface that has the gateway
                        # For simplicity, we'll get IP from ipconfig later
                        break
            if not gateway:
                # Fallback: use ipconfig parsing (old method, but filter IPv6)
                output = subprocess.check_output(['ipconfig'], universal_newlines=True)
                lines = output.splitlines()
                current_adapter = None
                for i, line in enumerate(lines):
                    if 'adapter' in line.lower():
                        current_adapter = line.strip().rstrip(':')
                    if 'IPv4 Address' in line:
                        parts = line.split(':')
                        if len(parts) > 1:
                            candidate_ip = parts[1].strip()
                            if candidate_ip and not candidate_ip.startswith('127.') and not candidate_ip.startswith('169.254.'):
                                ip_addr = candidate_ip
                    if 'Default Gateway' in line:
                        parts = line.split(':')
                        if len(parts) > 1:
                            candidate_gw = parts[1].strip()
                            if candidate_gw and not candidate_gw.startswith('fe80:'):
                                gateway = candidate_gw
                if not gateway:
                    # Try to get IP from the interface that has the default route
                    # Use ipconfig to get IP of the adapter we found earlier
                    pass
            else:
                # Now get IP address from ipconfig for the interface matching the gateway
                # We can do it by finding the adapter that has this gateway
                if not ip_addr:
                    output = subprocess.check_output(['ipconfig'], universal_newlines=True)
                    lines = output.splitlines()
                    for i, line in enumerate(lines):
                        if 'IPv4 Address' in line:
                            parts = line.split(':')
                            if len(parts) > 1:
                                candidate_ip = parts[1].strip()
                                if candidate_ip and not candidate_ip.startswith('127.'):
                                    ip_addr = candidate_ip
                                    break
        else:
            # Linux
            output = subprocess.check_output(['ip', 'route'], universal_newlines=True)
            match = re.search(r'default via (\S+)', output)
            if match:
                gateway = match.group(1)
            try:
                import netifaces
                iface = netifaces.gateways()['default'][netifaces.AF_INET][1]
                addrs = netifaces.ifaddresses(iface)
                ip_addr = addrs[netifaces.AF_INET][0]['addr']
            except:
                pass
    except Exception as e:
        print(f"IP/gateway error: {e}")
        # Final fallback: use socket to get IP of default interface
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(('8.8.8.8', 80))
            ip_addr = s.getsockname()[0]
            s.close()
        except:
            pass
    return ip_addr, gateway