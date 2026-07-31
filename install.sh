#!/bin/bash
# SOVEREIGN NODE — One command install
# curl -sSL https://raw.githubusercontent.com/MMRINDIA/sovereign-node/main/install.sh | bash

echo "⚡ SOVEREIGN NODE INSTALLER"
echo "================================"

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "[!] Python3 not found. Installing..."
    sudo apt-get install -y python3 python3-pip 2>/dev/null || \
    brew install python3 2>/dev/null || \
    echo "[!] Install Python from python.org"
    exit 1
fi

# Check Ollama
if ! command -v ollama &> /dev/null; then
    echo "[*] Installing Ollama..."
    curl -fsSL https://ollama.com/install.sh | sh
fi

# Download project
echo "[*] Downloading Sovereign Node..."
git clone https://github.com/MMRINDIA/sovereign-node.git 2>/dev/null || \
curl -L https://github.com/MMRINDIA/sovereign-node/archive/main.zip -o sovereign-node.zip && \
unzip -q sovereign-node.zip && mv sovereign-node-main sovereign-node

cd sovereign-node

# Install Python packages
echo "[*] Installing packages..."
pip3 install -r requirements.txt -q

# Start Ollama
echo "[*] Starting AI model..."
ollama serve &>/dev/null &
sleep 3
ollama pull phi3:mini

echo ""
echo "================================"
echo "✅ SOVEREIGN NODE READY"
echo "================================"
echo ""
echo "Run it:  python3 sovereign_node.py"
echo "Open:    http://localhost:8899"
echo ""
echo "To join the network — add your GITHUB_TOKEN:"
echo "export GITHUB_TOKEN=your_token_here"
echo "python3 sovereign_node.py"
echo ""
