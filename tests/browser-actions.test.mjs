import assert from 'node:assert/strict';
import test from 'node:test';
import {act} from '../browser-extension/actions.js';

const tab = {id: 1, windowId: 2, url: 'https://www.tradingview.com/chart/one/', active: true, status: 'complete'};
const job = {site: 'tradingview', canOpen: true};
const instant = async () => {};
function fixture(tabs, focused = true) {
  const calls = [];
  let current = tabs[0];
  const windows = {id: 2, focused};
  return {
    calls,
    redirect(url) { current = {...current, url}; },
    browser: {
      tabs: {
        query: async () => tabs,
        get: async (id) => {
          if (id !== current?.id) throw new Error('Closed');
          return current;
        },
        update: async (id) => { calls.push(['activate', id]); },
        create: async ({url}) => {
          calls.push(['create', url]);
          current = {...tab, url};
          return current;
        },
      },
      windows: {
        getLastFocused: async () => windows,
        update: async (id) => { calls.push(['focus', id]); },
        get: async () => windows,
      },
    },
  };
}

test('reuses an existing tab and verifies browser focus and committed navigation', async () => {
  const f = fixture([tab]);
  const result = await act(f.browser, job, instant);
  assert.equal(result.status, 'verified');
  assert.deepEqual(f.calls, [['activate', 1], ['focus', 2]]);
  assert.match(result.location, /^[0-9a-f]{64}$/);
});

test('reports unknown when Windows has not granted browser focus', async () => {
  const f = fixture([tab], false);
  assert.equal((await act(f.browser, job, instant)).status, 'unknown');
});

test('a remembered ID cannot focus a different location or recreate a closed tab', async () => {
  const f = fixture([tab]);
  const observed = await act(f.browser, job, instant);
  f.calls.length = 0;
  f.redirect('https://www.tradingview.com/chart/two/');
  assert.equal((await act(f.browser, {...job, canOpen: false,
    previous: {id: tab.id, window: tab.windowId, location: observed.location}}, instant)).status, 'stale');
  assert.deepEqual(f.calls, []);
  const closed = fixture([]);
  assert.equal((await act(closed.browser, {...job, canOpen: false}, instant)).status, 'missing');
  assert.deepEqual(closed.calls, []);
});

test('launches only the requested site in a selected window', async () => {
  const f = fixture([]);
  assert.equal((await act(f.browser, job, instant)).status, 'verified');
  assert.deepEqual(f.calls, [['create', 'https://www.tradingview.com/chart/'], ['focus', 2]]);
});

test('does not guess a matching tab when windows are ambiguous', async () => {
  const f = fixture([tab, {...tab, id: 3, windowId: 4}], false);
  assert.equal((await act(f.browser, job, instant)).status, 'ambiguous');
  assert.deepEqual(f.calls, []);
});
