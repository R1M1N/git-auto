# Git Green Tile Automation 🟢

Keep your GitHub contribution graph green with automated commits and pushes!

## 🚀 Features

- **Automatic Discovery**: Finds all Git repositories on your system
- **Smart Commits**: Only commits when there are actual changes
- **VS Code Integration**: Runs only when VS Code is active (configurable)
- **Cross-Platform**: Works on Windows, macOS, and Linux
- **Safe**: Creates backups and handles errors gracefully
- **Customizable**: Easy to configure commit messages and search paths

## 📋 Quick Setup

### 1. Install Dependencies
```bash
pip install psutil
```

### 2. Run Setup (One-time)
```bash
python setup_scheduler.py
```

### 3. Test Manually
```bash
python git_automation.py
```

## 📁 Files Created

- `git_automation.py` - Main automation script
- `setup_scheduler.py` - One-time setup for scheduling
- `git_automation_config.json` - Configuration file
- `~/git_automation.log` - Activity logs

## ⚙️ How It Works

1. **Scans** your system for Git repositories
2. **Checks** each repo for uncommitted changes
3. **Commits** changes with randomized commit messages
4. **Pushes** to remote repository
5. **Runs every hour** when your laptop is on

## 🔧 Configuration

Edit `git_automation_config.json` to customize:

- **search_paths**: Directories to scan for Git repos
- **commit_messages**: List of commit messages to use
- **check_vscode**: Whether to run only when VS Code is active
- **excluded_paths**: Directories to skip

## 🎛️ Manual Controls

### Run Once
```bash
python git_automation.py
```

### View Logs
```bash
# Linux/macOS
tail -f ~/git_automation.log

# Windows
type %USERPROFILE%\git_automation.log
```

### Stop Automation

**Windows:**
- Open Task Scheduler
- Find "GitAutomation" task
- Disable or delete

**macOS:**
```bash
launchctl unload ~/Library/LaunchAgents/com.gitautomation.plist
```

**Linux:**
```bash
crontab -e
# Remove the git_automation line
```

## 🛡️ Safety Features

- **No Force Push**: Never forces pushes
- **Change Detection**: Only commits when there are actual changes
- **Error Handling**: Continues if individual repos fail
- **Logging**: Comprehensive logging for debugging
- **VS Code Detection**: Optional check for active development

## 📊 What You Get

- 🟢 **Green GitHub tiles** every day you code
- 📈 **Consistent contribution graph**
- 💾 **Automatic backup** of your work
- 🕐 **Time-based commits** throughout the day
- 📋 **Detailed logs** of all activity

## ⚠️ Important Notes

- Make sure your Git repositories have proper remote origins configured
- The script respects `.gitignore` files
- Only runs when your laptop is powered on
- Requires internet connection for pushing

## 🤝 Contributing

Feel free to customize the commit messages, search paths, or add new features!

## 📄 License

Free to use and modify. Keep your contribution graph green! 🚀
