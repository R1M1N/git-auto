#!/usr/bin/env python3
"""
Git Green Tile Automation - Enhanced Version
===========================================
Automatically commits and pushes changes with advanced filtering and timeout handling.
"""

import os
import subprocess
import json
import logging
import fnmatch
from datetime import datetime
from pathlib import Path
import time
import psutil

# Load configuration
def load_config():
    config_file = 'git_automation_config_enhanced.json'
    if os.path.exists(config_file):
        with open(config_file, 'r') as f:
            return json.load(f)

    # Default config if file doesn't exist
    return {
        "search_paths": [str(Path.home() / "Documents" / "projects")],
        "excluded_repositories": [],
        "included_repositories": [],
        "repository_patterns_to_exclude": ["**/themes/**", "**/.oh-my-zsh/**"],
        "repository_patterns_to_include": ["**/projects/**"],
        "excluded_paths": ["node_modules", ".venv", "venv", "__pycache__", ".git"],
        "commit_messages": ["🚀 Auto-commit: Work in progress"],
        "check_vscode": True,
        "timeout_seconds": 30,
        "max_file_size_mb": 50,
        "max_search_depth": 3
    }

CONFIG = load_config()

# Expand home directory paths
CONFIG["search_paths"] = [os.path.expanduser(path) for path in CONFIG["search_paths"]]
CONFIG["excluded_repositories"] = [os.path.expanduser(path) for path in CONFIG["excluded_repositories"]]
CONFIG["included_repositories"] = [os.path.expanduser(path) for path in CONFIG["included_repositories"]]

# Setup logging
log_file = os.path.expanduser("~/git_automation.log")
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)

class GitAutomationEnhanced:
    def __init__(self):
        self.git_repos = []
        self.processed_repos = []
        self.skipped_repos = []

    def is_vscode_running(self):
        """Check if VS Code is running"""
        if not CONFIG.get("check_vscode", True):
            return True

        for proc in psutil.process_iter(['name']):
            try:
                if 'code' in proc.info['name'].lower() or 'vscode' in proc.info['name'].lower():
                    return True
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return False

    def should_exclude_repo(self, repo_path):
        """Check if repository should be excluded based on various filters"""

        # 1. Check explicit exclusion list
        if repo_path in CONFIG.get("excluded_repositories", []):
            logging.info(f"  🚫 Excluded by explicit list: {repo_path}")
            return True

        # 2. If included_repositories is specified, only process those
        included_repos = CONFIG.get("included_repositories", [])
        if included_repos and repo_path not in included_repos:
            logging.info(f"  ⚪ Not in included list: {repo_path}")
            return True

        # 3. Check exclusion patterns
        for pattern in CONFIG.get("repository_patterns_to_exclude", []):
            if fnmatch.fnmatch(repo_path, pattern):
                logging.info(f"  🚫 Excluded by pattern '{pattern}': {repo_path}")
                return True

        # 4. Check inclusion patterns (if specified, repo must match at least one)
        inclusion_patterns = CONFIG.get("repository_patterns_to_include", [])
        if inclusion_patterns:
            matches_include = False
            for pattern in inclusion_patterns:
                if fnmatch.fnmatch(repo_path, pattern):
                    matches_include = True
                    break

            if not matches_include:
                logging.info(f"  ⚪ Doesn't match any inclusion pattern: {repo_path}")
                return True

        # 5. Check repository size
        try:
            max_size = CONFIG.get("max_file_size_mb", 50) * 1024 * 1024  # Convert to bytes
            total_size = sum(
                os.path.getsize(os.path.join(dirpath, filename))
                for dirpath, dirnames, filenames in os.walk(repo_path)
                for filename in filenames
            )

            if total_size > max_size:
                size_mb = total_size / (1024 * 1024)
                logging.info(f"  📁 Repository too large ({size_mb:.1f}MB): {repo_path}")
                return True

        except (OSError, PermissionError):
            # Skip size check if we can't access files
            pass

        return False

    def find_git_repositories(self):
        """Find all Git repositories with enhanced filtering"""
        logging.info("🔍 Scanning for Git repositories...")
        git_repos = []

        for search_path in CONFIG["search_paths"]:
            if not os.path.exists(search_path):
                logging.warning(f"Search path does not exist: {search_path}")
                continue

            logging.info(f"Searching in: {search_path}")

            # Use find command for faster searching on Unix systems
            if os.name != 'nt':  # Unix/Linux/macOS
                try:
                    max_depth = CONFIG.get("max_search_depth", 3)
                    cmd = f'find "{search_path}" -maxdepth {max_depth} -type d -name ".git" 2>/dev/null'
                    result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60)

                    for git_dir in result.stdout.strip().split('\n'):
                        if git_dir and os.path.exists(git_dir):
                            repo_path = os.path.dirname(git_dir)
                            if self.is_valid_repo(repo_path) and not self.should_exclude_repo(repo_path):
                                git_repos.append(repo_path)
                            else:
                                self.skipped_repos.append(repo_path)

                except subprocess.TimeoutExpired:
                    logging.warning(f"Search timeout for {search_path}")
                except Exception as e:
                    logging.warning(f"Error searching {search_path}: {e}")

        self.git_repos = list(set(git_repos))  # Remove duplicates

        logging.info(f"📊 Found {len(self.git_repos)} Git repositories to process")
        logging.info(f"🚫 Skipped {len(self.skipped_repos)} repositories")

        for repo in self.git_repos:
            logging.info(f"  ✅ Will process: {repo}")

        return self.git_repos

    def is_valid_repo(self, repo_path):
        """Check if the repository is valid and accessible"""
        try:
            result = subprocess.run(
                ['git', 'rev-parse', '--git-dir'], 
                cwd=repo_path, 
                capture_output=True, 
                text=True,
                timeout=10
            )
            return result.returncode == 0
        except (subprocess.TimeoutExpired, Exception):
            return False

    def get_repo_status(self, repo_path):
        """Get the status of a Git repository with timeout"""
        try:
            timeout = CONFIG.get("timeout_seconds", 30)

            # Check if there are unstaged changes
            result = subprocess.run(
                ['git', 'status', '--porcelain'],
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=timeout
            )

            if result.returncode != 0:
                return None

            status_lines = result.stdout.strip().split('\n')
            has_changes = any(line.strip() for line in status_lines)

            # Quick check for ahead commits
            ahead_commits = 0
            try:
                result = subprocess.run(
                    ['git', 'rev-list', '--count', 'HEAD', '--not', '--remotes'],
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                if result.returncode == 0 and result.stdout.strip().isdigit():
                    ahead_commits = int(result.stdout.strip())
            except (subprocess.TimeoutExpired, Exception):
                pass

            return {
                'has_changes': has_changes,
                'ahead_commits': ahead_commits,
                'status_output': result.stdout
            }

        except subprocess.TimeoutExpired:
            logging.warning(f"Status check timeout for {repo_path}")
            return None
        except Exception as e:
            logging.error(f"Error getting status for {repo_path}: {e}")
            return None

    def commit_and_push(self, repo_path):
        """Commit and push changes with timeout protection"""
        try:
            repo_name = os.path.basename(repo_path)
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
            timeout = CONFIG.get("timeout_seconds", 30)

            # Add all changes
            result = subprocess.run(
                ['git', 'add', '.'], 
                cwd=repo_path, 
                capture_output=True,
                timeout=timeout
            )

            if result.returncode != 0:
                logging.error(f"  ❌ Failed to add files in {repo_name}")
                return False

            # Create commit message
            import random
            commit_msg = f"{random.choice(CONFIG['commit_messages'])} - {timestamp}"

            # Commit changes
            result = subprocess.run(
                ['git', 'commit', '-m', commit_msg],
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=timeout
            )

            if result.returncode != 0:
                if "nothing to commit" in result.stdout:
                    logging.info(f"  ℹ️  No changes to commit in {repo_name}")
                    return False
                else:
                    logging.error(f"  ❌ Commit failed for {repo_name}: {result.stderr}")
                    return False

            logging.info(f"  ✅ Committed changes in {repo_name}")

            # Push changes with timeout
            try:
                push_result = subprocess.run(
                    ['git', 'push'],
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                    timeout=timeout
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

        except subprocess.TimeoutExpired:
            logging.warning(f"  ⏰ Operation timeout for {repo_path}")
            return False
        except Exception as e:
            logging.error(f"  ❌ Error in commit_and_push for {repo_path}: {e}")
            return False

    def process_repositories(self):
        """Process all repositories with timeout protection"""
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

    def run(self):
        """Main execution function"""
        logging.info("🚀 Starting Enhanced Git Automation")
        logging.info(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        try:
            self.find_git_repositories()

            if not self.git_repos:
                logging.warning("⚠️  No Git repositories found to process")
                return

            self.process_repositories()
            logging.info("✅ Git automation completed successfully")

        except KeyboardInterrupt:
            logging.info("⏹️  Git automation stopped by user")
        except Exception as e:
            logging.error(f"❌ Unexpected error: {e}")

def main():
    automation = GitAutomationEnhanced()
    automation.run()

if __name__ == "__main__":
    main()
