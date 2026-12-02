# Cisco Network Automation Bot

A Python tool that connects to a Cisco IOS-XE device over SSH, backs up its running config, checks interface health and posts the result to Discord. I built it so I wouldn't have to log in and look: if an interface goes down, the alert tells me which one.

<img width="771" height="533" alt="Discord alert from the bot" src="https://github.com/user-attachments/assets/d8a609bb-62e3-4527-af0e-4908cd11d507" />

## What it does

1. Connects to the device over SSH with Netmiko.
2. Saves `show running-config` to `backups/<host>_<timestamp>.txt`.
3. Parses `show ip interface brief` and flags any interface whose status or protocol is down. Interfaces that are administratively down are skipped, because those were shut on purpose.
4. Sends a Discord embed: green if everything is healthy, red listing each down interface, red if the connection fails.
5. Exits with 0 (healthy), 1 (interfaces down) or 2 (unreachable), so it can run from cron or a CI job.

## Setup

```bash
git clone https://github.com/Juvensky/Cisco-Network-Automation-Bot.git
cd Cisco-Network-Automation-Bot
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in the device and Discord webhook
python network_monitor.py
```

Credentials live in `.env`, which git ignores. Nothing sensitive is hardcoded.

To run it every 15 minutes with cron:

```
*/15 * * * * cd /path/to/Cisco-Network-Automation-Bot && .venv/bin/python network_monitor.py
```

## Where I ran it

I tested it against a Cisco IOS-XE device, running the script from AWS CloudShell and EC2.

## Stack

Python, Netmiko, Discord webhooks, python-dotenv

## Next steps

- Check a list of devices from an inventory file instead of a single host
- Diff each backup against the last one and alert on config changes
- Push backups to S3
