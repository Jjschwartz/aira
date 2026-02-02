// AIRA Extension Popup Script

// Get stored settings
async function getSettings() {
  return new Promise((resolve) => {
    chrome.storage.sync.get(
      { apiUrl: 'http://localhost:8000', apiKey: '' },
      (items) => resolve(items)
    );
  });
}

// Check if settings are configured
async function checkConfig() {
  const settings = await getSettings();
  const warning = document.getElementById('config-warning');
  const submitBtn = document.getElementById('submit-btn');

  if (!settings.apiKey) {
    warning.style.display = 'block';
    submitBtn.disabled = true;
    return false;
  }

  warning.style.display = 'none';
  submitBtn.disabled = false;
  return true;
}

// Get current tab URL
async function getCurrentTabUrl() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  return tab?.url || '';
}

// Show status message
function showStatus(message, type = 'info') {
  const status = document.getElementById('status-message');
  status.textContent = message;
  status.className = `status ${type}`;
  status.style.display = 'block';

  if (type === 'success') {
    setTimeout(() => {
      status.style.display = 'none';
    }, 3000);
  }
}

// Hide status message
function hideStatus() {
  const status = document.getElementById('status-message');
  status.style.display = 'none';
}

// Check if URL is a local file URL
function isLocalFileUrl(url) {
  return url.startsWith('file://');
}

// Get filename from file:// URL
function getFilenameFromFileUrl(url) {
  try {
    // Remove file:// prefix and decode
    const path = decodeURIComponent(url.replace('file://', ''));
    // Get just the filename
    return path.split('/').pop() || 'document.pdf';
  } catch {
    return 'document.pdf';
  }
}

// Convert ArrayBuffer to base64
function arrayBufferToBase64(buffer) {
  const bytes = new Uint8Array(buffer);
  let binary = '';
  for (let i = 0; i < bytes.byteLength; i++) {
    binary += String.fromCharCode(bytes[i]);
  }
  return btoa(binary);
}

// Submit a local file for ingestion
async function submitLocalFile(url, notes, tags) {
  const settings = await getSettings();

  // Fetch the local file content
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error('Failed to read local file. Make sure "Allow access to file URLs" is enabled in extension settings.');
  }

  const arrayBuffer = await response.arrayBuffer();
  const base64Content = arrayBufferToBase64(arrayBuffer);
  const filename = getFilenameFromFileUrl(url);

  // Send to /ingest/file endpoint
  const apiResponse = await fetch(`${settings.apiUrl}/ingest/file`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-API-Key': settings.apiKey,
    },
    body: JSON.stringify({
      filename: filename,
      content: base64Content,
      notes: notes || null,
      tags: tags.length > 0 ? tags : null,
      source: 'extension',
    }),
  });

  if (!apiResponse.ok) {
    const error = await apiResponse.json();
    throw new Error(error.detail || 'Failed to upload file');
  }

  return apiResponse.json();
}

// Submit paper for ingestion (URL-based)
async function submitPaperUrl(url, notes, tags) {
  const settings = await getSettings();

  const response = await fetch(`${settings.apiUrl}/ingest`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-API-Key': settings.apiKey,
    },
    body: JSON.stringify({
      url: url,
      notes: notes || null,
      tags: tags.length > 0 ? tags : null,
      source: 'extension',
    }),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to submit paper');
  }

  return response.json();
}

// Submit paper for ingestion (handles both URLs and local files)
async function submitPaper(url, notes, tags) {
  if (isLocalFileUrl(url)) {
    return submitLocalFile(url, notes, tags);
  } else {
    return submitPaperUrl(url, notes, tags);
  }
}

// Load queue items
async function loadQueue() {
  const settings = await getSettings();
  const queueList = document.getElementById('queue-list');

  if (!settings.apiKey) {
    queueList.innerHTML = '<p class="empty">Configure API key to view queue</p>';
    return;
  }

  try {
    const response = await fetch(`${settings.apiUrl}/queue?limit=10`, {
      headers: {
        'X-API-Key': settings.apiKey,
      },
    });

    if (!response.ok) {
      throw new Error('Failed to load queue');
    }

    const data = await response.json();

    if (data.items.length === 0) {
      queueList.innerHTML = '<p class="empty">No papers in queue</p>';
      return;
    }

    queueList.innerHTML = data.items
      .map((item) => {
        const statusClass = `status-${item.status}`;
        const title = item.title || truncateUrl(item.url);
        const errorHtml = item.error
          ? `<div class="queue-item-error">${item.error}</div>`
          : '';

        return `
          <div class="queue-item">
            <span class="queue-item-status ${statusClass}"></span>
            <div class="queue-item-content">
              <div class="queue-item-title" title="${escapeHtml(title)}">${escapeHtml(title)}</div>
              <div class="queue-item-url" title="${escapeHtml(item.url)}">${truncateUrl(item.url)}</div>
              ${errorHtml}
            </div>
          </div>
        `;
      })
      .join('');
  } catch (error) {
    queueList.innerHTML = `<p class="empty">Error loading queue: ${error.message}</p>`;
  }
}

// Truncate URL for display
function truncateUrl(url) {
  try {
    const urlObj = new URL(url);
    const path = urlObj.pathname;
    if (path.length > 30) {
      return urlObj.hostname + path.slice(0, 27) + '...';
    }
    return urlObj.hostname + path;
  } catch {
    return url.slice(0, 40) + (url.length > 40 ? '...' : '');
  }
}

// Escape HTML to prevent XSS
function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

// Initialize popup
async function init() {
  // Check configuration
  await checkConfig();

  // Fill in current URL
  const urlInput = document.getElementById('url');
  urlInput.value = await getCurrentTabUrl();

  // Load queue
  await loadQueue();

  // Handle form submission
  const form = document.getElementById('ingest-form');
  form.addEventListener('submit', async (e) => {
    e.preventDefault();

    const url = document.getElementById('url').value.trim();
    const notes = document.getElementById('notes').value.trim();
    const tagsInput = document.getElementById('tags').value.trim();
    const tags = tagsInput ? tagsInput.split(',').map((t) => t.trim()).filter(Boolean) : [];

    const submitBtn = document.getElementById('submit-btn');
    submitBtn.disabled = true;

    // Show appropriate loading text based on URL type
    if (isLocalFileUrl(url)) {
      submitBtn.textContent = 'Uploading...';
    } else {
      submitBtn.textContent = 'Adding...';
    }
    hideStatus();

    try {
      const result = await submitPaper(url, notes, tags);
      showStatus(`Paper queued: ${result.message}`, 'success');

      // Clear form except URL
      document.getElementById('notes').value = '';
      document.getElementById('tags').value = '';

      // Refresh queue
      await loadQueue();
    } catch (error) {
      showStatus(error.message, 'error');
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = 'Add Paper';
    }
  });

  // Handle settings button
  document.getElementById('settings-btn').addEventListener('click', () => {
    chrome.runtime.openOptionsPage();
  });
}

// Run initialization
document.addEventListener('DOMContentLoaded', init);
