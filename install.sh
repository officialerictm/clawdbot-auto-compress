#!/bin/bash
# Auto-compress context skill installer

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLAWDBOT_CONFIG="$HOME/.clawdbot/clawdbot.json"

echo "🗜️ Installing Auto-Compress Context Skill"
echo "========================================"

# Make scripts executable
chmod +x "$SKILL_DIR/context-monitor.js"
chmod +x "$SKILL_DIR/compress-session.py"

# Check if Clawdbot config exists
if [ ! -f "$CLAWDBOT_CONFIG" ]; then
    echo "⚠️  Clawdbot config not found at $CLAWDBOT_CONFIG"
    echo "Please ensure Clawdbot is properly installed"
    exit 1
fi

# Create backup of config
cp "$CLAWDBOT_CONFIG" "$CLAWDBOT_CONFIG.backup.$(date +%s)"
echo "✅ Created config backup"

# Add hook to Clawdbot config
echo "📝 Adding hook to Clawdbot configuration..."

# Check if hook already exists
if grep -q "auto-compress/context-monitor.js" "$CLAWDBOT_CONFIG"; then
    echo "✅ Hook already installed"
else
    # Use Python to safely modify JSON
    python3 - <<EOF
import json
import sys

config_path = "$CLAWDBOT_CONFIG"
hook_path = "$SKILL_DIR/context-monitor.js"

try:
    with open(config_path, 'r') as f:
        config = json.load(f)
    
    # Ensure the hooks structure exists (using hooks.internal, which is the proper location)
    if 'hooks' not in config:
        config['hooks'] = {}
    if 'internal' not in config['hooks']:
        config['hooks']['internal'] = {}
    if 'enabled' not in config['hooks']['internal']:
        config['hooks']['internal']['enabled'] = True
    if 'entries' not in config['hooks']['internal']:
        config['hooks']['internal']['entries'] = {}
    
    # Add our hook as an entry
    config['hooks']['internal']['entries']['auto-compress'] = {
        'enabled': True,
        'env': {
            'MODULE_PATH': hook_path
        }
    }
    
    # Write back
    with open(config_path, 'w') as f:
        json.dump(config, f, indent=2)
    
    print("✅ Successfully added hook to configuration")
except Exception as e:
    print(f"❌ Error updating config: {e}")
    sys.exit(1)
EOF
fi

# Create shell commands
echo "📝 Creating convenience commands..."

cat > "$HOME/.local/bin/compress-status" <<'EOF'
#!/bin/bash
node "$SKILL_DIR/context-monitor.js" status
EOF

cat > "$HOME/.local/bin/compress-now" <<'EOF'
#!/bin/bash
node "$SKILL_DIR/context-monitor.js" compress-now
EOF

chmod +x "$HOME/.local/bin/compress-status"
chmod +x "$HOME/.local/bin/compress-now"

echo ""
echo "✅ Installation complete!"
echo ""
echo "Available commands:"
echo "  compress-status  - Show compression statistics"
echo "  compress-now     - Force compression immediately"
echo ""
echo "The skill will automatically monitor your context usage and"
echo "compress at 80% capacity. You'll see warnings at 70%."
echo ""
echo "⚠️  NOTE: Restart Clawdbot for the hook to take effect:"
echo "  clawdbot gateway restart"