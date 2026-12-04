import {act} from './actions.js';

const connection = crypto.randomUUID();
let running = false;

async function poll() {
  if (running) return;
  running = true;
  try {
    let result = null;
    let paired = null;
    while (true) {
      const {browser, token, profile} = await chrome.storage.local.get(['browser', 'token', 'profile']);
      if (!token || !profile || !browser) return;
      if (paired !== token) result = null;
      paired = token;
      try {
        const response = await fetch('http://127.0.0.1:49435/poll', {
          method: 'POST',
          headers: {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token},
          body: JSON.stringify({browser, profile, connection, result}),
          signal: AbortSignal.timeout(6000),
        });
        if (!response.ok) {
          await chrome.storage.local.set({status: 'Pairing rejected. Check your Jarvis code and profile.'});
          return;
        }
        const job = await response.json();
        await chrome.storage.local.set({status: 'Connected to Jarvis.'});
        result = null;
        if (job) {
          const latest = await chrome.storage.local.get(['browser', 'token']);
          if (latest.token === token && latest.browser === browser) {
            result = {id: job.id, ...await act(chrome, job)};
          }
        }
      } catch {
        await chrome.storage.local.set({status: 'Waiting for the Jarvis Windows app.'});
        return;
      }
    }
  } finally {
    running = false;
  }
}

chrome.alarms.onAlarm.addListener(poll);
chrome.storage.onChanged.addListener((changes) => {
  if (changes.token || changes.browser) poll();
});
chrome.runtime.onMessage.addListener(() => { poll(); });
chrome.alarms.create('jarvis', {periodInMinutes: 0.5});
poll();
