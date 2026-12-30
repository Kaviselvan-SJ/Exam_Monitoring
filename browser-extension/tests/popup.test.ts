import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { createContext, runInContext } from 'node:vm';
import ts from 'typescript';

const read = (file: string) => readFileSync(resolve(__dirname, '../src', file), 'utf8');
const html = read('popup.html');
const popup = ts.transpileModule(read('popup.ts'), {
  compilerOptions: { target: ts.ScriptTarget.ES2020 },
}).outputText;

async function render(state: Record<string, any>, fetch = jest.fn()) {
  const elements: Record<string, any> = {};
  for (const match of html.matchAll(/ id="([^"]+)"/g)) {
    elements[match[1]] = { dataset: {}, addEventListener: jest.fn() };
  }
  const context = createContext({
    document: {
      querySelector: (selector: string) => elements[selector.substring(1)],
      getElementById: (id: string) => elements[id],
    },
    URL, AbortSignal, fetch,
    chrome: {
      runtime: { getManifest: () => JSON.parse(read('../manifest.json')) },
      storage: {
        local: { get: async () => state, set: async (values: object) => Object.assign(state, values) },
        onChanged: { addListener: jest.fn() },
      },
    },
    window: { setTimeout: jest.fn() }, clearTimeout: jest.fn(),
  });
  runInContext(popup, context);
  await runInContext('refreshConnection()', context);
  return elements;
}

const paired = {
  participationToken: 'credential', monitoringActive: true, studentId: 'student', rollNumber: '23CSE101',
  sessionId: 'exam', examName: 'Programming Lab', eventsCount: 4, scheduledStop: Date.now() + 600000,
};

test('pairs using only a credential even if an old local address is saved', async () => {
  const state = { apiEndpoint: 'http://localhost:8000/api/v1/events' };
  const fetch = jest.fn().mockResolvedValue({
    ok: true,
    json: async () => ({
      student_id: 'student', session_id: 'exam', capture_upload_token: 'upload',
      server_time_iso: '2026-12-01T09:00:00Z', exam_end_time_iso: '2026-12-01T10:00:00Z',
    }),
  });
  const view = await render(state, fetch);
  expect(view.apiEndpoint).toBeUndefined();
  view.pairingToken.value = 'credential';
  await view.pairForm.addEventListener.mock.calls[0][1]({ preventDefault: jest.fn() });
  const endpoint = 'https://exam-monitoring-api.onrender.com/api/v1/events';
  expect(fetch).toHaveBeenCalledWith(endpoint + '/context', expect.objectContaining({
    headers: { Authorization: 'Bearer credential' },
  }));
  expect(state.apiEndpoint).toBe(endpoint);
});

test('shows readable identifiers and only counts records for the active student', async () => {
  const view = await render({
    ...paired,
    'capture-event:active': { event: { student_id: 'student', session_id: 'exam' } },
    'capture-event:old': { event: { student_id: 'other', session_id: 'exam' }, rejected: 401 },
  });
  expect(view.pairForm.hidden).toBe(true);
  expect(view.studentId.textContent).toBe('23CSE101');
  expect(view.examName.textContent).toBe('Programming Lab');
  expect(view.pendingCount.textContent).toBe('1');
  expect(view.eventsCount.textContent).toBe('4');
  expect(view.statusText.textContent).toBe('Monitoring active');
});

test('distinguishes queued collection from online delivery', async () => {
  const view = await render({ ...paired, heartbeatFailed: true });
  expect(view.statusDot.dataset.warning).toBe('true');
  expect(view.statusText.textContent).toContain('retrying');
  expect(view.deliveryText.textContent).toContain('network');
});

test.each([{}, { ...paired, scheduledStop: Date.now() - 1 }])('unpaired and expired sessions allow pairing', async state => {
  const view = await render(state);
  expect(view.pairForm.hidden).toBe(false);
  expect(view.activeSession.hidden).toBe(true);
  expect(view.disconnectButton.hidden).toBe(true);
});
