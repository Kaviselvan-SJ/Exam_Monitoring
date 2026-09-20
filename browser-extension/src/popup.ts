const DEFAULT_POPUP_API_ENDPOINT = 'http://127.0.0.1:8000/api/v1/events';

document.addEventListener('DOMContentLoaded', () => {
  const toggleMonitoring = document.getElementById('toggleMonitoring') as HTMLInputElement;
  const statusText = document.getElementById('statusText') as HTMLElement;
  const studentIdInput = document.getElementById('studentId') as HTMLInputElement;
  const sessionIdInput = document.getElementById('sessionId') as HTMLInputElement;
  const apiEndpointInput = document.getElementById('apiEndpoint') as HTMLInputElement;
  const eventsCountElem = document.getElementById('eventsCount') as HTMLElement;
  const saveBtn = document.getElementById('saveBtn') as HTMLButtonElement;
  const saveToast = document.getElementById('saveToast') as HTMLElement;

  if (!toggleMonitoring || !saveBtn) {
    console.error('DOM elements not found in popup');
    return;
  }

  // Load persisted state from storage
  chrome.storage.local.get(['monitoringActive', 'studentId', 'sessionId', 'apiEndpoint', 'eventsCount'], (result) => {
    const isActive = Boolean(result.monitoringActive);
    toggleMonitoring.checked = isActive;
    updateStatusUI(isActive);

    studentIdInput.value = result.studentId || '';
    sessionIdInput.value = result.sessionId || '';
    apiEndpointInput.value = result.apiEndpoint || DEFAULT_POPUP_API_ENDPOINT;

    eventsCountElem.textContent = (result.eventsCount || 0).toString();
  });

  const saveState = (forceActive = false) => {
    const isActive = forceActive ? true : toggleMonitoring.checked;
    toggleMonitoring.checked = isActive;

    const stateData = {
      monitoringActive: isActive,
      studentId: studentIdInput.value.trim(),
      sessionId: sessionIdInput.value.trim(),
      apiEndpoint: apiEndpointInput.value.trim()
    };

    chrome.storage.local.set(stateData, () => {
      updateStatusUI(isActive);
      saveToast.style.display = 'block';
      setTimeout(() => {
        saveToast.style.display = 'none';
      }, 2500);
    });
  };

  // Click handler for Save & Enable button
  saveBtn.addEventListener('click', (e) => {
    e.preventDefault();
    saveState(true);
  });

  // Toggle switch change handler
  toggleMonitoring.addEventListener('change', () => {
    saveState(false);
  });

  // Save changes on typing
  studentIdInput.addEventListener('input', () => saveState(false));
  sessionIdInput.addEventListener('input', () => saveState(false));
  apiEndpointInput.addEventListener('input', () => saveState(false));

  function updateStatusUI(isActive: boolean) {
    if (isActive) {
      statusText.textContent = 'ACTIVE';
      statusText.style.color = '#10B981';
    } else {
      statusText.textContent = 'DISABLED';
      statusText.style.color = '#64748B';
    }
  }
});
