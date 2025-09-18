#!/usr/bin/env python3
"""
Complete Git Sync Automation - Enhanced with Secret Protection
=============================================================
Fully automated Git workflow with advanced .env and secret protection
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

    return {
        "search_paths": [str(Path.home() / "Documents" / "projects")],
        "excluded_repositories": [],
        "included_repositories": [],
        "repository_patterns_to_exclude": ["**/themes/**"],
        "repository_patterns_to_include": ["**/projects/**"],
        "excluded_paths": ["node_modules", ".venv", "venv", "__pycache__", ".git"],
        "commit_messages": [
            "🚀 Auto-commit: Work in progress",
            "📝 Auto-commit: Code updates",
            "✨ Auto-commit: Feature development",
            "🔧 Auto-commit: Configuration changes",
            "🐛 Auto-commit: Bug fixes and improvements"
        ],
        "check_vscode": True,
        "timeout_seconds": 60,
        "max_file_size_mb": 150,
        "max_search_depth": 3,
        "auto_setup_gitignore": True,
        "auto_push_ahead_commits": True,
        "auto_setup_remote": True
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

class CompleteGitSync:
    def __init__(self):
        self.git_repos = []
        self.processed_repos = []
        self.skipped_repos = []

        # PRIORITY: Secret and Environment Protection (FIRST!)
                # PRIORITY: Secret and Environment Protection (FIRST!)
        self.priority_gitignore_patterns = [
            "# 🔐 SECRETS AND ENVIRONMENT VARIABLES (HIGH PRIORITY)",
            ".env",
            ".env.local", 
            ".env.development",
            ".env.production",
            ".env.test",
            "*.env",
            "",
            "# 🔑 API Keys and Secrets",
            "config/secrets.json",
            "credentials.json",
            "*.key",
            "*.pem",
            "*.p12",
            "*.pfx",
            ".secrets/",
            "secrets/",
            "",
            "# 🛡️ Security Files",
            "*.cert",
            "*.crt",
            "certificate.*",
            "private_key*",
            "*.rsa",
            "*.ssh",
            "",
        ]

        # Common .gitignore patterns (AFTER secrets)
        self.gitignore_patterns = [
            "# Dependencies",
            "node_modules/",
            "npm-debug.log*",
            "yarn-debug.log*",
            "yarn-error.log*",
            "",
            "# Python",
            "__pycache__/",
            "*.py[cod]",
            "*$py.class",
            ".venv/",
            "venv/",
            "",
            "# IDE",
            ".vscode/",
            ".idea/",
            "*.swp",
            "*.swo",
            "*~",
            "",
            "# OS",
            ".DS_Store",
            ".DS_Store?",
            "._*",
            ".Spotlight-V100",
            ".Trashes",
            "ehthumbs.db",
            "Thumbs.db",
            "",
            "# Build outputs",
            "dist/",
            "build/",
            "target/",
            "*.log",
            "",
            "# Automation",
            ".git_automation_log"
        ]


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
            max_size = CONFIG.get("max_file_size_mb", 150) * 1024 * 1024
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
            pass

        return False

    def setup_gitignore_with_env_protection(self, repo_path):
        """Enhanced .gitignore with priority secret/environment protection"""
        if not CONFIG.get("auto_setup_gitignore", True):
            return

        gitignore_path = os.path.join(repo_path, '.gitignore')

        try:
            # Read existing .gitignore if it exists
            existing_patterns = []
            if os.path.exists(gitignore_path):
                with open(gitignore_path, 'r') as f:
                    existing_patterns = [line.strip() for line in f.readlines()]

            # Check if we need to add priority patterns (secrets/env files)
            priority_needed = []
            for pattern in self.priority_gitignore_patterns:
                if pattern not in existing_patterns:
                    priority_needed.append(pattern)

            # Check if we need to add common patterns
            common_needed = []
            for pattern in self.gitignore_patterns:
                if pattern not in existing_patterns:
                    common_needed.append(pattern)

            # Create new .gitignore or append to existing
            if not os.path.exists(gitignore_path):
                # Create new .gitignore with priority patterns first
                with open(gitignore_path, 'w') as f:
                    f.write('\n'.join(self.priority_gitignore_patterns))
                    f.write('\n\n')
                    f.write('\n'.join(self.gitignore_patterns))
                    f.write('\n')

                secret_count = len([p for p in self.priority_gitignore_patterns if p.strip() and not p.startswith('#')])
                common_count = len([p for p in self.gitignore_patterns if p.strip() and not p.startswith('#')])
                logging.info(f"  🔐 Created .gitignore with {secret_count} secret protections + {common_count} common patterns")

            else:
                # Append missing patterns (priority first, then common)
                additions_made = False

                if priority_needed:
                    with open(gitignore_path, 'a') as f:
                        f.write('\n')
                        f.write('\n'.join(priority_needed))
                        f.write('\n')

                    secret_count = len([p for p in priority_needed if p.strip() and not p.startswith('#')])
                    logging.info(f"  🔐 Added {secret_count} secret protections to .gitignore")
                    additions_made = True

                if common_needed:
                    with open(gitignore_path, 'a') as f:
                        f.write('\n')
                        f.write('\n'.join(common_needed))
                        f.write('\n')

                    common_count = len([p for p in common_needed if p.strip() and not p.startswith('#')])
                    logging.info(f"  📝 Added {common_count} common patterns to .gitignore")
                    additions_made = True

                if not additions_made:
                    logging.info(f"  ✅ .gitignore already has all protections")

        except Exception as e:
            logging.warning(f"  ⚠️  Could not update .gitignore: {e}")

    def detect_default_branch(self, repo_path):
        """Detect the default branch (main/master)"""
        try:
            # Try to get current branch
            result = subprocess.run(
                ['git', 'branch', '--show-current'],
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0 and result.stdout.strip():
                return result.stdout.strip()

            # Fallback: check remote default branch
            result = subprocess.run(
                ['git', 'symbolic-ref', 'refs/remotes/origin/HEAD'],
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0:
                return result.stdout.strip().split('/')[-1]

            # Final fallback
            return 'main'

        except subprocess.TimeoutExpired:
            return 'main'
        except Exception:
            return 'main'

    def setup_remote_if_needed(self, repo_path):
        """Setup remote origin if not configured"""
        if not CONFIG.get("auto_setup_remote", True):
            return True

        try:
            # Check if remote exists
            result = subprocess.run(
                ['git', 'remote', 'get-url', 'origin'],
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0:
                return True  # Remote exists

            # Remote doesn't exist - this is fine, just log it
            repo_name = os.path.basename(repo_path)
            logging.info(f"  ℹ️  No remote configured for {repo_name} (manual setup needed)")
            return False

        except subprocess.TimeoutExpired:
            return False
        except Exception:
            return False

    def push_ahead_commits(self, repo_path):
        """Push any existing ahead commits"""
        if not CONFIG.get("auto_push_ahead_commits", True):
            return True

        try:
            repo_name = os.path.basename(repo_path)
            timeout = CONFIG.get("timeout_seconds", 60)

            # Check if we have ahead commits
            result = subprocess.run(
                ['git', 'rev-list', '--count', 'HEAD', '--not', '--remotes'],
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0 and result.stdout.strip().isdigit():
                ahead_count = int(result.stdout.strip())

                if ahead_count > 0:
                    logging.info(f"  ⬆️  Found {ahead_count} unpushed commits in {repo_name}")

                    # Get default branch
                    branch = self.detect_default_branch(repo_path)

                    # Push to origin
                    push_result = subprocess.run(
                        ['git', 'push', 'origin', branch],
                        cwd=repo_path,
                        capture_output=True,
                        text=True,
                        timeout=timeout
                    )

                    if push_result.returncode == 0:
                        logging.info(f"  🚀 Pushed {ahead_count} commits to origin/{branch}")
                        return True
                    else:
                        logging.warning(f"  ⚠️  Failed to push ahead commits: {push_result.stderr}")
                        return False

            return True  # No ahead commits

        except subprocess.TimeoutExpired:
            logging.warning(f"  ⏰ Push timeout for {repo_path}")
            return False
        except Exception as e:
            logging.warning(f"  ⚠️  Error pushing ahead commits: {e}")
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
            timeout = CONFIG.get("timeout_seconds", 60)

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

            return {
                'has_changes': has_changes,
                'status_output': result.stdout
            }

        except subprocess.TimeoutExpired:
            logging.warning(f"Status check timeout for {repo_path}")
            return None
        except Exception as e:
            logging.error(f"Error getting status for {repo_path}: {e}")
            return None

    def complete_git_sync(self, repo_path):
        """Complete git sync: add → commit → push with enhanced secret protection"""
        try:
            repo_name = os.path.basename(repo_path)
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
            timeout = CONFIG.get("timeout_seconds", 60)

            # 1. PRIORITY: Setup .gitignore with secret protection FIRST
            self.setup_gitignore_with_env_protection(repo_path)

            # 2. Setup remote if needed
            has_remote = self.setup_remote_if_needed(repo_path)

            # 3. Push any existing ahead commits first
            if has_remote:
                self.push_ahead_commits(repo_path)

            # 4. Add all changes (now respecting enhanced .gitignore)
            result = subprocess.run(
                ['git', 'add', '.'], 
                cwd=repo_path, 
                capture_output=True,
                timeout=timeout
            )

            if result.returncode != 0:
                logging.error(f"  ❌ Failed to add files in {repo_name}")
                return False

            # 5. Check if there's anything to commit
            status_result = subprocess.run(
                ['git', 'status', '--porcelain', '--staged'],
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=10
            )

            if not status_result.stdout.strip():
                logging.info(f"  ℹ️  No changes to commit in {repo_name}")
                return True  # This is success, just nothing to do

            # 6. Create commit message
            import random
            commit_msg = f"{random.choice(CONFIG['commit_messages'])} - {timestamp}"

            # 7. Commit changes
            result = subprocess.run(
                ['git', 'commit', '-m', commit_msg],
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=timeout
            )

            if result.returncode != 0:
                logging.error(f"  ❌ Commit failed for {repo_name}: {result.stderr}")
                return False

            logging.info(f"  ✅ Committed changes in {repo_name}")

            # 8. Push changes (if remote configured)
            if has_remote:
                try:
                    branch = self.detect_default_branch(repo_path)

                    push_result = subprocess.run(
                        ['git', 'push', 'origin', branch],
                        cwd=repo_path,
                        capture_output=True,
                        text=True,
                        timeout=timeout
                    )

                    if push_result.returncode == 0:
                        logging.info(f"  🚀 Pushed {repo_name} to origin/{branch}")
                        return True
                    else:
                        logging.warning(f"  ⚠️  Push failed for {repo_name}: {push_result.stderr}")
                        return False

                except subprocess.TimeoutExpired:
                    logging.warning(f"  ⏰ Push timeout for {repo_name}")
                    return False
            else:
                logging.info(f"  📝 Committed {repo_name} (no remote to push)")
                return True

        except subprocess.TimeoutExpired:
            logging.warning(f"  ⏰ Operation timeout for {repo_path}")
            return False
        except Exception as e:
            logging.error(f"  ❌ Error in complete_git_sync for {repo_path}: {e}")
            return False

    def process_repositories(self):
        """Process all repositories with complete sync"""
        if not self.is_vscode_running():
            logging.info("🔍 VS Code not running, skipping automation")
            return

        logging.info("🔄 Processing repositories with complete sync...")
        processed_count = 0
        committed_count = 0

        for repo_path in self.git_repos:
            try:
                repo_name = os.path.basename(repo_path)
                logging.info(f"📂 Syncing {repo_name} ({repo_path})")

                status = self.get_repo_status(repo_path)
                if not status:
                    logging.warning(f"  ⚠️  Could not get status for {repo_name}")
                    continue

                processed_count += 1

                # Always run complete sync (handles ahead commits + new changes)
                if self.complete_git_sync(repo_path):
                    committed_count += 1
                    self.processed_repos.append({
                        'repo': repo_name,
                        'path': repo_path,
                        'timestamp': datetime.now().isoformat(),
                        'action': 'complete_sync'
                    })

            except Exception as e:
                logging.error(f"❌ Error processing {repo_path}: {e}")

        logging.info(f"📊 Processed {processed_count} repositories, synced {committed_count}")

    def run(self):
        """Main execution function"""
        logging.info("🚀 Starting Complete Git Sync Automation with Enhanced Secret Protection")
        logging.info(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        try:
            self.find_git_repositories()

            if not self.git_repos:
                logging.warning("⚠️  No Git repositories found to process")
                return

            self.process_repositories()
            logging.info("✅ Complete git sync automation completed successfully")

        except KeyboardInterrupt:
            logging.info("⏹️  Git automation stopped by user")
        except Exception as e:
            logging.error(f"❌ Unexpected error: {e}")

def main():
    automation = CompleteGitSync()
    automation.run()

if __name__ == "__main__":
    main()
