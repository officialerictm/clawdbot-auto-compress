#!/bin/bash
# Test the compression functionality

echo "🧪 Testing Auto-Compress Functionality"
echo "====================================="
echo ""

# Test Python compression script
echo "1. Testing compression algorithm..."
python3 compress-session.py --dry-run --preserve-recent 10

echo ""
echo "2. Testing context monitor..."
node context-monitor.js status

echo ""
echo "✅ Tests complete!"