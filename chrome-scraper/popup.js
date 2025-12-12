document.addEventListener('DOMContentLoaded', function() {
  const attachBtn = document.getElementById('attachBtn');
  const detachBtn = document.getElementById('detachBtn');
  const statusDiv = document.getElementById('status');

  // Get the current tab to send its ID to the background script
  chrome.tabs.query({ active: true, currentWindow: true }, function(tabs) {
    const tabId = tabs[0].id;

    // Function to update button states based on attached status
    const updateButtonStates = (isAttached) => {
      if (isAttached) {
        statusDiv.textContent = `Status: Attached to tab ${tabId}`;
        attachBtn.disabled = true;
        detachBtn.disabled = false;
      } else {
        statusDiv.textContent = 'Status: Detached';
        attachBtn.disabled = false;
        detachBtn.disabled = true;
      }
    };

    // Ask the background script if we are already attached to this tab
    chrome.runtime.sendMessage({ command: 'isAttached', tabId: tabId }, (response) => {
      updateButtonStates(response.isAttached);
    });

    // Attach button click listener
    attachBtn.addEventListener('click', () => {
      chrome.runtime.sendMessage({ command: 'attach', tabId: tabId }, (response) => {
        if (response.success) {
          updateButtonStates(true);
        } else {
          statusDiv.textContent = 'Error attaching. See console.';
          console.error('Failed to attach:', response.error);
        }
      });
    });

    // Detach button click listener
    detachBtn.addEventListener('click', () => {
      chrome.runtime.sendMessage({ command: 'detach', tabId: tabId }, (response) => {
        if (response.success) {
          updateButtonStates(false);
        }
      });
    });
  });
});
