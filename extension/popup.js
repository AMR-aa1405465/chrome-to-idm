const automatic = document.querySelector('#automatic');
chrome.storage.local.get({automatic: true}).then(settings => {
  automatic.checked = settings.automatic;
});
automatic.onchange = () => chrome.storage.local.set({automatic: automatic.checked});

const downloads = document.querySelector('#downloads');
const send = document.querySelector('#send');
const cancel = document.querySelector('#cancel');
const status = document.querySelector('#status');
let sentId;

async function loadDownloads() {
  const items = await chrome.downloads.search({state: 'in_progress', orderBy: ['-startTime']});
  for (const item of items) {
    if (!/^https?:\/\//i.test(item.finalUrl || item.url) || item.danger !== 'safe') continue;
    const label = item.filename.split('/').pop() || new URL(item.finalUrl || item.url).hostname;
    downloads.add(new Option(label, item.id));
  }
  send.disabled = downloads.length === 0;
  const {sentDownloadId} = await chrome.storage.session.get('sentDownloadId');
  if (items.some(item => item.id === sentDownloadId)) {
    downloads.value = sentDownloadId;
    showCancellation(sentDownloadId);
    return;
  }
  if (send.disabled) status.textContent = 'No active HTTP or HTTPS downloads available.';
}

function showCancellation(id) {
  sentId = id;
  send.disabled = downloads.disabled = true;
  cancel.hidden = false;
  status.textContent = 'Check that IDM has started downloading before canceling in Chrome.';
}

send.onclick = async () => {
  send.disabled = downloads.disabled = true;
  try {
    const id = Number(downloads.value);
    const result = await chrome.runtime.sendMessage({id});
    if (!result?.ok) throw new Error(result?.error || 'Could not open IDM.');
    showCancellation(id);
  } catch (error) {
    status.textContent = error.message;
    send.disabled = downloads.disabled = false;
  }
};

cancel.onclick = async () => {
  cancel.disabled = true;
  try {
    await chrome.downloads.cancel(sentId);
    await chrome.storage.session.remove('sentDownloadId');
    const [item] = await chrome.downloads.search({id: sentId});
    status.textContent = item?.state === 'complete'
      ? 'Chrome already finished this download.'
      : 'The download was stopped in Chrome.';
  } catch (error) {
    status.textContent = error.message;
    cancel.disabled = false;
  }
};

loadDownloads().catch(error => { status.textContent = error.message; });
