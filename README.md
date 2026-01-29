# Clawdbot Auto-Compress

> Claude.ai-style automatic conversation compression for Clawdbot

## Overview

This skill automatically compresses your Clawdbot conversation when approaching token limits, allowing conversations to continue indefinitely without manual resets. It monitors context usage and intelligently compresses at 80% capacity while preserving important information.

## What's New in v1.1

- **Fixed context monitoring** - Correctly interprets session usage data
- **Proper integration** - Uses hooks.internal for more reliable operation
- **Improved installation** - Automatically configures hooks in the correct location
- **Accurate status reporting** - Fixed percentage calculation and reporting

## Features

- **Automatic monitoring** - Tracks context usage in real-time
- **Smart compression** - Preserves recent messages and important content
- **Configurable thresholds** - Default: compress at 80%, warn at 70%
- **Manual controls** - Force compression anytime with `compress-now`
- **Compression stats** - Track savings with `compress-status`

## How It Works

1. Monitors context token usage
2. At 80% threshold (configurable), automatically triggers compression
3. Analyzes conversation history to identify:
   - Recent messages (preserved)
   - Important operations (preserved)
   - Tool outputs (compressed)
   - Repetitive content (removed)
4. Creates intelligent summaries of older content
5. Seamlessly continues conversation with ~75% reduction

## Installation

1. Clone this repository:
```bash
git clone https://github.com/officialerictm/clawdbot-auto-compress
cd clawdbot-auto-compress
```

2. Run the installer:
```bash
chmod +x install.sh
./install.sh
```

3. Set up monitoring (choose one):

### Option A: Manual Commands
```bash
compress-status  # Check current usage
compress-now     # Force compression
```

### Option B: Cron Monitoring
Add to your crontab:
```bash
* * * * * /path/to/clawdbot-auto-compress/monitor-cron.sh
```

### Option C: Heartbeat Integration  
Add to your Clawdbot HEARTBEAT.md:
```
Check context usage: If above 80%, run compress-now
```

## Configuration

Edit `config.json` to customize:

```json
{
  "threshold": 0.8,              // Compress at 80%
  "warningThreshold": 0.7,       // Warn at 70%
  "preserveRecent": 20,          // Keep last 20 messages
  "compressTools": true,         // Compress tool outputs
  "notifyUser": true,            // Show compression messages
  "minTimeBetweenCompressions": 300000  // 5 minutes
}
```

## Compression Algorithm

The intelligent compression:
- **Always preserves**: User messages, recent activity, errors, important results
- **Compresses**: Long tool outputs, repetitive content, old conversations
- **Summarizes**: Groups of related messages into concise summaries
- **Archives**: Full history remains in session transcripts

## Example Output

When compression triggers:
```
🗜️ Hold on, I need to compress our conversation to continue...
[Compressing 160k → 40k tokens]
✅ Compression complete! We can continue our conversation.
```

## Testing

Test the compression algorithm without triggering:
```bash
python3 compress-session.py --dry-run --preserve-recent 10
```

## Requirements

- Clawdbot 2026.1.24+
- Python 3.8+
- Node.js 18+
- jq (for cron monitoring)

## Automatic Operation

This skill now uses Clawdbot's hooks.internal system for fully automatic operation - no manual triggering or cron jobs needed. It properly monitors context usage after each message and triggers compression when needed.

## Contributing

Issues and PRs welcome! Key areas for contribution:
- Additional compression strategies
- Language-specific optimizations
- Integration improvements

## License

MIT License - See LICENSE file

## Credits

Built by Eric Martin (@officialerictm) to enable indefinite Clawdbot conversations.

Inspired by Claude.ai's automatic compression feature.