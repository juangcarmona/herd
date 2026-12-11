import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {validateImplementationPolicy} from '../node_modules/@juangcarmona/lighthouse-sdlc/src/implementation.mjs';
import {validateUnattendedPolicy} from '../node_modules/@juangcarmona/lighthouse-sdlc/src/unattended.mjs';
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
for (const path of ['run/', 'tests/', 'scripts/', 'src/', '.github/', '.lighthouse/', '.agents/', '.product/', 'openspec/', 'docs/product/', 'package.json', 'package-lock.json', 'Herd.slnx', 'global.json']) {
  assert(implementation.verification.paths.includes(path), 'Protect verification input: ' + path);
}
assert.deepEqual(implementation.verification.corrections, {});
const models = await read('models.json');
assert.notEqual(models.profiles.build.model, models.profiles[policy.reviewerProfile].model,
  'Declared producer and reviewer must differ; the provider also checks resolved execution identities.');
console.log(JSON.stringify({nativePolicyValidation: true, executionEnabled: policy.enabled,
  nativeMergeEnabled: policy.merge, declaredModelsDiffer: true, providerAccess: 'unverified', providerCalls: 0}));
