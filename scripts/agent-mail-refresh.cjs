#!/usr/bin/env node
// Refresh every inbox and restart Thunderbird when it no longer reaches the servers.
// Searches keep answering from the local cache during such a hang, so only a
// confirmed refresh proves that the mail is current.
const fs = require('node:fs/promises');
const path = require('node:path');
const os = require('node:os');
const { setTimeout: sleep } = require('node:timers/promises');
const execFile = require('node:util').promisify(require('node:child_process').execFile);
const HOUR = 3600000;
const STALE_AFTER = 2 * HOUR;
// One broken account must not restart the client every hour. If nothing can be
// refreshed, the hourly run may restart it again.
const RESTART_INTERVAL = { some: 6 * HOUR, all: HOUR / 2 };
const defaultFile = path.join(os.homedir(), '.local/state/agent-life/mail-freshness.json');

async function readFreshness(file = defaultFile) {
  try { return JSON.parse(await fs.readFile(file, 'utf8')); }
  catch (error) { if (error.code === 'ENOENT' || error instanceof SyntaxError) return { folders: {} }; throw error; }
}

function staleFolders(freshness, folders, now = Date.now()) {
  return folders.filter(folder => !(now - Date.parse(freshness.folders[folder.path]) <= STALE_AFTER))
    .map(folder => ({ accountId: folder.accountId, path: folder.path, refreshedAt: freshness.folders[folder.path] || null }));
}

function describeStale(stale) {
  const oldest = stale.map(folder => folder.refreshedAt).sort()[0];
  const never = stale.some(folder => !folder.refreshedAt);
  const since = never ? 'at an unknown time' : new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/Berlin',
    dateStyle: 'medium', timeStyle: 'short' }).format(new Date(oldest));
  return `${stale.length} ${stale.length === 1 ? 'inbox is' : 'inboxes are'} out of date (${stale.map(folder => folder.accountId).join(', ')}), last refreshed ${since}.`;
}

// Name open dialogs by kind and server only; titles can contain account names.
function describeWindows(tree, log) {
  const kinds = [...tree.matchAll(/^\s*0x\w+ "(.*)": \("([^"]*)" "[^"]*"\)\s+(\d+)x/gm)]
    .filter(([, , name, width]) => name !== 'Mail' && Number(width) > 10)
    .map(([, title]) => /^Authentication Required/.test(title) ? 'password request' : /^Alert/.test(title) ? 'alert'
      : /credentials|sign.?in|log.?in/i.test(title) ? 'sign-in' : 'other');
  if (!kinds.length) return '';
  let pending = null;
  for (const [, state, server] of log.matchAll(/mail\.asyncprompter: "?(Running prompt|Finished running prompter) for ([^\s"]*)/g)) {
    pending = state === 'Running prompt' ? server : null;
  }
  const host = pending?.match(/^[a-z]+:\/\/([A-Za-z0-9.-]+)/)?.[1];
  return `Open window in the mail client: ${kinds.join(', ')}${pending === null ? '' : ` (waiting for ${host || 'an unnamed server'})`}.`;
}

// Run a command on the private display of the mail client.
async function onDisplay(command, args) {
  const pids = (await fs.readFile(`/sys/fs/cgroup${await unit('ControlGroup')}/cgroup.procs`, 'utf8')).trim().split('\n');
  for (const pid of pids) {
    const environment = Object.fromEntries((await fs.readFile(`/proc/${pid}/environ`, 'utf8').catch(() => ''))
      .split('\0').map(line => [line.slice(0, line.indexOf('=')), line.slice(line.indexOf('=') + 1)]));
    if (!environment.XAUTHORITY?.includes('/agent-mail/xvfb-run.')) continue;
    return (await execFile(command, args, { timeout: 10000,
      env: { ...process.env, DISPLAY: environment.DISPLAY, XAUTHORITY: environment.XAUTHORITY } })).stdout;
  }
  throw new Error('The mail client has no display.');
}

const unit = async property => (await execFile('systemctl',
  ['--user', 'show', 'agent-mail.service', '-p', property, '--value'])).stdout.trim();

async function openWindows() {
  try {
    const { stdout: log } = await execFile('journalctl', ['--user', '-o', 'cat', '--no-pager', '-g', 'mail.asyncprompter',
      `_SYSTEMD_INVOCATION_ID=${await unit('InvocationID')}`], { timeout: 20000, maxBuffer: 16 * 1024 * 1024 }).catch(() => ({ stdout: '' }));
    return describeWindows(await onDisplay('xwininfo', ['-root', '-tree']), log);
  } catch { return ''; } // The refresh result matters more than this hint.
}

// An alert only reports something and has a single OK button in its lower right
// corner. A password request on top of it must stay: cancelling one turns calendars off.
function alertButton(tree) {
  const top = tree.split('\n').find(line => /^\s*0x\w+ ".*": \("Thunderbird" /.test(line));
  const match = top?.match(/"Alert": .*?(\d+)x(\d+)\+-?\d+\+-?\d+\s+\+(\d+)\+(\d+)\s*$/);
  if (!match) return null;
  const [width, height, x, y] = match.slice(1).map(Number);
  return [x + width - 56, y + height - 28];
}

// Microsoft sometimes refuses a valid sign-in once. The client then waits for
// someone to confirm an alert before it tries again. Every refused connection
// brings its own alert a few seconds later, so wait until no more appear.
async function closeAlerts() {
  try {
    let closed = 0;
    for (let quiet = 0, round = 0; quiet < 4 && round < 20; round++) {
      const button = alertButton(await onDisplay('xwininfo', ['-root', '-tree']));
      quiet = button ? 0 : quiet + 1;
      if (button) {
        await onDisplay('python3', [path.join(__dirname, 'agent-mail-click.py'), ...button.map(String)]);
        closed++;
      }
      await sleep(3000);
    }
    if (closed) console.log(`Closed ${closed} alert${closed === 1 ? '' : 's'} in the mail client.`);
  } catch { /* The next attempt shows whether it mattered. */ }
}

async function refreshInboxes({ call, restart, closeAlerts = async () => {}, file = defaultFile, pause = sleep, now = Date.now }) {
  const freshness = await readFreshness(file);
  const store = async () => {
    await fs.mkdir(path.dirname(file), { recursive: true, mode: 0o700 });
    await fs.writeFile(`${file}.tmp`, JSON.stringify(freshness), { mode: 0o600 });
    await fs.rename(`${file}.tmp`, file);
  };
  let allFailed;
  const failed = async () => {
    const folders = (await call('listFolders', { format: 'objects' })).filter(folder => folder.type === 'inbox');
    if (!folders.length) throw new Error('Thunderbird lists no inboxes yet.');
    const results = await Promise.all(folders.map(async folder => {
      try {
        const result = await call('refreshFolder', { folderPath: folder.path, timeoutMs: 20000 });
        return result.success === true && (result.updateConfirmed === true || result.localStore === true);
      } catch { return false; }
    }));
    folders.forEach((folder, index) => { if (results[index]) freshness.folders[folder.path] = new Date(now()).toISOString(); });
    allFailed = !results.includes(true);
    return folders.filter((_, index) => !results[index]).map(folder => folder.accountId);
  };
  const attempt = async tries => {
    let outcome;
    for (let i = 0; i < tries; i++) {
      if (i) { await closeAlerts(); await pause(10000); }
      try { outcome = await failed(); } catch { outcome = ['client']; allFailed = true; }
      if (!outcome.length) break;
    }
    return outcome;
  };
  let remaining = await attempt(3);
  let restarted = false;
  if (remaining.length && !(now() - Date.parse(freshness.restartedAt) < RESTART_INTERVAL[allFailed ? 'all' : 'some'])) {
    restarted = true;
    freshness.restartedAt = new Date(now()).toISOString();
    await store(); // Keep the limit even if this run is interrupted.
    await restart();
    await pause(10000);
    remaining = await attempt(3);
  }
  await store();
  return { failed: remaining, restarted };
}

module.exports = { refreshInboxes, describeWindows, alertButton, readFreshness, staleFolders, describeStale };
if (require.main === module) {
  const { call } = require('./agent-mail.cjs');
  const restart = async () => {
    const windows = await openWindows();
    if (windows) console.error(windows);
    await execFile('systemctl', ['--user', 'restart', 'agent-mail.service'], { timeout: 60000 });
  };
  refreshInboxes({ call, restart, closeAlerts }).then(async ({ failed, restarted }) => {
    if (restarted) console.log('Mail could not be refreshed; restarted agent-mail.service.');
    if (failed.length) {
      console.error(`Still not refreshed: ${failed.join(', ')}. ${await openWindows()}`.trim());
      process.exitCode = 1;
      await closeAlerts(); // Let the client retry on its own until the next run.
    }
    if (!failed.length) console.log('All inboxes refreshed.');
  }).catch(error => { console.error(`Mail refresh failed: ${error.message}`); process.exitCode = 1; });
}
