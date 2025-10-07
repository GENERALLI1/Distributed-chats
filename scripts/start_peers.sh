#!/bin/bash

# Start chat client - Linux/macOS version

echo "Starting Distributed Chat Client..."
echo "=========================================="

# Change to project root directory
cd "$(dirname "$0")/.."

# Start the client
python -m src.clients.client

echo "Client stopped."