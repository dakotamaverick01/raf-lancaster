// Hand-back check for AI helpers.  Usage:  node tools/check.mjs NEON-001
// Compares your changes with main and checks the rules in AGENTS.md. Prints PASS or FAIL.
import { execSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const MAX_JS_BYTES = 15 * 1024;
const MAX_ASSET_BYTES = 2 * 1024 * 1024;
const IMPORT_OK = /^(three|three\/addons\/.+|\.{1,2}\/.+)$/;

const id = process.argv[2];
const problems = [];
const sh = (cmd) => { try { return execSync(cmd, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim(); } catch { return ''; } };

// 1. Which files changed compared with main (committed and uncommitted)?
const base = sh('git merge-base HEAD origin/main') || sh('git merge-base HEAD main');
const changed = new Set([
  ...sh(`git diff --name-only ${base}`).split('\n'),
  ...sh('git ls-files --others --exclude-standard').split('\n'),
].filter(Boolean));

// 2. Allowed files from the brief ("- `path`" lines under "Allowed files"; a trailing * = folder).
if (id) {
  const briefFile = fs.readdirSync('briefs').find((f) => f.toUpperCase().startsWith(id.toUpperCase()));
  if (!briefFile) problems.push(`No brief found for ${id} in briefs/`);
  else {
    const text = fs.readFileSync(path.join('briefs', briefFile), 'utf8');
    const section = text.split(/^##\s+Allowed files/im)[1]?.split(/^##\s/m)[0] ?? '';
    const allowed = [...section.matchAll(/`([^`]+)`/g)].map((m) => m[1]);
    for (const f of changed) {
      const ok = allowed.some((a) => (a.endsWith('*') ? f.startsWith(a.slice(0, -1)) : f === a));
      if (!ok) problems.push(`Changed a file the brief doesn't allow: ${f}`);
    }
  }
} else problems.push('Give your brief id, e.g.  node tools/check.mjs NEON-001');

// 3. Per-file rules on everything changed.
for (const f of changed) {
  if (!fs.existsSync(f)) continue;
  const size = fs.statSync(f).size;
  if (f === 'package.json' || f.includes('node_modules')) problems.push(`No packages or build tools: ${f}`);
  if (f.startsWith('assets/video/') ? size > 8 * 1024 * 1024 : f.startsWith('assets/') && size > MAX_ASSET_BYTES)
    problems.push(`Asset over ${f.startsWith('assets/video/') ? 8 : 2} MB: ${f}`);
  if (f.startsWith('src/') && f.endsWith('.js')) {
    if (size > MAX_JS_BYTES) problems.push(`File over 15 KB (${(size / 1024).toFixed(1)} KB) — split it: ${f}`);
    const src = fs.readFileSync(f, 'utf8');
    for (const m of src.matchAll(/\bfrom\s+['"]([^'"]+)['"]|\bimport\s*\(\s*['"]([^'"]+)['"]/g)) {
      const spec = m[1] || m[2];
      if (!IMPORT_OK.test(spec)) problems.push(`Import not allowed in ${f}: ${spec}`);
    }
    const tmp = path.join(fs.mkdtempSync('/tmp/w7-'), 'f.mjs');   // check as an ES module
    fs.writeFileSync(tmp, src);
    if (sh(`node --check ${tmp} && echo ok`) !== 'ok') problems.push(`Syntax error: ${f}`);
  }
}

console.log(`Changed files (${changed.size}):\n  ${[...changed].join('\n  ') || '(none)'}`);
if (problems.length) {
  console.log(`\nFAIL — ${problems.length} problem(s):`);
  problems.forEach((p, i) => console.log(`  ${i + 1}. ${p}`));
  process.exit(1);
}
console.log('\nPASS');
