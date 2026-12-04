const status = document.querySelector('#status');
const token = document.querySelector('#token');
const browser = document.querySelector('#browser');

chrome.storage.local.get(['browser', 'status']).then((saved) => {
  if (saved.browser) browser.value = saved.browser;
  status.textContent = saved.status || 'Choose a browser and enter the pairing code.';
  chrome.runtime.sendMessage({wake: true}).catch(() => {});
});
chrome.storage.onChanged.addListener((changes) => {
  if (changes.status) status.textContent = changes.status.newValue || '';
});

document.querySelector('#connect').onclick = async () => {
  const code = token.value.trim();
  if (!/^[\w-]{43}$/.test(code)) {
    status.textContent = 'Enter the pairing code from Jarvis.';
    return;
  }
  const {profile} = await chrome.storage.local.get('profile');
  await chrome.storage.local.set({
    browser: browser.value, token: code, profile: profile || crypto.randomUUID(), status: 'Connecting…',
  });
  token.value = '';
  chrome.runtime.sendMessage({wake: true}).catch(() => {});
};

document.querySelector('#disconnect').onclick = async () => {
  await chrome.storage.local.remove('token');
  await chrome.storage.local.set({status: 'Disconnected.'});
};
