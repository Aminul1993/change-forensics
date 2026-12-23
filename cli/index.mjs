#!/usr/bin/env node
// change-forensics: install the blast-radius-checker, decision-archaeologist, contract-drift-auditor,
// seam-finder and blindspot-detector Agent Skills into Claude Code, Cursor, Codex, Gemini CLI, GitHub Copilot
// and OpenCode.
//
// Node.js built-ins only, so `npx change-forensics install` starts without downloading anything.

import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const SOURCE = path.join(ROOT, 'skills');
const PKG = JSON.parse(fs.readFileSync(path.join(ROOT, 'package.json'), 'utf8'));
const BIN = Object.keys(PKG.bin || {})[0] || PKG.name;

// Where each agent looks for skills. `project` is relative to the current folder, `global` to ~.
const PROVIDERS = {
  claude: {
    label: 'Claude Code', project: '.claude/skills', global: '.claude/skills',
    markers: ['.claude', 'CLAUDE.md'], globalMarkers: ['.claude'],
  },
  cursor: {
    label: 'Cursor', project: '.cursor/skills', global: '.cursor/skills',
    markers: ['.cursor', '.cursorrules'], globalMarkers: ['.cursor'],
  },
  codex: {
    label: 'Codex CLI / universal', project: '.agents/skills', global: '.agents/skills',
    markers: ['.agents', '.codex', 'AGENTS.md'], globalMarkers: ['.agents', '.codex'],
  },
  gemini: {
    label: 'Gemini CLI', project: '.gemini/skills', global: '.gemini/skills',
    markers: ['.gemini', 'GEMINI.md'], globalMarkers: ['.gemini'],
  },
  copilot: {
    label: 'GitHub Copilot', project: '.github/skills', global: '.copilot/skills',
    markers: ['.github/skills', '.github/copilot-instructions.md', '.github/instructions',
      '.github/prompts', '.github/agents'],
    globalMarkers: ['.copilot'],
  },
  opencode: {
    label: 'OpenCode', project: '.opencode/skills', global: '.config/opencode/skills',
    markers: ['.opencode', 'opencode.json', 'opencode.jsonc'], globalMarkers: ['.config/opencode'],
  },
};
const SCOPES = ['project', 'global'];

// Python test suites shipped with the skills, run by `test`.
const SUITES = [
  { skill: 'blast-radius-checker', dir: 'scripts', file: 'test_blast_graph.py' },
  { skill: 'decision-archaeologist', dir: 'scripts', file: 'test_git_trail.py', git: true },
  { skill: 'decision-archaeologist', dir: 'evals', file: 'test_fixture.py', git: true },
  { skill: 'contract-drift-auditor', dir: 'scripts', file: 'test_drift_scan.py' },
  { skill: 'contract-drift-auditor', dir: 'evals', file: 'test_fixture.py' },
  { skill: 'seam-finder', dir: 'scripts', file: 'test_seam_map.py' },
  { skill: 'seam-finder', dir: 'evals', file: 'test_fixture.py' },
  { skill: 'blindspot-detector', dir: 'scripts', file: 'test_telemetry_audit.py' },
  { skill: 'blindspot-detector', dir: 'evals', file: 'test_fixture.py' },
];

// The helper script each skill bundles, named in install and doctor messages.
const HELPERS = 'blast_graph.py, git_trail.py, drift_scan.py, seam_map.py, telemetry_audit.py';

// Never copied or compared: caches, OS files and VCS folders. (skillFiles also skips evals/results/.)
const JUNK = new Set(['__pycache__', '.pytest_cache', '.mypy_cache', '.DS_Store', 'Thumbs.db',
  'node_modules', '.git']);

const HELP = `${BIN} ${PKG.version}: ${PKG.description}

Usage: npx ${BIN} <command> [options]

Commands
  install   Copy the skills into your agents' skill folders
  update    Refresh skills that are already installed
  doctor    Check installed skills, their frontmatter, Python 3 and git
  test      Run the bundled Python test suites
  help      Show this help

Options
  --providers=<list>  ${Object.keys(PROVIDERS).join(',')} or all
                      (default: detect agent folders here and ask)
  --scope=<scope>     project (folders under the current directory) or global (~)
  --skills=<list>     Only these skills (default: all bundled skills)
  --include-evals     Also copy each skill's evals/ folder (left out by default)
  --force             install: replace copies that already exist
  --dry-run           install/update: show what would change, write nothing
  -y, --yes           Accept detected defaults instead of asking
  -v, --verbose       test: verbose unittest output
  --version           Print the version

Examples
  npx ${BIN} install
  npx ${BIN} install --providers=claude,cursor --scope=project
  npx ${BIN} install --providers=all --scope=global --force
  npx ${BIN} update
  npx ${BIN} doctor
`;

// ------------------------------------------------------------------------------------- output

const useColor = process.stdout.isTTY && !process.env.NO_COLOR && process.env.TERM !== 'dumb';
const paint = (code) => (s) => (useColor ? `\x1b[${code}m${s}\x1b[0m` : String(s));
const bold = paint('1');
const dim = paint('2');
const green = paint('32');
const yellow = paint('33');
const red = paint('31');
const TAG = { ok: green('[ok]  '), warn: yellow('[warn]'), fail: red('[fail]'), info: dim('[info]') };

class UsageError extends Error {}

function shown(p) {
  const rel = path.relative(process.cwd(), p);
  if (rel && !rel.startsWith('..') && !path.isAbsolute(rel)) return rel;
  const home = os.homedir();
  const fromHome = path.relative(home, p);
  if (!fromHome.startsWith('..') && !path.isAbsolute(fromHome)) return path.join('~', fromHome);
  return p;
}

// ------------------------------------------------------------------------------------ options

const VALUE_OPTIONS = new Set(['providers', 'scope', 'skills']);
const FLAG_OPTIONS = new Set(['force', 'include-evals', 'dry-run', 'yes', 'verbose', 'help', 'version']);
const SHORT = { '-y': 'yes', '-v': 'verbose', '-h': 'help' };

function parseArgs(argv) {
  const opts = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (SHORT[arg]) { opts[SHORT[arg]] = true; continue; }
    const m = /^--([a-z-]+)(?:=(.*))?$/.exec(arg);
    if (!m) {
      if (arg.startsWith('-')) throw new UsageError(`Unknown option ${arg}`);
      opts._.push(arg);
      continue;
    }
    const [, key, inline] = m;
    if (VALUE_OPTIONS.has(key)) {
      const value = inline ?? argv[++i];
      if (!value || value.startsWith('-')) throw new UsageError(`--${key} needs a value`);
      opts[key] = value;
    } else if (FLAG_OPTIONS.has(key)) {
      if (inline !== undefined) throw new UsageError(`--${key} takes no value`);
      opts[key] = true;
    } else {
      throw new UsageError(`Unknown option --${key}`);
    }
  }
  return opts;
}

function splitList(value) {
  return String(value).split(',').map((s) => s.trim().toLowerCase()).filter(Boolean);
}

function parseProviders(value) {
  const names = splitList(value);
  if (names.includes('all')) return Object.keys(PROVIDERS);
  const unknown = names.filter((n) => !PROVIDERS[n]);
  if (unknown.length) {
    throw new UsageError(`Unknown provider ${unknown.join(', ')}. Choose from ${Object.keys(PROVIDERS).join(', ')}, all`);
  }
  if (!names.length) throw new UsageError('--providers is empty');
  return [...new Set(names)];
}

function parseScope(value) {
  if (!SCOPES.includes(value)) throw new UsageError(`--scope must be project or global, not "${value}"`);
  return value;
}

function selectSkills(value) {
  const all = bundledSkills();
  if (!value) return all;
  const names = splitList(value);
  const unknown = names.filter((n) => !all.includes(n));
  if (unknown.length) throw new UsageError(`Unknown skill ${unknown.join(', ')}. Bundled: ${all.join(', ')}`);
  return names;
}

// ------------------------------------------------------------------------------------- skills

function bundledSkills() {
  if (!fs.existsSync(SOURCE)) throw new Error(`No skills/ folder next to the CLI (${SOURCE})`);
  return fs.readdirSync(SOURCE, { withFileTypes: true })
    .filter((d) => d.isDirectory() && fs.existsSync(path.join(SOURCE, d.name, 'SKILL.md')))
    .map((d) => d.name)
    .sort();
}

function skillRoot(provider, scope) {
  const base = scope === 'global' ? os.homedir() : process.cwd();
  return path.join(base, PROVIDERS[provider][scope]);
}

// Relative paths of the files that make up one copy of a skill, sorted.
function skillFiles(dir, includeEvals) {
  const out = [];
  (function walk(rel) {
    for (const entry of fs.readdirSync(path.join(dir, rel), { withFileTypes: true })) {
      const child = rel ? path.join(rel, entry.name) : entry.name;
      if (JUNK.has(entry.name) || entry.name.endsWith('.pyc')) continue;
      if (!rel && entry.name === 'evals' && !includeEvals) continue;
      if (rel === 'evals' && entry.name === 'results') continue; // `claude plugin eval` output
      if (entry.isDirectory()) walk(child);
      else if (entry.isFile()) out.push(child);
    }
  })('');
  return out.sort();
}

function sameContents(srcDir, destDir, includeEvals) {
  const a = skillFiles(srcDir, includeEvals);
  const b = skillFiles(destDir, includeEvals);
  if (a.length !== b.length || a.some((f, i) => f !== b[i])) return false;
  return a.every((f) => fs.readFileSync(path.join(srcDir, f)).equals(fs.readFileSync(path.join(destDir, f))));
}

function removePath(p) {
  const stat = fs.lstatSync(p, { throwIfNoEntry: false });
  if (!stat) return;
  if (stat.isSymbolicLink() || stat.isFile()) fs.unlinkSync(p); // never follow a link
  else fs.rmSync(p, { recursive: true, force: true });
}

// Copies into a staging folder first and moves the old copy aside until the new one is in place, so a
// failed copy (on Windows, antivirus often blocks a rename for a moment) leaves the old copy as it was.
function copySkill(name, destRoot, includeEvals) {
  const src = path.join(SOURCE, name);
  const dest = path.join(destRoot, name);
  const staging = path.join(destRoot, `.${name}.tmp-${process.pid}`);
  const old = path.join(destRoot, `.${name}.old-${process.pid}`);
  const exists = (p) => !!fs.lstatSync(p, { throwIfNoEntry: false });
  const files = skillFiles(src, includeEvals);
  removePath(staging);
  removePath(old);
  try {
    for (const rel of files) {
      fs.mkdirSync(path.dirname(path.join(staging, rel)), { recursive: true });
      fs.copyFileSync(path.join(src, rel), path.join(staging, rel));
    }
    if (exists(dest)) fs.renameSync(dest, old);
    try {
      fs.renameSync(staging, dest);
    } catch (err) {
      if (exists(old)) fs.renameSync(old, dest);
      throw err;
    }
  } catch (err) {
    removePath(staging);
    throw err;
  }
  try {
    removePath(old);
  } catch (err) {
    console.log(`  ${TAG.warn} could not remove the old copy ${shown(old)} (${err.code || err.message}); delete it by hand`);
  }
  return files.length;
}

// Is `dir` one of our skills? Checks the SKILL.md frontmatter name, not just the folder name.
function isOurSkill(dir, name) {
  const file = path.join(dir, 'SKILL.md');
  if (!fs.existsSync(file)) return false;
  return parseFrontmatter(fs.readFileSync(file, 'utf8')).fields?.name === name;
}

// --------------------------------------------------------------------------------- frontmatter

// A small reader for the flat `key: value` YAML that SKILL.md frontmatter uses. It flags the
// mistakes that make real YAML parsers reject a skill, such as an unquoted ": " in a value.
function parseFrontmatter(text) {
  const m = /^---[ \t]*\r?\n([\s\S]*?)\r?\n---[ \t]*(?:\r?\n|$)/.exec(text.replace(/^\uFEFF/, ''));
  if (!m) return { errors: ['SKILL.md does not start with a --- frontmatter block'] };
  const fields = {};
  const errors = [];
  const lines = m[1].split(/\r?\n/);
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (!line.trim() || /^\s*#/.test(line)) continue;
    if (/^\s/.test(line)) continue; // belongs to a nested or block value
    const kv = /^([A-Za-z0-9_-]+):(?:[ \t]+(.*))?$/.exec(line);
    if (!kv) { errors.push(`frontmatter line ${i + 2} is not "key: value"`); continue; }
    const key = kv[1];
    const raw = (kv[2] || '').trim();
    let value = raw;
    if (/^[|>][+-]?$/.test(raw)) {
      const block = [];
      while (i + 1 < lines.length && (/^\s/.test(lines[i + 1]) || !lines[i + 1].trim())) block.push(lines[++i].trim());
      value = block.join(raw.startsWith('|') ? '\n' : ' ').trim();
    } else if (raw.startsWith('"')) {
      try { value = JSON.parse(raw); } catch { errors.push(`${key}: double-quoted value is not closed or has a bad escape`); }
    } else if (raw.startsWith("'")) {
      if (raw.length < 2 || !raw.endsWith("'")) errors.push(`${key}: single-quoted value is not closed`);
      value = raw.slice(1, -1).replace(/''/g, "'");
    } else if (raw) {
      if (/:\s/.test(raw)) errors.push(`${key}: unquoted value contains ": ", which YAML rejects; quote the value`);
      if (/\s#/.test(raw)) errors.push(`${key}: unquoted value contains " #", which YAML reads as a comment; quote the value`);
      if (/^[[\]{}*&!%@`]/.test(raw)) errors.push(`${key}: unquoted value starts with a YAML indicator "${raw[0]}"; quote the value`);
    }
    if (key in fields) errors.push(`duplicate key "${key}"`);
    fields[key] = value;
  }
  return { fields, errors, body: text.slice(m[0].length) };
}

// Problems with one copy of a skill: frontmatter rules from the Agent Skills spec, plus any
// references/ or scripts/ file that SKILL.md mentions but the folder lacks.
function checkSkill(dir, expectedName) {
  const problems = [];
  const file = path.join(dir, 'SKILL.md');
  if (!fs.existsSync(file)) return { problems: ['SKILL.md is missing'] };
  const { fields, errors, body } = parseFrontmatter(fs.readFileSync(file, 'utf8'));
  problems.push(...errors);
  if (!fields) return { problems };
  const { name, description } = fields;
  if (!name) problems.push('frontmatter has no name');
  else {
    if (name.length > 64 || !/^[a-z0-9]+(-[a-z0-9]+)*$/.test(name)) {
      problems.push(`name "${name}" must be 1-64 lowercase letters, digits and single hyphens`);
    }
    if (name !== expectedName) problems.push(`name "${name}" does not match its folder "${expectedName}"`);
  }
  if (!description) problems.push('frontmatter has no description');
  else if (description.length > 1024) problems.push(`description is ${description.length} characters; the limit is 1024`);
  const mentioned = new Set((body || '').match(/\b(?:references|scripts|assets)\/[\w.-]+(?:\/[\w.-]+)*/g) || []);
  for (const rel of mentioned) {
    if (!fs.existsSync(path.join(dir, rel.replace(/[.,;:]+$/, '')))) problems.push(`SKILL.md mentions ${rel}, which is missing`);
  }
  return { problems, mentioned: mentioned.size, description: description || '' };
}

// ------------------------------------------------------------------------------------ runtime

function run(cmd, args, options = {}) {
  return spawnSync(cmd, args, { encoding: 'utf8', windowsHide: true, ...options });
}

// Every way of starting Python this platform offers, and what each one actually runs.
function probePythons() {
  const candidates = [['python3'], ['python']];
  if (process.platform === 'win32') candidates.push(['py', '-3']);
  return candidates.map(([cmd, ...pre]) => {
    const r = run(cmd, [...pre, '--version']);
    const text = `${r.stdout || ''}${r.stderr || ''}`.trim();
    const m = /Python (\d+)\.(\d+)\.(\d+)/.exec(text);
    const ok = !r.error && r.status === 0 && !!m && Number(m[1]) === 3 && Number(m[2]) >= 8;
    const why = r.error ? 'not found on PATH' : m ? `${m[0]} is older than 3.8` : (text.split(/\r?\n/)[0] || `exit code ${r.status}`);
    return { cmd, pre, label: [cmd, ...pre].join(' '), ok, version: m ? m[0] : null, why };
  });
}

function findPython() {
  return probePythons().find((p) => p.ok) || null;
}

function gitVersion() {
  const r = run('git', ['--version']);
  return !r.error && r.status === 0 ? r.stdout.trim().replace(/^git version /, '') : null;
}

// ---------------------------------------------------------------------------------- prompting

async function ask(question) {
  const { createInterface } = await import('node:readline/promises');
  const rl = createInterface({ input: process.stdin, output: process.stdout });
  rl.on('SIGINT', () => {
    rl.close();
    process.stdout.write('\nCancelled; nothing was installed.\n');
    process.exit(130);
  });
  try {
    return (await rl.question(question)).trim();
  } finally {
    rl.close();
  }
}

function detectProviders(scope) {
  const base = scope === 'global' ? os.homedir() : process.cwd();
  return Object.entries(PROVIDERS)
    .filter(([, p]) => (scope === 'global' ? p.globalMarkers : p.markers).some((m) => fs.existsSync(path.join(base, m))))
    .map(([key]) => key);
}

async function chooseTargets(opts) {
  const interactive = process.stdin.isTTY && process.stdout.isTTY && !opts.yes;
  let scope = opts.scope ? parseScope(opts.scope) : null;
  if (!scope) {
    if (!interactive) scope = 'project';
    else {
      const answer = (await ask(`Install into this project (${shown(process.cwd()) || '.'}) or globally (~)? [P/g] `)).toLowerCase();
      scope = answer.startsWith('g') ? 'global' : 'project';
    }
  }
  if (opts.providers) return { scope, providers: parseProviders(opts.providers) };

  const detected = detectProviders(scope);
  if (!interactive) {
    if (detected.length) {
      console.log(`Detected ${detected.map((k) => PROVIDERS[k].label).join(', ')}.`);
      return { scope, providers: detected };
    }
    throw new UsageError(`No agent folders found in ${scope === 'global' ? '~' : 'this folder'}. `
      + `Pass --providers=${Object.keys(PROVIDERS).join(',')} (or --providers=all).`);
  }
  const keys = Object.keys(PROVIDERS);
  console.log(`\nWhich agents should get the skills? ${dim(`(${scope} scope)`)}`);
  keys.forEach((key, i) => {
    const p = PROVIDERS[key];
    const where = scope === 'global' ? path.join('~', p.global) : p.project;
    console.log(`  ${i + 1}) ${key.padEnd(9)} ${p.label.padEnd(22)} ${dim(where)}${detected.includes(key) ? green('  detected') : ''}`);
  });
  const fallback = detected.length ? detected : ['claude'];
  const answer = await ask(`Numbers or names, comma-separated, or "all" [${fallback.join(',')}]: `);
  if (!answer) return { scope, providers: fallback };
  const picked = splitList(answer).map((t) => (/^\d+$/.test(t) ? keys[Number(t) - 1] || `#${t}` : t));
  return { scope, providers: parseProviders(picked.join(',')) };
}

// ----------------------------------------------------------------------------------- commands

async function install(opts) {
  const skills = selectSkills(opts.skills);
  const includeEvals = !!opts['include-evals'];
  const { scope, providers } = await chooseTargets(opts);
  const verb = opts['dry-run'] ? 'Would install' : 'Installing';
  console.log(`\n${verb} ${skills.join(', ')} for ${providers.map((k) => PROVIDERS[k].label).join(', ')} (${scope})`
    + `${includeEvals ? ', with evals/' : ''}\n`);

  const seen = new Set();
  let installed = 0;
  let skipped = 0;
  for (const provider of providers) {
    const root = skillRoot(provider, scope);
    if (seen.has(root)) continue;
    seen.add(root);
    for (const name of skills) {
      const dest = path.join(root, name);
      if (fs.existsSync(dest) && !opts.force) {
        const current = sameContents(path.join(SOURCE, name), dest, fs.existsSync(path.join(dest, 'evals')));
        console.log(`  ${TAG.info} ${shown(dest)} already exists${current ? ' and is up to date' : `; use \`${BIN} update\` or --force`}`);
        skipped++;
        continue;
      }
      if (opts['dry-run']) {
        console.log(`  ${TAG.info} ${shown(dest)} ${dim(`(${skillFiles(path.join(SOURCE, name), includeEvals).length} files)`)}`);
        continue;
      }
      fs.mkdirSync(root, { recursive: true });
      const count = copySkill(name, root, includeEvals);
      console.log(`  ${TAG.ok} ${shown(dest)} ${dim(`(${count} files)`)}`);
      installed++;
    }
  }
  if (opts['dry-run']) return 0;
  console.log(`\n${installed} installed, ${skipped} skipped.`);
  if (installed) console.log('Restart your agent, or start a new session, so it picks up the new skills.');
  if (!findPython()) {
    console.log(`\n${TAG.warn} No Python 3.8+ on PATH. The skills still work, but their helper scripts`
      + ` (${HELPERS}) need it. Install it from https://www.python.org/downloads/`);
  }
  return 0;
}

function update(opts) {
  const skills = selectSkills(opts.skills);
  const scopes = opts.scope ? [parseScope(opts.scope)] : SCOPES;
  const providers = opts.providers ? parseProviders(opts.providers) : Object.keys(PROVIDERS);
  const seen = new Set();
  let refreshed = 0;
  let current = 0;
  for (const scope of scopes) {
    for (const provider of providers) {
      const root = skillRoot(provider, scope);
      if (seen.has(root)) continue;
      seen.add(root);
      for (const name of skills) {
        const dest = path.join(root, name);
        if (!isOurSkill(dest, name)) continue;
        const includeEvals = fs.existsSync(path.join(dest, 'evals')) || !!opts['include-evals'];
        if (!opts.force && sameContents(path.join(SOURCE, name), dest, includeEvals)) {
          console.log(`  ${TAG.ok} ${shown(dest)} is up to date`);
          current++;
          continue;
        }
        if (opts['dry-run']) {
          console.log(`  ${TAG.info} ${shown(dest)} would be refreshed`);
        } else {
          const count = copySkill(name, root, includeEvals);
          console.log(`  ${TAG.ok} ${shown(dest)} refreshed ${dim(`(${count} files)`)}`);
        }
        refreshed++;
      }
    }
  }
  if (!refreshed && !current) {
    console.log(`No installed copies found in ${scopes.join(' or ')} scope. Run \`${BIN} install\` first.`);
    return 0;
  }
  const verb = opts['dry-run'] ? 'would be refreshed' : 'refreshed';
  console.log(`\n${refreshed} ${verb}, ${current} already up to date (v${PKG.version}).`);
  return 0;
}

function doctor() {
  let failures = 0;
  let warnings = 0;
  const report = (level, text) => {
    if (level === 'fail') failures++;
    if (level === 'warn') warnings++;
    console.log(`  ${TAG[level]} ${text}`);
  };

  console.log(`${bold(`${BIN} doctor`)} ${dim(`v${PKG.version}`)}\n\n${bold('Runtime')}`);
  const nodeMajor = Number(process.versions.node.split('.')[0]);
  report(nodeMajor >= 18 ? 'ok' : 'fail', `Node.js ${process.versions.node}${nodeMajor >= 18 ? '' : ' (18 or newer is required)'}`);

  const pythons = probePythons();
  const python3 = pythons.find((p) => p.label === 'python3');
  const usable = pythons.find((p) => p.ok);
  if (python3.ok) report('ok', `python3: ${python3.version}`);
  else {
    report('warn', `python3 is not usable: ${python3.why}`);
    for (const p of pythons.filter((x) => x !== python3)) {
      report(p.ok ? 'ok' : 'info', `${p.label}: ${p.ok ? p.version : p.why}`);
    }
  }
  if (usable) {
    console.log(`         ${dim(`The helper scripts (${HELPERS}) will run with \`${usable.label}\`.`)}`);
  } else {
    report('warn', `No Python 3.8+ found. ${HELPERS} need it (all are standard-library`
      + ' only); without it the skills do those steps by hand. Install from https://www.python.org/downloads/');
  }
  const git = gitVersion();
  if (git) report('ok', `git ${git}`);
  else report('warn', 'git is not on PATH. decision-archaeologist reads git history and needs it.');

  console.log(`\n${bold('Bundled skills')} ${dim(`in ${shown(SOURCE)}`)}`);
  const skills = bundledSkills();
  if (!skills.length) report('fail', 'no skills found');
  for (const name of skills) {
    const dir = path.join(SOURCE, name);
    const { problems, mentioned } = checkSkill(dir, name);
    if (problems.length) problems.forEach((p) => report('fail', `${name}: ${p}`));
    else report('ok', `${name}: frontmatter valid, ${mentioned} referenced files present, ${skillFiles(dir, false).length} files to install`);
  }

  console.log(`\n${bold('Installed skills')}`);
  const seen = new Set();
  let found = 0;
  for (const scope of SCOPES) {
    for (const [provider, p] of Object.entries(PROVIDERS)) {
      const root = skillRoot(provider, scope);
      if (seen.has(root)) continue;
      seen.add(root);
      for (const name of skills) {
        const dest = path.join(root, name);
        if (!fs.existsSync(dest)) continue;
        found++;
        const where = `${p.label} (${scope}) ${shown(dest)}`;
        const { problems } = checkSkill(dest, name);
        if (problems.length) {
          problems.forEach((msg) => report('fail', `${where}: ${msg}`));
          continue;
        }
        const evals = fs.existsSync(path.join(dest, 'evals'));
        if (sameContents(path.join(SOURCE, name), dest, evals)) report('ok', `${where}: valid, matches v${PKG.version}`);
        else report('warn', `${where}: valid, but differs from v${PKG.version}. Run \`${BIN} update\`.`);
      }
    }
  }
  if (!found) {
    report('info', `none in ${shown(process.cwd()) || '.'} or ~. Run \`${BIN} install\`.`);
  }

  const manifest = path.join(ROOT, '.claude-plugin', 'plugin.json');
  if (fs.existsSync(manifest)) {
    console.log(`\n${bold('Plugin manifests')} ${dim(`in ${shown(path.dirname(manifest))}`)}`);
    checkManifests(report);
  }

  const summary = `${failures} failed, ${warnings} warning${warnings === 1 ? '' : 's'}`;
  console.log(`\n${failures ? red(summary) : warnings ? yellow(summary) : green(summary)}`);
  return failures ? 1 : 0;
}

// Checks the Claude Code plugin and marketplace manifests against each other, package.json and
// the skills on disk. Only runs from a clone of the repository, where the manifests exist.
function checkManifests(report) {
  const read = (rel) => {
    const file = path.join(ROOT, rel);
    if (!fs.existsSync(file)) { report('fail', `${rel} is missing`); return null; }
    try { return JSON.parse(fs.readFileSync(file, 'utf8')); } catch (err) { report('fail', `${rel}: ${err.message}`); return null; }
  };
  const plugin = read('.claude-plugin/plugin.json');
  if (plugin) {
    const issues = [];
    if (!/^[a-z0-9][a-z0-9.-]*$/.test(plugin.name || '')) issues.push('name must be kebab-case');
    if (plugin.version !== PKG.version) issues.push(`version ${plugin.version} differs from package.json ${PKG.version}`);
    const paths = [].concat(plugin.skills || []);
    for (const rel of paths) {
      if (!rel.startsWith('./')) issues.push(`skills path ${rel} must start with ./`);
      else if (!fs.existsSync(path.join(ROOT, rel, 'SKILL.md'))) issues.push(`skills path ${rel} has no SKILL.md`);
    }
    if (issues.length) issues.forEach((i) => report('fail', `plugin.json: ${i}`));
    else report('ok', `plugin.json: ${plugin.name} v${plugin.version}, skills ${paths.join(', ') || '(default ./skills/)'}`);
  }
  const market = read('.claude-plugin/marketplace.json');
  if (market && plugin) {
    const issues = [];
    if (!market.name) issues.push('name is missing');
    if (!market.owner?.name) issues.push('owner.name is missing');
    const entry = (market.plugins || []).find((e) => e.name === plugin.name);
    if (!entry) issues.push(`no plugins[] entry named ${plugin.name}`);
    else {
      if (!fs.existsSync(path.join(ROOT, entry.source || '', '.claude-plugin', 'plugin.json'))) {
        issues.push(`plugins[].source ${entry.source} does not lead to .claude-plugin/plugin.json`);
      }
      if (entry.version && entry.version !== plugin.version) issues.push(`plugins[].version ${entry.version} differs from plugin.json ${plugin.version}`);
    }
    if (issues.length) issues.forEach((i) => report('fail', `marketplace.json: ${i}`));
    else report('ok', `marketplace.json: /plugin install ${plugin.name}@${market.name}`);
  }
}

function test(opts) {
  const only = opts.skills ? selectSkills(opts.skills) : null;
  const python = findPython();
  if (!python) {
    console.error(`${TAG.fail} No Python 3.8+ on PATH (tried ${probePythons().map((p) => p.label).join(', ')}).`);
    return 1;
  }
  const git = gitVersion();
  console.log(`Running the skills' Python tests with ${python.label} (${python.version})${git ? `, git ${git}` : ''}\n`);
  const results = [];
  for (const suite of SUITES) {
    if (only && !only.includes(suite.skill)) continue;
    const cwd = path.join(SOURCE, suite.skill);
    const label = `${suite.skill}/${suite.dir}/${suite.file}`;
    if (!fs.existsSync(path.join(cwd, suite.dir, suite.file))) {
      console.log(`${TAG.warn} ${label} is not in this copy; skipped\n`);
      results.push({ label, status: 'skipped' });
      continue;
    }
    if (suite.git && !git) {
      console.log(`${TAG.fail} ${label} needs git, which is not on PATH\n`);
      results.push({ label, status: 'failed' });
      continue;
    }
    console.log(bold(`> ${label}`));
    const started = Date.now();
    const args = [...python.pre, '-m', 'unittest', 'discover', '-s', suite.dir, '-p', suite.file];
    if (opts.verbose) args.push('-v');
    const r = spawnSync(python.cmd, args, {
      cwd, stdio: 'inherit', windowsHide: true, env: { ...process.env, PYTHONDONTWRITEBYTECODE: '1' },
    });
    const seconds = ((Date.now() - started) / 1000).toFixed(1);
    const status = r.error || r.status !== 0 ? 'failed' : 'passed';
    results.push({ label, status, seconds });
    console.log('');
  }
  console.log(bold('Summary'));
  for (const r of results) {
    const tag = r.status === 'passed' ? TAG.ok : r.status === 'skipped' ? TAG.warn : TAG.fail;
    console.log(`  ${tag} ${r.label}${r.seconds ? dim(` (${r.seconds}s)`) : ''}`);
  }
  return results.some((r) => r.status === 'failed') ? 1 : 0;
}

// --------------------------------------------------------------------------------------- main

async function main(argv) {
  const opts = parseArgs(argv);
  if (opts.version) { console.log(PKG.version); return 0; }
  const [command = 'help', ...rest] = opts._;
  if (rest.length) throw new UsageError(`Unexpected argument ${rest[0]}`);
  if (opts.help || command === 'help') { console.log(HELP); return 0; }
  switch (command) {
    case 'install': return install(opts);
    case 'update': return update(opts);
    case 'doctor': return doctor(opts);
    case 'test': return test(opts);
    default: throw new UsageError(`Unknown command "${command}"`);
  }
}

main(process.argv.slice(2)).then(
  (code) => { process.exitCode = code; },
  (err) => {
    if (err instanceof UsageError) {
      console.error(`${red('error')} ${err.message}\nRun \`${BIN} help\` for usage.`);
      process.exitCode = 2;
    } else {
      console.error(`${red('error')} ${err.message}`);
      process.exitCode = 1;
    }
  },
);
