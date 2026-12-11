import assert from 'node:assert/strict';
import {admitsPilot, readPermit} from '../deploy/factory/herd-pilot-admission.mjs';
import {readFile, mkdtemp, writeFile, chmod, symlink, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {validateImplementationPolicy, withinScope} from '../node_modules/@juangcarmona/lighthouse-sdlc/src/implementation.mjs';
import {validateUnattendedPolicy, unattendedImplementationPolicy} from '../node_modules/@juangcarmona/lighthouse-sdlc/src/unattended.mjs';
import {verificationIntegrity} from '../node_modules/@juangcarmona/lighthouse-sdlc/src/verification-integrity.mjs';
import {validateEnvironment} from '../node_modules/@juangcarmona/lighthouse-sdlc/src/execution-environment.mjs';
import {validateGithubProfile} from '../node_modules/@juangcarmona/lighthouse-sdlc/src/github-profile.mjs';

const read = async name => JSON.parse(await readFile(new URL('../.lighthouse/' + name, import.meta.url), 'utf8'));
const implementation = (await read('implement.json')).defaults;
validateImplementationPolicy(implementation, 7);
validateEnvironment(await read('environment.json'));
assert.deepEqual(validateGithubProfile(await read('github.json')), []);
const policy = await read('unattended.json');
// Validate the declared lane independently of activation, then exercise the real
// provider's disabled-admission path. Neither operation creates an engine run.
validateUnattendedPolicy({...policy, enabled: true}, 'ff');
assert.throws(() => validateUnattendedPolicy({...policy, enabled: false}, 'ff'), /disabled/);
assert.equal(policy.merge, false, 'Native integration remains outside this pilot.');
assert.deepEqual(policy.paths, ['docs/operations/investigations.md']);
assert.deepEqual(implementation.paths, policy.paths);
assert.deepEqual(implementation.checks, [['bash', '-lc', 'npm ci --ignore-scripts --no-audit --no-fund && ./run/check.sh']]);
for (const path of ['run/', 'deploy/', 'tests/', 'scripts/', 'src/', '.github/', '.lighthouse/', '.agents/', '.product/', 'openspec/config.yaml', 'openspec/specs/', 'openspec/changes/archive/', 'docs/product/', 'package.json', 'package-lock.json', 'Herd.slnx', 'global.json']) {
  assert(implementation.verification.paths.includes(path), 'Protect verification input: ' + path);
}
assert.deepEqual(implementation.verification.corrections, {});
// Exercise the effective FF policy, including the proposal scope added by the
// provider. Canonical verification inputs must remain immutable.
const effective = unattendedImplementationPolicy(implementation, {...policy, enabled: true}, 7, 'ff');
const file = content => ({mode: '100644', content: Buffer.from(content)});
const before = new Map(implementation.verification.paths.filter(path => !path.endsWith('/'))
  .map(path => [path, file('baseline')]));
before.set('openspec/specs/engineering-foundation/spec.md', file('canonical'));
before.set('openspec/changes/archive/accepted/tasks.md', file('history'));
const proposalPath = 'openspec/changes/issue-7-proposal/tasks.md';
assert(withinScope(proposalPath, effective));
const after = new Map(before).set(proposalPath, file('new proposal'));
assert.equal(verificationIntegrity(before, after, effective, 7).status, 'passed');
for (const path of ['openspec/config.yaml', 'openspec/specs/engineering-foundation/spec.md',
  'openspec/changes/archive/accepted/tasks.md', 'run/check.sh']) {
  assert(!withinScope(path, effective), 'Deny write scope: ' + path);
  assert.throws(() => verificationIntegrity(before, new Map(after).set(path, file('tampered')),
    effective, 7), /Verification inputs changed/);
}
const models = await read('models.json');
assert.notEqual(models.profiles.build.model, models.profiles[policy.reviewerProfile].model,
  'Declared producer and reviewer must differ; the provider also checks resolved execution identities.');
console.log(JSON.stringify({nativePolicyValidation: true, unattendedPolicyEnabled: policy.enabled,
  nativeMergeEnabled: policy.merge, declaredModelsDiffer: true, providerAccess: 'unverified', providerCalls: 0}));

// A Herd-only exception cannot broaden the shared stop to other jobs or revisions.
const now = 1800000000000;
const permit = {schemaVersion: 1, runId: '123', head: 'a'.repeat(40), expiresAt: now + 600000};
const env = {GITHUB_REPOSITORY: 'juangcarmona/herd', GITHUB_REPOSITORY_ID: '1491140602',
  GITHUB_ACTOR: 'juangcarmona', GITHUB_ACTOR_ID: '2834629', GITHUB_EVENT_NAME: 'workflow_dispatch',
  GITHUB_JOB: 'deliver', GITHUB_RUN_ATTEMPT: '1', GITHUB_RUN_ID: '123', GITHUB_SHA: permit.head,
  GITHUB_WORKFLOW_REF: 'juangcarmona/herd/.github/workflows/lighthouse-sdlc-unattended.yml@refs/heads/main'};
assert.equal(admitsPilot(env, permit, now), true);
for (const key of Object.keys(env)) {
  assert.equal(admitsPilot({...env, [key]: 'different'}, permit, now), false, key);
  const missing = {...env}; delete missing[key];
  assert.equal(admitsPilot(missing, permit, now), false, 'Missing ' + key);
}
for (const invalid of [undefined, {}, {...permit, extra: true}, {...permit, schemaVersion: 2},
  {...permit, runId: '0'}, {...permit, head: 'bad'}, {...permit, expiresAt: now},
  {...permit, expiresAt: now + 3600001}, {...permit, expiresAt: now + 0.5}]) {
  assert.equal(admitsPilot(env, invalid, now), false);
}
console.log('PASS: exact-run Herd admission rejects changed or missing identity, revision and expiry.');

const privateDirectory = await mkdtemp(join(tmpdir(), 'herd-admission-'));
try {
  const path = join(privateDirectory, 'permit.json');
  await writeFile(path, JSON.stringify(permit), {mode: 0o600});
  assert.deepEqual(readPermit(path), permit);
  await symlink(path, join(privateDirectory, 'link'));
  assert.equal(readPermit(join(privateDirectory, 'link')), undefined);
  await chmod(path, 0o644);
  assert.equal(readPermit(path), undefined);
  await chmod(path, 0o600);
  await writeFile(path, '{invalid');
  assert.equal(readPermit(path), undefined);
  await writeFile(path, 'x'.repeat(1025));
  assert.equal(readPermit(path), undefined);
  assert.equal(readPermit(privateDirectory), undefined);
  assert.equal(readPermit(join(privateDirectory, 'missing')), undefined);
} finally { await rm(privateDirectory, {recursive: true, force: true}); }
console.log('PASS: private permit rejects symlinks, public permissions and malformed or oversized data.');
