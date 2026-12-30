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

async function refreshInboxes({ call, restart, file = defaultFile, pause = sleep, now = Date.now }) {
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
      if (i) await pause(10000);
      try { outcome = await failed(); } catch { outcome = ['client']; allFailed = true; }
      if (!outcome.length) break;
    }
    return outcome;
  };
  let remaining = await attempt(2);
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

module.exports = { refreshInboxes, readFreshness, staleFolders, describeStale };
if (require.main === module) {
  const { call } = require('./agent-mail.cjs');
  const restart = () => execFile('systemctl', ['--user', 'restart', 'agent-mail.service'], { timeout: 60000 });
  refreshInboxes({ call, restart }).then(({ failed, restarted }) => {
    if (restarted) console.log('Mail could not be refreshed; restarted agent-mail.service.');
    if (failed.length) { console.error(`Still not refreshed: ${failed.join(', ')}.`); process.exitCode = 1; }
    else console.log('All inboxes refreshed.');
  }).catch(error => { console.error(`Mail refresh failed: ${error.message}`); process.exitCode = 1; });
}
