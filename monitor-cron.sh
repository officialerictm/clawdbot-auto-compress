#!/bin/bash
# Alternative monitoring approach using cron

# Get session status
STATUS=$(clawdbot session status --json 2>/dev/null)

if [ -z "$STATUS" ]; then
    exit 0
fi

# Extract context usage
CONTEXT_TOKENS=$(echo "$STATUS" | jq -r '.contextTokens // 0')
MAX_TOKENS=$(echo "$STATUS" | jq -r '.maxContextTokens // 200000')

# Calculate percentage
USAGE_PCT=$(( CONTEXT_TOKENS * 100 / MAX_TOKENS ))

# Load state
STATE_FILE="/home/ubuntu/clawd/skills/auto-compress/compression-state.json"
if [ -f "$STATE_FILE" ]; then
    LAST_COMPRESSION=$(jq -r '.lastCompression // 0' "$STATE_FILE")
else
    LAST_COMPRESSION=0
fi

# Check if compression needed (80% threshold)
if [ $USAGE_PCT -ge 80 ]; then
    # Check time since last compression (5 minutes = 300000ms)
    CURRENT_TIME=$(date +%s000)
    TIME_DIFF=$(( CURRENT_TIME - LAST_COMPRESSION ))
    
    if [ $TIME_DIFF -gt 300000 ]; then
        echo "🗜️ Triggering auto-compression at ${USAGE_PCT}% usage"
        
        # Send notification
        clawdbot send "🗜️ Hold on, I need to compress our conversation to continue... [${CONTEXT_TOKENS} / ${MAX_TOKENS} tokens]"
        
        # Run compression
        python3 /home/ubuntu/clawd/skills/auto-compress/compress-session.py --preserve-recent 20
        
        # Update state
        echo "{\"lastCompression\": $CURRENT_TIME, \"compressionCount\": 1}" > "$STATE_FILE"
        
        # Confirm completion
        clawdbot send "✅ Compression complete! We can continue our conversation."
    fi
elif [ $USAGE_PCT -ge 70 ]; then
    # Warning threshold
    echo "⚠️ Context usage at ${USAGE_PCT}%"
fi