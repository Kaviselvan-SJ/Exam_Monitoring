import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { createContext, runInContext } from 'node:vm';
import ts from 'typescript';

const worker = ts.transpileModule(readFileSync(resolve(__dirname, '../src/background.ts'), 'utf8'), {
  compilerOptions: { target: ts.ScriptTarget.ES2020 },
}).outputText;

function workerFixture(mode: string, scheduledStop = Date.now() + 60_000, storage?: Record<string, any>) {
  const state: Record<string, any> = storage ?? {
    monitoringActive: true, participationToken: 'credential', captureUploadToken: 'upload', studentId: 'student',
    sessionId: 'exam', apiEndpoint: 'https://exam.example/api/v1/events',
    blockedWebsites: ['restricted.example'], enforcementMode: mode, lostEvents: 0, scheduledStop,
  };
  const tab = { id: 10, url: 'https://restricted.example/notes', status: 'complete' };
  const fetch = jest.fn().mockResolvedValue({
    ok: true, status: 201, json: async () => ({ event_id: 'event-id', status: 'success' }),
  });
  const update = jest.fn().mockResolvedValue(tab);
  const remove = jest.fn(async (keys: string | string[]) => {
    for (const key of [keys].flat()) delete state[key];
  });
  const listeners = { addListener: jest.fn() };
  const context = createContext({
    URL, AbortSignal, console, fetch, crypto: { randomUUID: () => 'event-id' },
    chrome: {
      alarms: { onAlarm: listeners },
      runtime: { onStartup: listeners, getURL: (path: string) => 'chrome-extension://test/' + path },
      storage: {
        onChanged: listeners,
        local: {
          get: async () => ({ ...state }),
          set: async (values: object) => { Object.assign(state, values); }, remove,
        },
      },
      tabs: { onRemoved: listeners, onUpdated: listeners, onActivated: listeners, update,
        query: async () => [tab], get: async () => tab },
    },
  });
  runInContext(worker, context);
  return { tab, context, fetch, update, remove, state };
}

test('reports an alert-only restricted navigation once without redirecting', async () => {
  const { context, tab, fetch, update } = workerFixture('ALERT_ONLY');
  const handle = runInContext('handleTabEvent', context);
  await handle(tab);
  await handle(tab);
  expect(fetch).toHaveBeenCalledTimes(1);
  expect(JSON.parse(fetch.mock.calls[0][1].body)).toMatchObject({
    event_type: 'BLOCKED_WEBSITE_ACCESS', data: { domain: 'restricted.example', status: 'DETECTED' },
  });
  expect(update).not.toHaveBeenCalled();
});

test('redirects without a server and replays the saved event after worker restart', async () => {
  const { context, tab, fetch, update, state } = workerFixture('ALERT_AND_BLOCK');
  fetch.mockRejectedValueOnce(new Error('LAN unavailable'));
  await runInContext('handleTabEvent', context)(tab);
  expect(update).toHaveBeenCalledWith(tab.id, { url: 'chrome-extension://test/src/restricted.html' });
  expect(state['capture-event:event-id'].event.event_id).toBe('event-id');
  const restarted = workerFixture('ALERT_AND_BLOCK', undefined, state);
  await runInContext('flushCapture', restarted.context)();
  expect(restarted.fetch.mock.calls[0][1].body).toBe(fetch.mock.calls[0][1].body);
  expect(restarted.fetch.mock.calls[0][0]).toBe('https://exam.example/api/v1/events/capture');
  expect(state['capture-event:event-id']).toBeUndefined();
});

test('retains a rejected capture for staff follow-up', async () => {
  const { context, tab, fetch, state } = workerFixture('ALERT_ONLY');
  fetch.mockResolvedValueOnce({ ok: false, status: 409 });
  await runInContext('handleTabEvent', context)(tab);
  await runInContext('flushCapture', context)();
  expect(state['capture-event:event-id'].rejected).toBe(409);
});

test('a terminal browser heartbeat clears pairing', async () => {
  const { context, fetch, remove } = workerFixture('ALERT_ONLY');
  fetch.mockResolvedValueOnce({ ok: true, json: async () => ({ message: 'SUBMITTED' }) });
  await runInContext('browserHeartbeat', context)();
  expect(remove).toHaveBeenCalledWith(['participationToken', 'monitoringActive', 'captureUploadToken']);
});


test('does not capture a navigation after the scheduled cutoff', async () => {
  const { context, tab, fetch } = workerFixture('ALERT_ONLY', Date.now() - 1);
  await runInContext('handleTabEvent', context)(tab);
  expect(fetch).not.toHaveBeenCalled();
});

test('pairing captures the current tab and skips duplicate completion events', async () => {
  const { context, tab, fetch } = workerFixture('ALERT_ONLY');
  tab.url = 'https://chatgpt.com/';
  await runInContext('captureCurrentTab()', context);
  await runInContext('capture', context);
  await runInContext('handleTabEvent', context)(tab);
  expect(fetch).toHaveBeenCalledTimes(1);
  expect(JSON.parse(fetch.mock.calls[0][1].body).event_type).toBe('AI_TOOL_INTERACTION');
});

test('a heartbeat failure is visible until connectivity returns', async () => {
  const { context, fetch, state } = workerFixture('ALERT_ONLY');
  fetch.mockRejectedValueOnce(new Error('offline'));
  await runInContext('browserHeartbeat()', context);
  expect(state.heartbeatFailed).toBe(true);
  await runInContext('browserHeartbeat()', context);
  expect(state.heartbeatFailed).toBe(false);
});

test('drains events saved while the previous upload is awaiting a receipt', async () => {
  const { context, state, fetch } = workerFixture('ALERT_ONLY');
  const save = runInContext('saveCapture', context);
  const record = { session_id: 'exam', student_id: 'student', event_id: 'first' };
  let acknowledge!: (response: object) => void;
  const first = new Promise(resolve => { acknowledge = resolve; });
  const response = (event_id: string) => ({ ok: true, status: 201, json: async () => ({ event_id, status: 'success' }) });
  fetch.mockReturnValueOnce(first).mockResolvedValueOnce(response('second'));
  await save(record, state.apiEndpoint, 'upload');
  await save({ ...record, event_id: 'second' }, state.apiEndpoint, 'upload');
  acknowledge(response('first'));
  await runInContext('flushCapture()', context);
  expect(state.eventsCount).toBe(2);
  expect(fetch).toHaveBeenCalledTimes(2);
});
