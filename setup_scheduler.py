#!/usr/bin/env python3
'''
Git Automation Scheduler
========================
Sets up automatic scheduling for the Git automation script
'''

import os
import sys
import subprocess
import platform
from pathlib import Path

def create_windows_task():
    '''Create Windows Task Scheduler entry'''
    script_path = Path(__file__).parent / "git_automation.py"
    python_path = sys.executable

    xml_content = f'''<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Date>{datetime.now().isoformat()}</Date>
    <Author>Git Automation</Author>
    <Description>Automatically commit and push Git changes every hour</Description>
  </RegistrationInfo>
  <Triggers>
    <CalendarTrigger>
      <Repetition>
        <Interval>PT1H</Interval>
        <StopAtDurationEnd>false</StopAtDurationEnd>
      </Repetition>
      <StartBoundary>2025-01-01T00:00:00</StartBoundary>
      <Enabled>true</Enabled>
    </CalendarTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      <LogonType>InteractiveToken</LogonType>
      <RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <AllowHardTerminate>true</AllowHardTerminate>
    <StartWhenAvailable>false</StartWhenAvailable>
    <RunOnlyIfNetworkAvailable>false</RunOnlyIfNetworkAvailable>
    <IdleSettings>
      <StopOnIdleEnd>false</StopOnIdleEnd>
      <RestartOnIdle>false</RestartOnIdle>
    </IdleSettings>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <Enabled>true</Enabled>
    <Hidden>false</Hidden>
    <RunOnlyIfIdle>false</RunOnlyIfIdle>
    <WakeToRun>false</WakeToRun>
    <ExecutionTimeLimit>PT0S</ExecutionTimeLimit>
    <Priority>7</Priority>
  </Settings>
  <Actions>
    <Exec>
      <Command>{python_path}</Command>
      <Arguments>"{script_path}"</Arguments>
    </Exec>
  </Actions>
</Task>'''

    with open('git_automation_task.xml', 'w') as f:
        f.write(xml_content)

    # Import task
    cmd = f'schtasks /create /tn "GitAutomation" /xml "git_automation_task.xml" /f'
    subprocess.run(cmd, shell=True)

    print("✅ Windows Task created successfully")
    print("🎯 Task will run every hour when computer is on")

def create_mac_launchd():
    '''Create macOS launchd plist'''
    script_path = Path(__file__).parent / "git_automation.py"
    python_path = sys.executable
    plist_path = Path.home() / "Library" / "LaunchAgents" / "com.gitautomation.plist"

    plist_content = f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.gitautomation</string>
    <key>ProgramArguments</key>
    <array>
        <string>{python_path}</string>
        <string>{script_path}</string>
    </array>
    <key>StartInterval</key>
    <integer>3600</integer>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <false/>
    <key>StandardOutPath</key>
    <string>{Path.home()}/git_automation.log</string>
    <key>StandardErrorPath</key>
    <string>{Path.home()}/git_automation_error.log</string>
</dict>
</plist>'''

    plist_path.parent.mkdir(exist_ok=True)
    with open(plist_path, 'w') as f:
        f.write(plist_content)

    # Load the launch agent
    subprocess.run(['launchctl', 'load', str(plist_path)])

    print(f"✅ macOS LaunchAgent created: {plist_path}")
    print("🎯 Will run every hour automatically")

def create_linux_cron():
    '''Create Linux cron job'''
    script_path = Path(__file__).parent / "git_automation.py"
    python_path = sys.executable

    # Get current crontab
    try:
        result = subprocess.run(['crontab', '-l'], capture_output=True, text=True)
        current_cron = result.stdout if result.returncode == 0 else ""
    except:
        current_cron = ""

    # Add our job if not already present
    git_automation_line = f"0 * * * * {python_path} {script_path} >> {Path.home()}/git_automation.log 2>&1"

    if "git_automation.py" not in current_cron:
        new_cron = current_cron + "\n" + git_automation_line + "\n"

        # Write new crontab
        process = subprocess.Popen(['crontab', '-'], stdin=subprocess.PIPE, text=True)
        process.communicate(input=new_cron)

        print("✅ Linux cron job created successfully")
        print("🎯 Will run every hour at minute 0")
    else:
        print("ℹ️  Cron job already exists")

def setup_scheduler():
    '''Setup scheduler based on operating system'''
    system = platform.system().lower()

    print(f"🖥️  Detected OS: {system}")
    print("⚙️  Setting up automatic scheduling...")

    try:
        if system == "windows":
            create_windows_task()
        elif system == "darwin":  # macOS
            create_mac_launchd()
        elif system == "linux":
            create_linux_cron()
        else:
            print(f"❌ Unsupported operating system: {system}")
            return False

        return True

    except Exception as e:
        print(f"❌ Error setting up scheduler: {e}")
        return False

if __name__ == "__main__":
    import datetime

    print("🚀 Git Automation Scheduler Setup")
    print("="*40)

    if setup_scheduler():
        print("\n✅ Setup completed successfully!")
        print("\n📋 What happens next:")
        print("  • Script runs every hour when your laptop is on")
        print("  • Automatically finds all Git repositories")
        print("  • Commits and pushes changes if found")
        print("  • Keeps your GitHub contribution graph green! 🟢")
        print(f"  • Logs saved to: {Path.home()}/git_automation.log")

        print("\n🎛️  Manual controls:")
        print("  • Run now: python git_automation.py")
        print("  • View logs: tail -f ~/git_automation.log")

        if platform.system().lower() == "windows":
            print("  • Manage task: Task Scheduler > GitAutomation")
        elif platform.system().lower() == "darwin":
            print("  • Stop: launchctl unload ~/Library/LaunchAgents/com.gitautomation.plist")
        elif platform.system().lower() == "linux": 
            print("  • Edit: crontab -e")

    else:
        print("\n❌ Setup failed. You may need to run manually:")
        print("  python git_automation.py")
