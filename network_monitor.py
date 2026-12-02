"""Back up a Cisco IOS-XE device's running config, check interface health,
and post the result to a Discord webhook.

Settings come from environment variables (see .env.example).
"""
import os
import sys
from datetime import datetime
from pathlib import Path

import requests
from dotenv import load_dotenv
from netmiko import ConnectHandler

GREEN = 3066993
RED = 15158332

load_dotenv()

BACKUP_DIR = Path(os.getenv("BACKUP_DIR", "backups"))
DISCORD_URL = os.getenv("DISCORD_URL")

device = {
    "device_type": "cisco_ios",
    "host": os.getenv("ROUTER_HOST"),
    "username": os.getenv("ROUTER_USER"),
    "password": os.getenv("ROUTER_PASS"),
    "port": int(os.getenv("ROUTER_PORT", "22")),
}


def discord_alert(content, color=GREEN):
    """Send an embed to Discord. Print it if no webhook is configured."""
    print(content)
    if not DISCORD_URL:
        return
    payload = {
        "username": "Network Bot",
        "embeds": [{
            "title": f"Network event: {device['host']}",
            "description": content,
            "color": color,
            "timestamp": datetime.now().astimezone().isoformat(),
        }],
    }
    try:
        requests.post(DISCORD_URL, json=payload, timeout=10).raise_for_status()
    except requests.RequestException as e:
        print(f"Discord alert failed: {e}", file=sys.stderr)


def find_down_interfaces(output):
    """Return interfaces that are unexpectedly down in `show ip interface brief`.

    Interfaces that are administratively down (shut on purpose) are skipped,
    so they don't raise false alerts.
    """
    down = []
    for line in output.splitlines()[1:]:  # skip the header row
        parts = line.split()
        if len(parts) < 6 or "administratively down" in line:
            continue
        name, status, protocol = parts[0], parts[-2], parts[-1]
        if status == "down" or protocol == "down":
            down.append(f"{name} (status {status}, protocol {protocol})")
    return down


def save_backup(config):
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = BACKUP_DIR / f"{device['host']}_{stamp}.txt"
    path.write_text(config)
    return path


def main():
    missing = [k for k in ("ROUTER_HOST", "ROUTER_USER", "ROUTER_PASS") if not os.getenv(k)]
    if missing:
        sys.exit(f"Missing settings: {', '.join(missing)}. Copy .env.example to .env and fill it in.")

    try:
        with ConnectHandler(**device) as ssh:
            print(f"Connected to {device['host']}. Running checks...")
            backup = save_backup(ssh.send_command("show running-config"))
            interfaces = ssh.send_command("show ip interface brief")
    except Exception as e:
        discord_alert(f"❌ **Critical:** could not connect to {device['host']}: {e}", RED)
        return 2

    down = find_down_interfaces(interfaces)
    if down:
        discord_alert("⚠️ **Interfaces down:**\n" + "\n".join(f"- {i}" for i in down)
                      + f"\nConfig backed up to `{backup}`.", RED)
        return 1

    discord_alert(f"✅ Health check passed. Config backed up to `{backup}`.", GREEN)
    return 0


if __name__ == "__main__":
    sys.exit(main())
