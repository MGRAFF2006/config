#!/usr/bin/env node
const assert = require('node:assert/strict');
const { test } = require('node:test');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const { refreshInboxes, describeWindows, alertButton, readFreshness, staleFolders, describeStale } = require('./agent-mail-refresh.cjs');
const folders = [{ type: 'inbox', accountId: 'a1', path: 'imap://a1/INBOX' }, { type: 'inbox', accountId: 'a2', path: 'imap://a2/INBOX' }];
const loaded = { success: true, status: 'loaded', updateConfirmed: true };
const start = Date.parse('2026-12-29T05:00:00Z');

async function client(respond) {
  const directory = await fs.mkdtemp(path.join(os.tmpdir(), 'mail-refresh-'));
  const box = { file: path.join(directory, 'state/mail-freshness.json'), restarts: 0, time: start };
  box.run = () => refreshInboxes({ file: box.file, now: () => box.time, pause: async () => {},
    restart: async () => { box.restarts++; }, closeAlerts: async () => { box.alertsClosed = (box.alertsClosed || 0) + 1; },
    call: async (name, args) => name === 'listFolders' ? [...folders, { type: 'folder', path: 'imap://a1/Other' }] : respond(args.folderPath, box) });
  return box;
}

test('A healthy client is not restarted and its mail is fresh', async () => {
  const box = await client(() => loaded);
  assert.deepEqual(await box.run(), { failed: [], restarted: false });
  assert.deepEqual(staleFolders(await readFreshness(box.file), folders, start), []);
});
test('A hang that still answers from the cache is restarted and recovers', async () => {
  const box = await client((_, { restarts }) => restarts ? loaded : { success: true, status: 'loaded', updateConfirmed: false });
  assert.deepEqual(await box.run(), { failed: [], restarted: true });
  assert.equal(box.restarts, 1);
});
test('A client that does not answer at all is restarted', async () => {
  const box = await client((_, { restarts }) => { if (!restarts) throw new Error('timeout'); return loaded; });
  assert.deepEqual(await box.run(), { failed: [], restarted: true });
});
test('One broken account ages on its own and does not cause hourly restarts', async () => {
  const box = await client((folder, { time }) => folder.includes('a2') && time > start ? { error: 'login failed' } : loaded);
  await box.run();
  for (let hour = 1; hour <= 5; hour++) { box.time = start + hour * 3600000; assert.deepEqual((await box.run()).failed, ['a2']); }
  assert.equal(box.restarts, 1);
  const stale = staleFolders(await readFreshness(box.file), folders, box.time);
  assert.deepEqual(stale, [{ accountId: 'a2', path: 'imap://a2/INBOX', refreshedAt: '2026-12-29T05:00:00.000Z' }]);
  assert.match(describeStale(stale), /1 inbox is out of date \(a2\), last refreshed 29 Dec 2026, 06:00/);
  box.time = start + 7 * 3600000; await box.run();
  assert.equal(box.restarts, 2);
});
test('A full hang soon after a restart for one account is still repaired', async () => {
  const box = await client((folder, { restarts }) => restarts === 2 || (box.time === start && folder.includes('a1')) ? loaded : { error: 'failed' });
  assert.deepEqual(await box.run(), { failed: ['a2'], restarted: true });
  box.time = start + 3600000;
  assert.deepEqual(await box.run(), { failed: [], restarted: true });
});
test('A damaged state file counts as never refreshed and is replaced', async () => {
  const box = await client(() => loaded);
  await fs.mkdir(path.dirname(box.file)); await fs.writeFile(box.file, '');
  assert.equal(staleFolders(await readFreshness(box.file), folders, start).length, 2);
  await box.run();
  assert.equal(staleFolders(await readFreshness(box.file), folders, start).length, 0);
});
test('An open window is named by kind and server, never by its title', () => {
  const main = '     0x200003 "Secret subject - Mozilla Thunderbird": ("Mail" "thunderbird")  1440x900+0+0  +0+0\n     0x200001 "Thunderbird": ("thunderbird" "Thunderbird")  10x10+10+10  +10+10\n';
  const password = '     0x20002c "Authentication Required - Mozilla Thunderbird": ("Thunderbird" "thunderbird")  694x176+373+371  +373+371\n';
  const running = 'console.debug: mail.asyncprompter: Running prompt for https://caldav.example.com"\n'.replace('Running', '"Running');
  assert.equal(describeWindows(main, running), '');
  assert.equal(describeWindows(password + main, running), 'Open window in the mail client: password request (waiting for caldav.example.com).');
  assert.equal(describeWindows(password + main, running + 'console.debug: mail.asyncprompter: Finished running prompter for https://caldav.example.com\n'),
    'Open window in the mail client: password request.');
  const signIn = describeWindows('     0x1 "Enter credentials for me@example.com": ("Thunderbird" "thunderbird")  900x700+0+0  +0+0\n', 'mail.asyncprompter: Running prompt for server9');
  assert.equal(signIn, 'Open window in the mail client: sign-in (waiting for an unnamed server).');
});
test('Closing an alert is tried before a restart', async () => {
  const box = await client((_, { alertsClosed }) => alertsClosed ? loaded : { success: false, status: 'timeout' });
  assert.deepEqual(await box.run(), { failed: [], restarted: false });
});
test('Only an alert that is on top gets its OK button pressed', () => {
  const alert = '     0x20001b "Alert": ("Thunderbird" "thunderbird")  566x114+437+397  +437+397\n';
  const password = '     0x20002c "Authentication Required - Mozilla Thunderbird": ("Thunderbird" "thunderbird")  694x176+373+371  +373+371\n';
  const main = '     0x200003 "Alert": ("Mail" "thunderbird")  1440x900+0+0  +0+0\n';
  assert.deepEqual(alertButton(alert + main), [947, 483]);
  assert.equal(alertButton(password + alert + main), null);
  assert.equal(alertButton(main), null);
});
test('Mail that was never refreshed counts as old', async () => {
  const stale = staleFolders(await readFreshness('/nonexistent/mail-freshness.json'), folders, start);
  assert.equal(stale.length, 2);
  assert.match(describeStale(stale), /2 inboxes are out of date \(a1, a2\), last refreshed at an unknown time/);
});
