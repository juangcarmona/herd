import { execFileSync, spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';

// Scan the candidate source inventory, including new files, rather than private
// ignored operator state, dependencies or generated builds. Never print secrets.
const paths = execFileSync('git', ['ls-files', '-z', '--cached', '--others', '--exclude-standard'], { encoding: 'utf8' })
  .split('\0').filter(path => path && existsSync(path));
if (!paths.length) throw new Error('No candidate source files to scan.');
for (let offset = 0; offset < paths.length; offset += 100) {
  const result = spawnSync('node_modules/.bin/secretlint', ['--no-gitignore', '--no-glob', '--', ...paths.slice(offset, offset + 100)], { stdio: 'inherit' });
  if (result.error) throw result.error;
  if (result.status !== 0) process.exit(result.status ?? 1);
}
console.log(`Secretlint passed for ${paths.length} candidate source files; ignored state and history were not inspected.`);
