import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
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
if (!policy.enabled) assert.throws(() => validateUnattendedPolicy(policy, 'ff'), /disabled/);
assert.equal(policy.merge, false, 'Native integration remains outside this pilot.');
assert.deepEqual(policy.paths, ['docs/operations/investigations.md']);
assert.deepEqual(implementation.paths, policy.paths);
assert.deepEqual(implementation.checks, [['bash', '-lc', 'npm ci --ignore-scripts --no-audit --no-fund && ./run/check.sh']]);
for (const path of ['run/', 'tests/', 'scripts/', 'src/', '.github/', '.lighthouse/', '.agents/', '.product/', 'openspec/config.yaml', 'openspec/specs/', 'openspec/changes/archive/', 'docs/product/', 'package.json', 'package-lock.json', 'Herd.slnx', 'global.json']) {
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
console.log(JSON.stringify({nativePolicyValidation: true, executionEnabled: policy.enabled,
  nativeMergeEnabled: policy.merge, declaredModelsDiffer: true, providerAccess: 'unverified', providerCalls: 0}));
