#!/usr/bin/env python3
"""
Git Green Tile Automation
=========================
Automatically commits and pushes changes to keep your GitHub contributions green!
Runs every hour when your laptop is on.
"""

import os
import subprocess
import glob
import json
import logging
from datetime import datetime
from pathlib import Path
import time
import psutil

# Configuration
CONFIG = {
    "search_paths": [
        str(Path.home()),  # Home directory
        "/Users",  # macOS users directory  
        "/home",   # Linux users directory
        r"C:\Users",  # Windows users directory (raw string)
        str(Path.home() / "Documents"),
        str(Path.home() / "Desktop"),
        str(Path.home() / "Projects"),
        str(Path.home() / "Code"),
        str(Path.home() / "Development"),
        str(Path.home() / "workspace"),
    ],
    "excluded_paths": [
        "node_modules", ".venv", "venv", "__pycache__", 
        ".git", "dist", "build", "target", ".cache"
    ],
    "commit_messages": [
        "🚀 Auto-commit: Work in progress",
        "📝 Auto-commit: Code updates", 
        "✨ Auto-commit: Feature development",
        "🔧 Auto-commit: Configuration changes",
        "🐛 Auto-commit: Bug fixes and improvements",
        "📚 Auto-commit: Documentation updates",
        "🎨 Auto-commit: Code formatting and cleanup",
        "⚡ Auto-commit: Performance improvements",
        "🔄 Auto-commit: Refactoring code",
        "💾 Auto-commit: Saving progress"
    ],
    "log_file": str(Path.home() / "git_automation.log"),
    "max_search_depth": 3,
    "vscode_check": True
}

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(CONFIG["log_file"]),
        logging.StreamHandler()
    ]
)

class GitAutomation:
    def __init__(self):
        self.git_repos = []
        self.processed_repos = []

    def is_vscode_running(self):
        """Check if VS Code is running"""
        if not CONFIG["vscode_check"]:
            return True

        for proc in psutil.process_iter(['name']):
            try:
                if 'code' in proc.info['name'].lower() or 'vscode' in proc.info['name'].lower():
                    return True
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return False

    def find_git_repositories(self):
        """Find all Git repositories on the system"""
        logging.info("🔍 Scanning for Git repositories...")
        git_repos = []

        for search_path in CONFIG["search_paths"]:
            if not os.path.exists(search_path):
                continue

            logging.info(f"Searching in: {search_path}")

            # Use find command for faster searching on Unix systems
            if os.name != 'nt':  # Unix/Linux/macOS
                try:
                    cmd = f'find "{search_path}" -maxdepth {CONFIG["max_search_depth"]} -type d -name ".git" 2>/dev/null'
                    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

                    for git_dir in result.stdout.strip().split('\n'):
                        if git_dir and os.path.exists(git_dir):
                            repo_path = os.path.dirname(git_dir)
                            if self.is_valid_repo(repo_path):
                                git_repos.append(repo_path)
                except Exception as e:
                    logging.warning(f"Error searching {search_path}: {e}")
            else:  # Windows
                try:
                    for root, dirs, files in os.walk(search_path):
                        # Skip excluded directories
                        dirs[:] = [d for d in dirs if not any(ex in d for ex in CONFIG["excluded_paths"])]

                        if '.git' in dirs:
                            if self.is_valid_repo(root):
                                git_repos.append(root)

                        # Limit search depth
                        if root.count(os.sep) - search_path.count(os.sep) >= CONFIG["max_search_depth"]:
                            dirs.clear()

                except Exception as e:
                    logging.warning(f"Error searching {search_path}: {e}")

        self.git_repos = list(set(git_repos))  # Remove duplicates
        logging.info(f"📊 Found {len(self.git_repos)} Git repositories")

        for repo in self.git_repos:
            logging.info(f"  • {repo}")

        return self.git_repos

    def is_valid_repo(self, repo_path):
        """Check if the repository is valid and not in excluded paths"""
        try:
            # Check if it's a valid git repo
            result = subprocess.run(
                ['git', 'rev-parse', '--git-dir'], 
                cwd=repo_path, 
                capture_output=True, 
                text=True
            )

            if result.returncode != 0:
                return False

            # Check if path contains excluded directories
            path_parts = Path(repo_path).parts
            for excluded in CONFIG["excluded_paths"]:
                if excluded in path_parts:
                    return False

            return True

        except Exception:
            return False

    def get_repo_status(self, repo_path):
        """Get the status of a Git repository"""
        try:
            # Check if there are unstaged changes
            result = subprocess.run(
                ['git', 'status', '--porcelain'],
                cwd=repo_path,
                capture_output=True,
                text=True
            )

            if result.returncode != 0:
                return None

            status_lines = result.stdout.strip().split('\n')
            has_changes = any(line.strip() for line in status_lines)

            # Check if there are unpushed commits
            try:
                subprocess.run(
                    ['git', 'fetch', '--dry-run'],
                    cwd=repo_path,
                    capture_output=True,
                    timeout=30
                )

                result = subprocess.run(
                    ['git', 'status', '--branch', '--porcelain=v1'],
                    cwd=repo_path,
                    capture_output=True,
                    text=True
                )

                ahead_commits = 0
                if result.stdout:
                    for line in result.stdout.split('\n'):
                        if 'ahead' in line:
                            try:
                                ahead_commits = int(line.split('ahead ')[1].split(',')[0].split(']')[0])
                            except:
                                pass

            except subprocess.TimeoutExpired:
                ahead_commits = 0
                logging.warning(f"Fetch timeout for {repo_path}")

            return {
                'has_changes': has_changes,
                'ahead_commits': ahead_commits,
                'status_output': result.stdout
            }

        except Exception as e:
            logging.error(f"Error getting status for {repo_path}: {e}")
            return None

    def commit_and_push(self, repo_path):
        """Commit and push changes in a repository"""
        try:
            repo_name = os.path.basename(repo_path)
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")

            # Add all changes
            subprocess.run(['git', 'add', '.'], cwd=repo_path, check=True)

            # Create commit message
            import random
            commit_msg = f"{random.choice(CONFIG['commit_messages'])} - {timestamp}"

            # Commit changes
            result = subprocess.run(
                ['git', 'commit', '-m', commit_msg],
                cwd=repo_path,
                capture_output=True,
                text=True
            )

            if result.returncode != 0:
                if "nothing to commit" in result.stdout:
                    logging.info(f"  ℹ️  No changes to commit in {repo_name}")
                    return False
                else:
                    logging.error(f"  ❌ Commit failed for {repo_name}: {result.stderr}")
                    return False

            logging.info(f"  ✅ Committed changes in {repo_name}")

            # Push changes
            try:
                push_result = subprocess.run(
                    ['git', 'push'],
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                    timeout=60
                )

                if push_result.returncode == 0:
                    logging.info(f"  🚀 Pushed {repo_name} to remote")
                    return True
                else:
                    logging.warning(f"  ⚠️  Push failed for {repo_name}: {push_result.stderr}")
                    return False

            except subprocess.TimeoutExpired:
                logging.warning(f"  ⏰ Push timeout for {repo_name}")
                return False

        except Exception as e:
            logging.error(f"  ❌ Error in commit_and_push for {repo_path}: {e}")
            return False

    def process_repositories(self):
        """Process all repositories - commit and push if needed"""
        if not self.is_vscode_running():
            logging.info("🔍 VS Code not running, skipping automation")
            return

        logging.info("🔄 Processing repositories...")
        processed_count = 0
        committed_count = 0

        for repo_path in self.git_repos:
            try:
                repo_name = os.path.basename(repo_path)
                logging.info(f"📂 Checking {repo_name} ({repo_path})")

                status = self.get_repo_status(repo_path)
                if not status:
                    logging.warning(f"  ⚠️  Could not get status for {repo_name}")
                    continue

                processed_count += 1

                if status['has_changes'] or status['ahead_commits'] > 0:
                    logging.info(f"  📝 Found changes in {repo_name} (changes: {status['has_changes']}, ahead: {status['ahead_commits']})")

                    if self.commit_and_push(repo_path):
                        committed_count += 1
                        self.processed_repos.append({
                            'repo': repo_name,
                            'path': repo_path,
                            'timestamp': datetime.now().isoformat(),
                            'action': 'committed_and_pushed'
                        })
                else:
                    logging.info(f"  ✨ {repo_name} is up to date")

            except Exception as e:
                logging.error(f"❌ Error processing {repo_path}: {e}")

        logging.info(f"📊 Processed {processed_count} repositories, committed {committed_count}")

        # Keep your streak alive with a daily commit
        self.ensure_daily_commit()

    def ensure_daily_commit(self):
        """Ensure at least one commit today for the green tile"""
        today = datetime.now().strftime("%Y-%m-%d")

        # Check if we already made a commit today
        if any(repo.get('timestamp', '').startswith(today) for repo in self.processed_repos):
            return

        # Find a repository to make a dummy commit
        for repo_path in self.git_repos:
            try:
                dummy_file = os.path.join(repo_path, '.git_automation_log')

                # Create or update automation log file
                with open(dummy_file, 'a') as f:
                    f.write(f"Git automation run: {datetime.now().isoformat()}\n")

                # Add gitignore entry if needed
                gitignore_path = os.path.join(repo_path, '.gitignore')
                if os.path.exists(gitignore_path):
                    with open(gitignore_path, 'r') as f:
                        content = f.read()
                        if '.git_automation_log' not in content:
                            with open(gitignore_path, 'a') as f:
                                f.write('\n.git_automation_log\n')

                # Commit the log file
                subprocess.run(['git', 'add', '.git_automation_log'], cwd=repo_path)
                commit_msg = f"🤖 Daily automation run - {today}"

                result = subprocess.run(
                    ['git', 'commit', '-m', commit_msg],
                    cwd=repo_path,
                    capture_output=True
                )

                if result.returncode == 0:
                    subprocess.run(['git', 'push'], cwd=repo_path, timeout=60)
                    logging.info(f"🎯 Made daily commit in {os.path.basename(repo_path)}")
                    break

            except Exception as e:
                continue

    def run(self):
        """Main execution function"""
        logging.info("🚀 Starting Git Automation")
        logging.info(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        try:
            self.find_git_repositories()

            if not self.git_repos:
                logging.warning("⚠️  No Git repositories found")
                return

            self.process_repositories()
            logging.info("✅ Git automation completed successfully")

        except KeyboardInterrupt:
            logging.info("⏹️  Git automation stopped by user")
        except Exception as e:
            logging.error(f"❌ Unexpected error: {e}")

def main():
    automation = GitAutomation()
    automation.run()

if __name__ == "__main__":
    main()
