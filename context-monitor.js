#!/usr/bin/env node

const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

// Configuration
const CONFIG_PATH = path.join(__dirname, 'config.json');
const STATE_PATH = path.join(__dirname, 'compression-state.json');
const DEFAULT_CONFIG = {
  threshold: 0.8,
  warningThreshold: 0.7,
  preserveRecent: 20,
  compressTools: true,
  notifyUser: true,
  checkInterval: 5000, // Check every 5 seconds
  minTimeBetweenCompressions: 300000 // 5 minutes
};

// Load configuration
function loadConfig() {
  try {
    if (fs.existsSync(CONFIG_PATH)) {
      return { ...DEFAULT_CONFIG, ...JSON.parse(fs.readFileSync(CONFIG_PATH, 'utf8')) };
    }
  } catch (e) {
    console.error('Error loading config:', e);
  }
  return DEFAULT_CONFIG;
}

// Load compression state
function loadState() {
  try {
    if (fs.existsSync(STATE_PATH)) {
      return JSON.parse(fs.readFileSync(STATE_PATH, 'utf8'));
    }
  } catch (e) {
    console.error('Error loading state:', e);
  }
  return {
    lastCompression: 0,
    compressionCount: 0,
    totalTokensSaved: 0
  };
}

// Save compression state
function saveState(state) {
  fs.writeFileSync(STATE_PATH, JSON.stringify(state, null, 2));
}

// Get current session status
function getSessionStatus() {
  try {
    const result = execSync('clawdbot sessions list --json --limit 1 --active-minutes 5', { encoding: 'utf8' });
    const data = JSON.parse(result);
    // Extract the first session from the sessions array
    if (data && data.sessions && data.sessions.length > 0) {
      const session = data.sessions[0];
      // Put spread first, then override with correct mappings
      return {
        ...session,
        contextTokens: session.totalTokens || 0,     // Current usage
        maxContextTokens: session.contextTokens || 200000  // Max available
      };
    }
    return null;
  } catch (e) {
    console.error('Error getting session status:', e);
    return null;
  }
}

// Check if compression is needed
function shouldCompress(status, config, state) {
  if (!status || !status.contextTokens || !status.maxContextTokens) {
    return false;
  }

  const usage = status.contextTokens / status.maxContextTokens;
  const timeSinceLastCompression = Date.now() - state.lastCompression;

  return usage >= config.threshold && 
         timeSinceLastCompression > config.minTimeBetweenCompressions;
}

// Trigger compression
async function triggerCompression(config, state) {
  console.log('🗜️ Auto-compression triggered at', new Date().toISOString());
  
  try {
    // Get current status for token count
    const beforeStatus = getSessionStatus();
    const beforeTokens = beforeStatus?.contextTokens || 0;

    // Send compression command through clawdbot
    if (config.notifyUser) {
      execSync(`clawdbot send "🗜️ Hold on, I need to compress our conversation to continue..."`, 
        { encoding: 'utf8' });
    }

    // Run the compression script
    const compressionResult = execSync(
      `python3 ${path.join(__dirname, 'compress-session.py')} --preserve-recent ${config.preserveRecent}`,
      { encoding: 'utf8' }
    );

    // Get new status
    const afterStatus = getSessionStatus();
    const afterTokens = afterStatus?.contextTokens || 0;
    const tokensSaved = beforeTokens - afterTokens;

    // Update state
    state.lastCompression = Date.now();
    state.compressionCount++;
    state.totalTokensSaved += tokensSaved;
    saveState(state);

    if (config.notifyUser) {
      execSync(`clawdbot send "✅ Compression complete! [${beforeTokens.toLocaleString()} → ${afterTokens.toLocaleString()} tokens] We can continue our conversation."`,
        { encoding: 'utf8' });
    }

    console.log(`✅ Compression complete: ${tokensSaved.toLocaleString()} tokens saved`);
    return true;

  } catch (e) {
    console.error('❌ Compression failed:', e);
    if (config.notifyUser) {
      execSync(`clawdbot send "⚠️ Auto-compression encountered an issue. You may need to reset manually."`,
        { encoding: 'utf8' });
    }
    return false;
  }
}

// Main monitoring function
async function monitorContext() {
  const config = loadConfig();
  const state = loadState();
  
  // Check if we're in an active session
  const status = getSessionStatus();
  if (!status) {
    return;
  }

  // Check if compression is needed
  if (shouldCompress(status, config, state)) {
    await triggerCompression(config, state);
  } else {
    // Check for warning threshold
    const usage = status.contextTokens / status.maxContextTokens;
    if (usage >= config.warningThreshold && usage < config.threshold) {
      const lastWarning = state.lastWarning || 0;
      if (Date.now() - lastWarning > 600000) { // Warn every 10 minutes max
        console.log(`⚠️ Context usage at ${Math.round(usage * 100)}%`);
        state.lastWarning = Date.now();
        saveState(state);
      }
    }
  }
}

// Hook function called by Clawdbot
module.exports = async function(context) {
  // Don't block the response
  setImmediate(() => {
    monitorContext().catch(console.error);
  });
  
  // Return context unchanged
  return context;
};

// If run directly, show status
if (require.main === module) {
  const args = process.argv.slice(2);
  
  if (args[0] === 'status') {
    const state = loadState();
    const status = getSessionStatus();
    const usage = status ? (status.contextTokens / status.maxContextTokens * 100).toFixed(1) : 0;
    
    console.log('📊 Auto-Compression Status');
    console.log('─'.repeat(40));
    console.log(`Context Usage: ${usage}% (${status?.contextTokens?.toLocaleString() || 0} / ${status?.maxContextTokens?.toLocaleString() || 0})`);
    console.log(`Compressions: ${state.compressionCount}`);
    console.log(`Total Saved: ${state.totalTokensSaved.toLocaleString()} tokens`);
    console.log(`Last Compression: ${state.lastCompression ? new Date(state.lastCompression).toLocaleString() : 'Never'}`);
  } else if (args[0] === 'compress-now') {
    console.log('🗜️ Forcing compression...');
    const state = loadState();
    const config = loadConfig();
    triggerCompression(config, state);
  } else {
    console.log('Usage: node context-monitor.js [status|compress-now]');
  }
}