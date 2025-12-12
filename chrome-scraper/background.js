// A map to keep track of which tabs we are debugging
const attachedTabs = new Map();
const protocolVersion = "1.3";

// Listen for messages from the popup
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  const tabId = request.tabId;

  if (request.command === "attach") {
    if (attachedTabs.has(tabId)) {
      sendResponse({ success: true });
      return;
    }
    // Attach the debugger to the specified tab
    chrome.debugger.attach({ tabId: tabId }, protocolVersion, () => {
      if (chrome.runtime.lastError) {
        console.error(chrome.runtime.lastError.message);
        sendResponse({ success: false, error: chrome.runtime.lastError.message });
        return;
      }
      attachedTabs.set(tabId, true);
      console.log(`Debugger attached to tab ${tabId}`);
      // Enable the Network domain to receive events
      chrome.debugger.sendCommand({ tabId: tabId }, "Network.enable", {}, () => {
        if (chrome.runtime.lastError) {
          console.error(chrome.runtime.lastError.message);
        }
        // ** ADD THIS BLOCK **
        // Disable the cache to ensure we can get the response body
        chrome.debugger.sendCommand({ tabId: tabId }, "Network.setCacheDisabled", { cacheDisabled: true }, () => {
            if (chrome.runtime.lastError) {
                console.error("Failed to disable cache:", chrome.runtime.lastError.message);
            }
        });
      });
      sendResponse({ success: true });
    });
    return true; // Indicates that the response is sent asynchronously
  } 
  else if (request.command === "detach") {
    detachDebugger(tabId);
    sendResponse({ success: true });
  }
  else if (request.command === "isAttached") {
    sendResponse({ isAttached: attachedTabs.has(tabId) });
  }
});

// A Set to store the requestIds of interest that we are waiting to finish loading.
const requestsToCapture = new Set();

// Listen for debugger events
chrome.debugger.onEvent.addListener((source, method, params) => {
  const tabId = source.tabId;
  const requestId = params.requestId;

  if (method === "Network.responseReceived") {
    const requestUrl = params.response.url;

    // If this is the URL we want, add its requestId to our set to watch for it to finish.
    if (requestUrl.includes('api/inverter/inverterChartCompare') && params.type === 'XHR') {
      requestsToCapture.add(requestId);
    }
  } 
  else if (method === "Network.loadingFinished") {
    // If the finished request is one we are watching...
    if (requestsToCapture.has(requestId)) {
      // ...remove it from the set and get its response body.
      requestsToCapture.delete(requestId);

      chrome.debugger.sendCommand({ tabId: tabId }, "Network.getResponseBody", { requestId }, (response) => {
        if (chrome.runtime.lastError) {
          console.warn(`Could not get response body for ${requestId}: ${chrome.runtime.lastError.message}`);
          return;
        }

        if (response && response.body) {
          try {
            const jsonData = JSON.parse(response.body);
            const records = jsonData.data.page.records;
            console.log("Solar Data Records:", records);
            saveDataToFile(records);
          } catch (e) {
            console.error(e)
            // console.log("Response body (not JSON):", response.body);
          }
        }
      });
    }
  }
});

// Listen for when the debugger is detached (e.g., user closes the tab)
chrome.debugger.onDetach.addListener((source, reason) => {
  console.log(`Debugger detached from tab ${source.tabId} due to: ${reason}`);
  attachedTabs.delete(source.tabId);
});

function detachDebugger(tabId) {
  if (!attachedTabs.has(tabId)) return;
  chrome.debugger.detach({ tabId: tabId }, () => {
    console.log(`Debugger detached from tab ${tabId}`);
    attachedTabs.delete(tabId);
  });
}

function saveDataToFile(data) {
  // Convert the JSON object to a nicely formatted string
  const dataString = JSON.stringify(data, null, 2);

  // Create a Data URL. This is the correct method for MV3 service workers.
  const dataUrl = 'data:application/json;charset=utf-8,' + encodeURIComponent(dataString);

  // Create a dynamic filename with a timestamp
  const timestamp = data[0].time.substring(0, 10).replace(/[:.]/g, '-');
  const filename = `${timestamp}.json`;

  // Use the chrome.downloads API to save the file
  chrome.downloads.download({
    url: dataUrl,
    filename: filename,
    saveAs: false // This prompts the user with a "Save As" dialog
  });
}
