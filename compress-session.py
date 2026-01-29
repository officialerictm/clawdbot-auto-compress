#!/usr/bin/env python3
"""
Intelligent session compression for Clawdbot conversations.
Compresses conversation history while preserving critical context.
"""

import json
import argparse
import subprocess
import sys
import re
from datetime import datetime, timedelta
from typing import List, Dict, Tuple

class SessionCompressor:
    def __init__(self, preserve_recent: int = 20):
        self.preserve_recent = preserve_recent
        self.important_patterns = [
            r'(?i)(error|exception|failed|critical)',
            r'(?i)(important|remember|note|todo)',
            r'(?i)(password|key|secret|credential)',
            r'(?i)(created|updated|deleted|changed)',
            r'(?i)(summary|conclusion|result)'
        ]
    
    def get_current_session(self) -> Dict:
        """Get the current session data."""
        try:
            result = subprocess.run(
                ['clawdbot', 'session', 'history', '--json', '--include-tools'],
                capture_output=True,
                text=True,
                check=True
            )
            return json.loads(result.stdout)
        except Exception as e:
            print(f"Error getting session history: {e}", file=sys.stderr)
            return None
    
    def classify_message(self, message: Dict) -> Tuple[str, int]:
        """Classify message importance and compressibility."""
        content = json.dumps(message.get('content', ''))
        
        # User messages are always important
        if message.get('role') == 'user':
            return 'preserve', 10
        
        # Recent messages
        timestamp = message.get('timestamp', 0)
        age_minutes = (datetime.now().timestamp() * 1000 - timestamp) / 60000
        if age_minutes < 30:  # Last 30 minutes
            return 'preserve', 8
        
        # Check for important patterns
        importance = 0
        for pattern in self.important_patterns:
            if re.search(pattern, content):
                importance += 2
        
        # Tool calls and results
        if 'toolCall' in content:
            tool_name = message.get('toolCall', {}).get('name', '')
            if tool_name in ['write', 'exec', 'gateway', 'cron']:
                return 'preserve', 7  # Important operations
            else:
                return 'compress', 3  # Can be compressed
        
        # Long outputs
        if len(content) > 5000:
            return 'compress', 1
        elif len(content) > 2000:
            return 'summarize', 2
        
        # Default
        return 'normal', 5 if importance > 0 else 3
    
    def compress_messages(self, messages: List[Dict]) -> List[Dict]:
        """Compress message history intelligently."""
        if not messages:
            return []
        
        # Always preserve the most recent messages
        recent_count = min(self.preserve_recent, len(messages))
        recent_messages = messages[-recent_count:]
        older_messages = messages[:-recent_count] if len(messages) > recent_count else []
        
        compressed = []
        
        # Group and compress older messages
        current_group = []
        current_topic = None
        
        for msg in older_messages:
            classification, importance = self.classify_message(msg)
            
            if classification == 'preserve' or importance >= 7:
                # Always keep important messages
                if current_group:
                    compressed.append(self._create_summary(current_group, current_topic))
                    current_group = []
                compressed.append(msg)
            elif classification == 'compress':
                # Skip very long tool outputs
                summary = self._create_tool_summary(msg)
                if summary:
                    compressed.append(summary)
            else:
                # Group related messages
                current_group.append(msg)
        
        # Handle remaining group
        if current_group:
            compressed.append(self._create_summary(current_group, "Previous conversation"))
        
        # Add recent messages
        compressed.extend(recent_messages)
        
        return compressed
    
    def _create_summary(self, messages: List[Dict], topic: str = None) -> Dict:
        """Create a summary message for a group of messages."""
        if not messages:
            return None
        
        summary_parts = []
        user_requests = []
        key_results = []
        
        for msg in messages:
            if msg.get('role') == 'user':
                user_requests.append(self._extract_key_content(msg))
            elif msg.get('role') == 'assistant':
                result = self._extract_key_content(msg)
                if result:
                    key_results.append(result)
        
        if user_requests:
            summary_parts.append(f"User requests: {'; '.join(user_requests[:3])}")
        if key_results:
            summary_parts.append(f"Key results: {'; '.join(key_results[:3])}")
        
        return {
            'role': 'system',
            'content': [{
                'type': 'text',
                'text': f"[Compressed {len(messages)} messages] {' | '.join(summary_parts)}"
            }],
            'timestamp': messages[0].get('timestamp', 0)
        }
    
    def _create_tool_summary(self, message: Dict) -> Dict:
        """Create a summary for tool calls."""
        content = message.get('content', [])
        tool_info = None
        
        for item in content:
            if item.get('type') == 'toolCall':
                tool_info = item
                break
        
        if not tool_info:
            return None
        
        tool_name = tool_info.get('name', 'unknown')
        args = tool_info.get('arguments', {})
        
        # Create concise summary
        summary = f"[Tool: {tool_name}"
        if tool_name == 'exec':
            summary += f" - {args.get('command', 'command')[:50]}"
        elif tool_name == 'read':
            summary += f" - {args.get('path', 'file')}"
        summary += "]"
        
        return {
            'role': message.get('role'),
            'content': [{'type': 'text', 'text': summary}],
            'timestamp': message.get('timestamp', 0)
        }
    
    def _extract_key_content(self, message: Dict, max_length: int = 100) -> str:
        """Extract key content from a message."""
        content = message.get('content', [])
        if isinstance(content, list):
            for item in content:
                if item.get('type') == 'text':
                    text = item.get('text', '')
                    # Get first meaningful line
                    lines = text.strip().split('\n')
                    for line in lines:
                        if len(line.strip()) > 10:
                            return line.strip()[:max_length]
        return ""
    
    def estimate_tokens(self, messages: List[Dict]) -> int:
        """Rough estimate of token count."""
        total_chars = sum(len(json.dumps(msg)) for msg in messages)
        return total_chars // 4  # Rough approximation

def main():
    parser = argparse.ArgumentParser(description='Compress Clawdbot session')
    parser.add_argument('--preserve-recent', type=int, default=20,
                        help='Number of recent messages to preserve')
    parser.add_argument('--dry-run', action='store_true',
                        help='Show what would be compressed without doing it')
    args = parser.parse_args()
    
    compressor = SessionCompressor(preserve_recent=args.preserve_recent)
    
    # Get current session
    session_data = compressor.get_current_session()
    if not session_data:
        print("Error: Could not get session data", file=sys.stderr)
        sys.exit(1)
    
    messages = session_data.get('messages', [])
    original_count = len(messages)
    original_tokens = compressor.estimate_tokens(messages)
    
    # Compress messages
    compressed_messages = compressor.compress_messages(messages)
    compressed_count = len(compressed_messages)
    compressed_tokens = compressor.estimate_tokens(compressed_messages)
    
    print(f"Original: {original_count} messages (~{original_tokens:,} tokens)")
    print(f"Compressed: {compressed_count} messages (~{compressed_tokens:,} tokens)")
    print(f"Reduction: {((1 - compressed_tokens/original_tokens) * 100):.1f}%")
    
    if args.dry_run:
        print("\nDry run - no changes made")
        return
    
    # TODO: Apply compression through Clawdbot API
    # For now, we'll output the plan
    print("\nCompression plan ready. Integration with Clawdbot session API pending.")

if __name__ == "__main__":
    main()