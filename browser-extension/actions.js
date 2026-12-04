const destinations = {
  tradingview: 'https://www.tradingview.com/chart/',
  youtube: 'https://www.youtube.com/',
};

function isTarget(tab, site) {
  if (tab.incognito || !tab.url) return false;
  const url = new URL(tab.url);
  const domain = new URL(destinations[site]).hostname.slice(4);
  return url.protocol === 'https:' && (url.hostname === domain || url.hostname === 'www.' + domain)
    && (site !== 'tradingview' || url.pathname.startsWith('/chart/'));
}

async function locationOf(tab) {
  const hash = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(tab.url));
  return Array.from(new Uint8Array(hash), byte => byte.toString(16).padStart(2, '0')).join('');
}

export async function act(browser, job, pause = (ms) => new Promise(resolve => setTimeout(resolve, ms))) {
  const {site, previous} = job;
  if (!Object.hasOwn(destinations, site)) return {status: 'unknown'};
  try {
    let target;
    if (previous) {
      target = await browser.tabs.get(previous.id).catch(() => null);
      if (!target || target.windowId !== previous.window || !isTarget(target, site)
          || await locationOf(target) !== previous.location) return {status: 'stale'};
    } else {
      const tabs = (await browser.tabs.query({url: [
        'https://' + new URL(destinations[site]).hostname.slice(4) + '/*',
        'https://' + new URL(destinations[site]).hostname + '/*',
      ]})).filter(tab => isTarget(tab, site));
      if (tabs.length > 1) {
        const focused = await browser.windows.getLastFocused({windowTypes: ['normal']});
        target = tabs.find(tab => focused.focused && tab.windowId === focused.id && tab.active);
        if (!target) return {status: 'ambiguous'};
      } else {
        [target] = tabs;
      }
    }

    if (!target) {
      if (!job.canOpen) return {status: 'missing'};
      const window = await browser.windows.getLastFocused({windowTypes: ['normal']});
      if (window.incognito) return {status: 'unknown'};
      target = await browser.tabs.create({url: destinations[site], windowId: window.id, active: true});
    } else {
      const fresh = await browser.tabs.get(target.id);
      if (fresh.windowId !== target.windowId || !isTarget(fresh, site)
          || fresh.url !== target.url) return {status: 'stale'};
      await browser.tabs.update(fresh.id, {active: true});
    }

    await browser.windows.update(target.windowId, {focused: true});
    for (let attempt = 0; attempt < 24; attempt++) {
      const [tab, window] = await Promise.all([
        browser.tabs.get(target.id), browser.windows.get(target.windowId),
      ]);
      if (tab.windowId !== target.windowId) return {status: 'unknown'};
      if (tab.active && window.focused && tab.status === 'complete' && isTarget(tab, site)) {
        const location = await locationOf(tab);
        if (previous && location !== previous.location) return {status: 'stale'};
        return {status: 'verified', tab: tab.id, window: tab.windowId, location};
      }
      await pause(250);
    }
  } catch {
    // A browser API may throw after dispatch. Only a read-back can verify success.
  }
  return {status: 'unknown'};
}
