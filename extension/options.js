// AIRA Extension Options Script

// Load saved settings
async function loadSettings() {
  return new Promise((resolve) => {
    chrome.storage.sync.get(
      { apiUrl: 'http://localhost:8000', apiKey: '' },
      (items) => resolve(items)
    );
  });
}

// Save settings
async function saveSettings(apiUrl, apiKey) {
  return new Promise((resolve) => {
    chrome.storage.sync.set({ apiUrl, apiKey }, resolve);
  });
}

// Show status message
function showStatus(message, isError = false) {
  const status = document.getElementById('status');
  status.textContent = message;
  status.className = `status ${isError ? 'error' : 'success'}`;

  setTimeout(() => {
    status.className = 'status';
  }, 3000);
}

// Test connection to server
async function testConnection(apiUrl, apiKey) {
  try {
    const response = await fetch(`${apiUrl}/health`);
    if (!response.ok) {
      throw new Error('Server returned error');
    }
    return true;
  } catch (error) {
    return false;
  }
}

// Initialize options page
async function init() {
  const settings = await loadSettings();

  document.getElementById('api-url').value = settings.apiUrl;
  document.getElementById('api-key').value = settings.apiKey;

  // Handle form submission
  const form = document.getElementById('settings-form');
  form.addEventListener('submit', async (e) => {
    e.preventDefault();

    const apiUrl = document.getElementById('api-url').value.trim().replace(/\/$/, '');
    const apiKey = document.getElementById('api-key').value.trim();

    // Test connection
    const connected = await testConnection(apiUrl, apiKey);
    if (!connected) {
      showStatus('Warning: Could not connect to server. Settings saved anyway.', true);
    }

    // Save settings
    await saveSettings(apiUrl, apiKey);

    if (connected) {
      showStatus('Settings saved successfully!');
    }
  });
}

document.addEventListener('DOMContentLoaded', init);
