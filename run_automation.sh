#!/bin/bash
# Simple runner script for Git automation

echo "🚀 Starting Git Automation..."
echo "================================"

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 not found. Please install Python."
    exit 1
fi

# Check if psutil is installed
python3 -c "import psutil" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "📦 Installing psutil..."
    pip3 install psutil
fi

# Run the automation
python3 git_automation.py

echo "✅ Git automation completed!"
