#!/usr/bin/env node
import {openSync, fstatSync, readFileSync, closeSync, constants} from 'node:fs';
import {spawnSync} from 'node:child_process';
import {pathToFileURL} from 'node:url';

// Only the operator's fresh, exact-run permit may admit this one native job.
export function admitsPilot(env, permit, now = Date.now()) {
  return permit?.schemaVersion === 1 &&
    Object.keys(permit).sort().join(',') === 'expiresAt,head,runId,schemaVersion' &&
    /^[1-9][0-9]{0,19}$/.test(permit.runId ?? '') &&
    /^[a-f0-9]{40}$/.test(permit.head ?? '') &&
    Number.isSafeInteger(permit.expiresAt) && permit.expiresAt > now &&
    permit.expiresAt <= now + 60 * 60 * 1000 &&
    env.GITHUB_REPOSITORY === 'juangcarmona/herd' &&
    env.GITHUB_REPOSITORY_ID === '1491140602' &&
    env.GITHUB_ACTOR === 'juangcarmona' && env.GITHUB_ACTOR_ID === '2834629' &&
    env.GITHUB_EVENT_NAME === 'workflow_dispatch' && env.GITHUB_JOB === 'deliver' &&
    env.GITHUB_WORKFLOW_REF === 'juangcarmona/herd/.github/workflows/lighthouse-sdlc-unattended.yml@refs/heads/main' &&
    env.GITHUB_RUN_ATTEMPT === '1' && env.GITHUB_RUN_ID === permit.runId &&
    env.GITHUB_SHA === permit.head;
}

export function readPermit(path) {
  let fd;
  try {
    fd = openSync(path, constants.O_RDONLY | constants.O_NOFOLLOW);
    const stat = fstatSync(fd);
    if (!stat.isFile() || stat.uid !== process.getuid() ||
      (stat.mode & 0o777) !== 0o600 || stat.size > 1024) return undefined;
    return JSON.parse(readFileSync(fd, 'utf8'));
  } catch { return undefined; }
  finally { if (fd !== undefined) closeSync(fd); }
}

function main() {
  const hooks = '/home/juan/.local/share/lighthouse-runtime/job-hooks';
  const permit = readPermit('/home/juan/.local/share/lighthouse-runtime/herd-pilot/permit.json');
  if (admitsPilot(process.env, permit)) {
    console.log('Operator exact-run Herd pilot permit accepted; other runners retain the shared pause.');
    return;
  }
  const result = spawnSync('/bin/bash', [hooks + '/job-start.sh'], {stdio: 'inherit'});
  process.exitCode = result.status ?? 1;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) main();
