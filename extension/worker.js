let sending = false;

async function handoff(id) {
  if (sending) throw new Error('Already sending a download to IDM.');
  sending = true;
  try {
    const [item] = await chrome.downloads.search({id});
    if (item?.state !== 'in_progress' || item.danger !== 'safe') {
      throw new Error('This Chrome download is no longer eligible.');
    }
    const result = await chrome.runtime.sendNativeMessage('local.chrome_to_idm', {
      url: item.finalUrl || item.url
    });
    if (!result?.ok) throw new Error(result?.error || 'Could not open IDM.');
    await chrome.storage.session.set({sentDownloadId: id});
    return {ok: true};
  } finally {
    sending = false;
  }
}

chrome.runtime.onMessage.addListener(({id}, sender, respond) => {
  if (sender.id !== chrome.runtime.id || !Number.isInteger(id)) return;
  handoff(id).then(respond, error => respond({ok: false, error: error.message}));
  return true;
});

const automaticJobs = new Set();

chrome.downloads.onCreated.addListener(item => {
  autoHandoff(item.id).catch(error => console.warn('Automatic IDM handoff:', error.message));
});

async function autoHandoff(id) {
  const {automatic} = await chrome.storage.local.get({automatic: true});
  if (!automatic) return;

  const [item] = await chrome.downloads.search({id});
  if (item?.state !== 'in_progress' || item.danger !== 'safe' || item.incognito) return;
  const url = item.finalUrl || item.url;
  if (!/^https?:\/\//i.test(url) || automaticJobs.has(url)) return;

  automaticJobs.add(url);
  try {
    const result = await chrome.runtime.sendNativeMessage('local.chrome_to_idm', {url, verify: true});
    if (!result?.started) return;
    const [current] = await chrome.downloads.search({id});
    if (current?.state === 'in_progress' && current.danger === 'safe' &&
        (current.finalUrl || current.url) === url) {
      await chrome.downloads.cancel(id);
    }
  } finally {
    automaticJobs.delete(url);
  }
}
