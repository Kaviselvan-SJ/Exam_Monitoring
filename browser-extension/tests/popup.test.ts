import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { createContext, runInContext } from 'node:vm';
import ts from 'typescript';

const read = (file: string) => readFileSync(resolve(__dirname, '../src', file), 'utf8');
const html = read('popup.html');
const popup = ts.transpileModule(read('popup.ts'), {
  compilerOptions: { target: ts.ScriptTarget.ES2020 },
}).outputText;

async function render(state: Record<string, any>) {
  const elements: Record<string, any> = {};
  for (const match of html.matchAll(/ id="([^"]+)"/g)) {
    elements[match[1]] = { dataset: {}, addEventListener: jest.fn() };
  }
  const context = createContext({
    document: {
      querySelector: (selector: string) => elements[selector.substring(1)],
      getElementById: (id: string) => elements[id],
    },
    chrome: { storage: { local: { get: async () => state }, onChanged: { addListener: jest.fn() } } },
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
