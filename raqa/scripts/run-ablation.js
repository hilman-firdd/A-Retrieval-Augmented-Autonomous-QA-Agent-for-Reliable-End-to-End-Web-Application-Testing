#!/usr/bin/env node
// Menjalankan studi ablasi: setiap konfigurasi di ablation-configs.js dijalankan pada skenario yang SAMA,
// dengan model/seed/tau/budget/audit-seed yang SAMA, dan memori KOSONG yang terisolasi per konfigurasi
// (sehingga urutan konfigurasi tidak memengaruhi hasil).
//
//   node scripts/run-ablation.js --ids S-SMOKE-01,S-HOME-01,... [--only must] [--configs A0,A2] \
//        [--max-steps 8] [--repeat-a0 3] [--prefix abl] [--phase ablation|revision] [--rep 3]
//
// Output: raqa/runs/<prefix>-<ID>/{summary.json, results.json, shots/, compiled/}
//         raqa/runs/<prefix>-manifest.json  (konfigurasi, skenario, waktu, commit git)
// --repeat-a0 N menjalankan A0 N kali tambahan untuk memeriksa determinisme (temperature 0).
// --rep N (fase revisi) menjalankan setiap konfigurasi N kali dengan label <prefix>-r<k>-<ID>.
// Folder run yang sudah ada TIDAK ditimpa (aturan repo: log run tidak boleh diubah); pakai prefix baru.
const { spawnSync, execSync } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { CONFIGS, resolveEnv } = require('./ablation-configs');

function parseArgs(argv) {
  const a = { ids: null, only: null, configs: null, maxSteps: 8, repeatA0: 0, prefix: 'abl', phase: 'ablation', rep: 0, reps: null, resume: false };
  for (let i = 0; i < argv.length; i += 1) {
    if (argv[i] === '--ids') a.ids = argv[++i];
    else if (argv[i] === '--only') a.only = argv[++i];
    else if (argv[i] === '--configs') a.configs = argv[++i].split(',');
    else if (argv[i] === '--max-steps') a.maxSteps = Number(argv[++i]);
    else if (argv[i] === '--repeat-a0') a.repeatA0 = Number(argv[++i]);
    else if (argv[i] === '--prefix') a.prefix = argv[++i];
    else if (argv[i] === '--phase') a.phase = argv[++i];
    else if (argv[i] === '--rep') a.rep = Number(argv[++i]);
    else if (argv[i] === '--reps') a.reps = argv[++i].split(',').map(Number); // hanya ulangan tertentu dari --rep
    else if (argv[i] === '--resume') a.resume = true;
    else throw new Error(`Flag tidak dikenal: ${argv[i]}`);
  }
  if (!a.ids) throw new Error('Wajib --ids (daftar skenario) atau --ids prereg (baca scenarios/prereg-ablation.json).');
  if (a.ids === 'prereg') {
    const pre = JSON.parse(fs.readFileSync(path.join(__dirname, '..', '..', 'scenarios', 'prereg-ablation.json'), 'utf8'));
    a.ids = Object.keys(pre.in).join(',');
    console.log(`Set skenario pre-registrasi: ${Object.keys(pre.in).length} skenario`);
  }
  return a;
}

const args = parseArgs(process.argv.slice(2));
let selected = CONFIGS.filter((c) => c.phase === args.phase);
if (args.only) selected = selected.filter((c) => c.priority === args.only);
if (args.configs) {
  const unknown = args.configs.filter((id) => !selected.some((c) => c.id === id));
  if (unknown.length) throw new Error(`Konfigurasi tidak ada di fase ${args.phase}: ${unknown.join(', ')}`);
  selected = selected.filter((c) => args.configs.includes(c.id));
}
/** @type {{cfg: any, label: string, rep: number}[]} */
const runs = [];
if (args.rep > 0) {
  // Urutan: ulangan 1 semua konfigurasi, lalu ulangan 2, dst. (bila sesi terputus, setiap ulangan tetap lengkap).
  for (let k = 1; k <= args.rep; k += 1) for (const c of selected) if (!args.reps || args.reps.includes(k)) runs.push({ cfg: c, label: `${args.prefix}-r${k}-${c.id}`, rep: k });
} else {
  runs.push(...selected.map((c) => ({ cfg: c, label: `${args.prefix}-${c.id}`, rep: 1 })));
}
for (let r = 1; r <= args.repeatA0; r += 1) {
  const a0 = CONFIGS.find((c) => c.id === 'A0');
  runs.push({ cfg: a0, label: `${args.prefix}-A0-rep${r}`, rep: r + 1 });
}
const runsDir = path.join(__dirname, '..', 'runs');
// --resume: run yang lengkap (results.json dan summary.json ada) dilewati dan tidak diulang; folder run yang terputus
// di tengah dipindahkan ke runs/_terputus/ (tidak dihapus), lalu run itu dijalankan dari awal.
const interrupted = [];
if (args.resume) {
  const complete = ({ label }) => ['results.json', 'summary.json'].every((f) => fs.existsSync(path.join(runsDir, label, f)));
  const skipped = runs.filter(complete).map((r) => r.label);
  runs.splice(0, runs.length, ...runs.filter((r) => !complete(r)));
  for (const { label } of runs) {
    if (!fs.existsSync(path.join(runsDir, label))) continue;
    const target = path.join(runsDir, '_terputus', `${label}-${new Date().toISOString().replace(/[:.]/g, '')}`);
    fs.mkdirSync(path.dirname(target), { recursive: true });
    fs.renameSync(path.join(runsDir, label), target);
    interrupted.push(label);
  }
  console.log(`Lanjutan: ${skipped.length} run sudah lengkap (dilewati), ${interrupted.length} terputus (diulang dari awal), ${runs.length} akan dijalankan.`);
}
const stopFile = process.env.RAQA_STOP_FILE || path.join(runsDir, `${args.prefix}.STOP`);
const existing = runs.filter(({ label }) => fs.existsSync(path.join(runsDir, label)));
if (existing.length) {
  throw new Error(`Folder run sudah ada (tidak ditimpa): ${existing.map((r) => r.label).join(', ')}. Pakai --prefix baru atau --configs untuk melanjutkan yang belum.`);
}

const tryExec = (cmd) => { try { return execSync(cmd, { stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim(); } catch { return null; } };
const commit = tryExec(`git -C "${path.join(__dirname, '..', '..')}" rev-parse HEAD`);
const dirty = tryExec(`git -C "${path.join(__dirname, '..', '..')}" status --porcelain`);
const model = process.env.RAQA_MODEL || 'qwen3:4b';
const manifestFile = path.join(runsDir, `${args.prefix}-manifest.json`);
// Detail reprodusibilitas (reviewer #14): versi Ollama dan digest model yang benar-benar dipakai.
const esc = (x) => x.replace(/[.:]/g, '\\$&');
const envInfo = {
  ollamaBaseUrl: process.env.OLLAMA_BASE_URL || null, ollamaNumParallel: process.env.RAQA_OLLAMA_NUM_PARALLEL || null,
  ollamaVersion: tryExec('ollama --version'),
  ollamaModel: tryExec(`ollama list | grep -E "^${esc(model)}\\s"`),
  embedModel: tryExec(`ollama list | grep -E "^${esc(process.env.RAQA_EMBED_MODEL || 'nomic-embed-text')}"`),
  node: process.version, platform: `${os.type()} ${os.release()} ${os.arch()}`, cpu: `${os.cpus()[0]?.model} x ${os.cpus().length}`,
  memoryGB: Math.round(os.totalmem() / 2 ** 30), baseURL: process.env.BASE_URL || null,
  llmTimeoutMs: process.env.RAQA_LLM_TIMEOUT_MS || null, appCommit: process.env.RAQA_APP_COMMIT || null,
  fault: process.env.RAQA_FAULT_ID || null, blockHosts: process.env.RAQA_BLOCK_HOSTS || null,
};
const session = { startedAt: new Date().toISOString(), commit, workingTreeDirty: dirty ? dirty.split('\n').length : 0, env: envInfo, restartedInterrupted: interrupted };
// Bila sesi sebelumnya terputus, manifest lama dilanjutkan (sesi baru ditambahkan ke "sessions"), bukan ditimpa.
const previous = fs.existsSync(manifestFile) ? JSON.parse(fs.readFileSync(manifestFile, 'utf8')) : null;
const manifest = previous
  ? { ...previous, sessions: [...(previous.sessions || []), session] }
  : { startedAt: session.startedAt, phase: args.phase, ids: args.ids.split(','), maxSteps: args.maxSteps, rep: args.rep, sessions: [session], runs: [] };

for (const { cfg, label, rep } of runs) {
  // Berhenti rapi di antara dua run: buat berkas runs/<prefix>.STOP; lanjutkan nanti dengan --resume.
  if (fs.existsSync(stopFile)) { console.log(`\nDihentikan atas permintaan sebelum ${label}. Lanjutkan dengan --resume.`); process.exit(3); }
  const memDir = fs.mkdtempSync(path.join(os.tmpdir(), `raqa-mem-${label}-`)); // memori kosong per konfigurasi
  const cli = ['scripts/run-scenarios.js', '--label', label, '--ids', args.ids, '--max-steps', String(args.maxSteps),
    '--memory-dir', memDir, '--no-persist', '--reviewer', 'stub', '--screenshots'];
  if (!cfg.retrieval) cli.push('--no-retrieval');
  else cli.push('--sources', cfg.sources.join(','), '--retrievers', cfg.retrievers.join(','));
  const cfgEnv = resolveEnv(cfg.env, rep);
  console.log(`\n=== ${label}: ${cfg.label} ${Object.keys(cfgEnv).length ? JSON.stringify(cfgEnv) : ''} ===`);
  const t0 = Date.now();
  // Variabel eksperimen selalu di-reset ke default dulu, agar sisa `export` di shell tidak bocor ke lengan lain.
  const experimentDefaults = { RAQA_GATE_MODE: 'full', RAQA_GATE_RANDOM_RATE: '0', RAQA_GATE_RANDOM_SEED: '2026', RAQA_STOP_RULE: 'repeat', RAQA_NORET_NEUTRAL: '0' };
  const r = spawnSync(process.execPath, cli, { cwd: path.join(__dirname, '..'), stdio: 'inherit', env: { ...process.env, ...experimentDefaults, ...cfgEnv } });
  manifest.runs.push({ label, configId: cfg.id, configLabel: cfg.label, rep, env: cfgEnv, exitCode: r.status, seconds: (Date.now() - t0) / 1000, cli: cli.join(' ') });
  fs.writeFileSync(manifestFile, JSON.stringify(manifest, null, 2));
  // Rem: bila RAQA_MAX_INFRA diset dan satu run melampauinya, hentikan sesi (run itu tetap disimpan).
  const limit = Number(process.env.RAQA_MAX_INFRA || 0);
  const resultsFile = path.join(runsDir, label, 'results.json');
  const infra = fs.existsSync(resultsFile) ? JSON.parse(fs.readFileSync(resultsFile, 'utf8')).filter((x) => x.infraError).length : null;
  if (limit && (infra === null || infra > limit)) {
    console.log(`\nDIHENTIKAN: ${label} ${infra === null ? 'tidak menghasilkan results.json' : `punya ${infra} error infrastruktur (batas ${limit})`}. Periksa jaringan/server.`);
    process.exit(4);
  }
}
manifest.finishedAt = new Date().toISOString();
fs.writeFileSync(manifestFile, JSON.stringify(manifest, null, 2));
console.log(`\nSelesai. Manifest: raqa/runs/${args.prefix}-manifest.json`);
console.log('Langkah berikutnya: node scripts/export-review-items.js --prefix ' + args.prefix);
