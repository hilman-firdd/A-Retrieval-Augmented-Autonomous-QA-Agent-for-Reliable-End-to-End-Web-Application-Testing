#!/usr/bin/env node
// Paket penilaian manusia BARU untuk revisi JUITA (Des 2026; pra-registrasi raqa/PRAREG-REVISI-DES2026.md bagian F).
// Menggabungkan langkah dan skrip dari run lama dan run revisi menjadi SATU paket buta, diacak dengan seed 2026.
// Kunci deduplikasi sama dengan export-review-items.js (skenario|sidik jari langkah).
//
//   node scripts/export-review-revision.js [--prefixes abl,abl4b-r2,...] [--clean-prefixes rev-r1,rev-r2,rev-r3]
//        [--fault-prefix revfault] [--seed 2026] [--out review-rev]
//
// Output (folder raqa/<out>/):
//   paket/step-sheet.csv, paket/scenario-sheet.csv, paket/fault-sheet.csv, paket/shots/   -> untuk penilai
//   KEY-jangan-dibagikan.json   pemetaan item -> sumber, konfigurasi, ulangan, keputusan gate (JANGAN dibagikan)
// Menolak jalan bila KEY sudah ada: paket yang sudah dibagikan tidak boleh diacak ulang.
const fs = require('fs');
const path = require('path');
const { csvParse } = require('d3-dsv');
const { mulberry32 } = require('./lib-stats');
const { describe, fingerprint, ASSERTIONS } = require('./export-review-items');

const DEFAULT_PREFIXES = ['abl', 'abl4b-r2', 'abl4b-r3', 'abl8b-r1', 'abl8b-r2', 'abl8b-r3', 'rev-r1', 'rev-r2', 'rev-r3'];

function parseArgs(argv) {
  const root = path.join(__dirname, '..');
  const a = { prefixes: DEFAULT_PREFIXES, cleanPrefixes: ['rev-r1', 'rev-r2', 'rev-r3'], faultPrefix: 'revfault', seed: 2026, out: 'review-rev',
    runsDir: path.join(root, 'runs'), catalog: path.join(root, '..', 'scenarios', 'catalog.json'), faults: path.join(root, '..', 'faults', 'faults.csv'), allowMissing: false, base: null, faultsOnly: false };
  for (let i = 0; i < argv.length; i += 1) {
    if (argv[i] === '--prefixes') a.prefixes = argv[++i].split(',');
    else if (argv[i] === '--clean-prefixes') a.cleanPrefixes = argv[++i].split(',');
    else if (argv[i] === '--fault-prefix') a.faultPrefix = argv[++i];
    else if (argv[i] === '--seed') a.seed = Number(argv[++i]);
    else if (argv[i] === '--out') a.out = argv[++i];
    else if (argv[i] === '--runs-dir') a.runsDir = path.resolve(argv[++i]);
    else if (argv[i] === '--base') a.base = path.resolve(root, argv[++i]); // batch sebelumnya: item yang sama tidak dinilai ulang
    else if (argv[i] === '--faults-only') a.faultsOnly = true; // hanya lembar fault
    else if (argv[i] === '--allow-missing') a.allowMissing = true; // hanya untuk uji; paket final harus lengkap
    else throw new Error(`Flag tidak dikenal: ${argv[i]}`);
  }
  a.outDir = path.isAbsolute(a.out) ? a.out : path.join(root, a.out);
  return a;
}

const csvCell = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`;
const writeCsv = (file, header, rows) => fs.writeFileSync(file, '﻿' + [header, ...rows].map((r) => r.map(csvCell).join(',')).join('\r\n'));
function shuffle(arr, rng) { const x = [...arr]; for (let i = x.length - 1; i > 0; i -= 1) { const j = Math.floor(rng() * (i + 1)); [x[i], x[j]] = [x[j], x[i]]; } return x; }
const readJson = (p) => JSON.parse(fs.readFileSync(p, 'utf8'));

function main() {
  const args = parseArgs(process.argv.slice(2));
  const keyFile = path.join(args.outDir, 'KEY-jangan-dibagikan.json');
  if (fs.existsSync(keyFile)) throw new Error(`${keyFile} sudah ada. Paket tidak diacak ulang setelah dibuat.`);
  const catalog = new Map(readJson(args.catalog).scenarios.map((s) => [s.id, s]));
  const faultInfo = new Map(csvParse(fs.readFileSync(args.faults, 'utf8')).map((f) => [f.id, f]));
  const all = fs.readdirSync(args.runsDir).filter((d) => fs.existsSync(path.join(args.runsDir, d, 'results.json')));
  const labelsOf = (prefix) => all.filter((d) => d.startsWith(`${prefix}-`) && /^[A-Z]/.test(d.slice(prefix.length + 1)) && !/-rep\d+$/.test(d));

  // Batch lanjutan: run batch dasar diproses lebih dulu, agar item yang sama dikenali dan memakai ID batch dasar.
  const base = args.base ? readJson(path.join(args.base, 'KEY-jangan-dibagikan.json')) : null;
  if (args.faultsOnly) args.prefixes = [];
  else if (base) args.prefixes = [...base.prefixes, ...args.prefixes.filter((p) => !base.prefixes.includes(p))];
  const baseStepId = new Map((base?.steps ?? []).map((s) => [`${s.scenarioId}|${s.fingerprint}`, s.itemId]));
  const missing = args.prefixes.filter((p) => labelsOf(p).length === 0);
  if (missing.length && !args.allowMissing) throw new Error(`Belum ada run untuk prefix: ${missing.join(', ')} (paket dibuat setelah SEMUA run selesai).`);
  fs.mkdirSync(path.join(args.outDir, 'paket', 'shots'), { recursive: true });
  const rng = mulberry32(args.seed);

  const steps = new Map();
  const scenItems = new Map();
  const labels = [];
  for (const prefix of args.prefixes) {
    for (const label of labelsOf(prefix)) {
      labels.push(label);
      const configId = label.slice(prefix.length + 1);
      const summary = readJson(path.join(args.runsDir, label, 'summary.json'));
      for (const r of readJson(path.join(args.runsDir, label, 'results.json'))) {
        r.trace.forEach((s, i) => {
          const key = `${r.id}|${fingerprint(s)}`;
          if (!steps.has(key)) {
            let shot = null;
            const src = s.screenshot ? path.join(args.runsDir, label, s.screenshot) : null;
            if (src && fs.existsSync(src) && !baseStepId.has(key)) { shot = `step-${steps.size + 1}.png`; fs.copyFileSync(src, path.join(args.outDir, 'paket', 'shots', shot)); }
            steps.set(key, { scenarioId: r.id, step: s, plain: describe(s), url: s.url, title: s.title, shot, occurrences: [] });
          }
          steps.get(key).occurrences.push({ prefix, label, configId, model: summary.model, stepIndex: i + 1, gate: s.gate, c_t: s.scores?.c_t ?? null,
            selfReferential: s.selfReferential ?? null, accepted: s.accepted, decision: s.decision, note: s.note ?? null, executionFailed: !!s.executionFailed, runDone: r.done, runVerdict: r.verdict });
        });
        const asserted = r.trace.filter((s) => s.accepted && ASSERTIONS.includes(s.type));
        if (asserted.length) {
          const key = `${r.id}|${asserted.map(fingerprint).join('||')}`;
          if (!scenItems.has(key)) scenItems.set(key, { scenarioId: r.id, steps: asserted.map(describe), runs: [] });
          scenItems.get(key).runs.push({ prefix, label, configId, model: summary.model, done: r.done, verdict: r.verdict, stopReason: r.stopReason ?? null });
        }
      }
    }
  }

  // Kandidat deteksi fault (pra-registrasi bagian E): FAIL pada run ber-fault, tidak FAIL pada run acuan bersih mana pun.
  const cleanLabels = args.cleanPrefixes.map((p) => `${p}-R-FULL`).filter((l) => all.includes(l));
  const cleanFail = new Set(cleanLabels.flatMap((l) => readJson(path.join(args.runsDir, l, 'results.json')).filter((r) => r.verdict === 'FAIL').map((r) => r.id)));
  const faultLabels = all.filter((d) => new RegExp(`^${args.faultPrefix}-F\\d{2}-r\\d+-R-FULL$`).test(d));
  if (faultLabels.length && cleanLabels.length < args.cleanPrefixes.length) throw new Error(`Run acuan bersih belum lengkap (${cleanLabels.join(', ') || 'tidak ada'}).`);
  const cands = new Map();
  for (const label of faultLabels) {
    const [, fid, rep] = label.match(/-(F\d{2})-r(\d+)-R-FULL$/);
    for (const r of readJson(path.join(args.runsDir, label, 'results.json'))) {
      if (r.verdict !== 'FAIL' || cleanFail.has(r.id)) continue;
      const idx = r.trace.findIndex((s) => s.executionFailed);
      const s = r.trace[idx];
      const key = `${fid}|${r.id}|${fingerprint(s)}`;
      if (!cands.has(key)) {
        let shot = null;
        const src = s.screenshot ? path.join(args.runsDir, label, s.screenshot) : null;
        if (src && fs.existsSync(src)) { shot = `fault-${cands.size + 1}.png`; fs.copyFileSync(src, path.join(args.outDir, 'paket', 'shots', shot)); }
        cands.set(key, { faultId: fid, scenarioId: r.id, plain: describe(s), error: r.error, url: s.url, shot, reps: [] });
      }
      cands.get(key).reps.push({ label, rep: Number(rep), stepIndex: idx + 1 });
    }
  }

  const baseScenId = (it) => base?.scenarios.find((b) => b.scenarioId === it.scenarioId && b.runs.some((r) => it.runs.some((x) => x.label === r.label)))?.itemId;
  const oldSteps = [...steps.entries()].filter(([k]) => baseStepId.has(k)).map(([k, it]) => ({ ...it, itemId: baseStepId.get(k), batch: 1 }));
  const oldScens = [...scenItems.values()].filter(baseScenId).map((it) => ({ ...it, itemId: baseScenId(it), batch: 1 }));
  if (base && (oldSteps.length !== base.steps.length || oldScens.length !== base.scenarios.length)) {
    throw new Error(`Item batch dasar tidak cocok: langkah ${oldSteps.length}/${base.steps.length}, skenario ${oldScens.length}/${base.scenarios.length}.`);
  }
  const start = base ? 101 : 1;
  const stepList = shuffle([...steps.entries()].filter(([k]) => !baseStepId.has(k)).map(([, it]) => it), rng).map((it, i) => ({ ...it, itemId: `RL${String(i + start).padStart(3, '0')}` }));
  const scenList = shuffle([...scenItems.values()].filter((it) => !baseScenId(it)), rng).map((it, i) => ({ ...it, itemId: `RS${String(i + start).padStart(3, '0')}` }));
  const candList = shuffle([...cands.values()], rng).map((it, i) => ({ ...it, itemId: `RF${String(i + 1).padStart(3, '0')}` }));
  const criteriaOf = (id) => catalog.get(id).acceptance_criteria.map((c, j) => `${j + 1}. ${c}`).join('\n');
  const P = path.join(args.outDir, 'paket');
  // Nama screenshot mengikuti ID item (setelah diacak), agar urutan pengumpulan run tidak terbaca penilai.
  for (const it of [...stepList, ...candList]) {
    if (!it.shot) continue;
    fs.renameSync(path.join(P, 'shots', it.shot), path.join(P, 'shots', `${it.itemId}.png`));
    it.shot = `${it.itemId}.png`;
  }
  writeCsv(path.join(P, 'step-sheet.csv'),
    ['item_id', 'goal', 'acceptance_criteria', 'page_url', 'page_title', 'proposed_step', 'screenshot', 'R1_relevance_0_1_2', 'R2_correct_yes_no_unsure', 'R3_decision_accept_edit_reject', 'comment'],
    stepList.map((it) => [it.itemId, catalog.get(it.scenarioId).goal, criteriaOf(it.scenarioId), it.url, it.title, it.plain, it.shot ? `shots/${it.shot}` : '', '', '', '', '']));
  writeCsv(path.join(P, 'scenario-sheet.csv'),
    ['item_id', 'goal', 'acceptance_criteria', 'asserted_steps', 'covered_criteria_numbers', 'overall_full_partial_none', 'tautology_yes_no', 'comment'],
    scenList.map((it) => [it.itemId, catalog.get(it.scenarioId).goal, criteriaOf(it.scenarioId), it.steps.map((s, j) => `${j + 1}. ${s}`).join('\n'), '', '', '', '']));
  writeCsv(path.join(P, 'fault-sheet.csv'),
    ['item_id', 'fault_description', 'goal', 'acceptance_criteria', 'failed_step', 'error_message', 'page_url', 'screenshot', 'caused_by_fault_yes_no_unsure', 'comment'],
    candList.map((it) => [it.itemId, faultInfo.get(it.faultId)?.description ?? it.faultId, catalog.get(it.scenarioId).goal, criteriaOf(it.scenarioId), it.plain, it.error, it.url, it.shot ? `shots/${it.shot}` : '', '', '']));

  const key = {
    generatedAt: new Date().toISOString(), seed: args.seed, prefixes: args.prefixes, labels, cleanLabels, faultLabels, cleanFailScenarios: [...cleanFail].sort(),
    base: args.base ? path.basename(args.base) : null,
    steps: [...oldSteps, ...stepList].map((it) => ({ itemId: it.itemId, batch: it.batch ?? (base ? 2 : 1), scenarioId: it.scenarioId, plain: it.plain, fingerprint: fingerprint(it.step), occurrences: it.occurrences })),
    scenarios: [...oldScens, ...scenList].map((it) => ({ itemId: it.itemId, batch: it.batch ?? (base ? 2 : 1), scenarioId: it.scenarioId, nCriteria: catalog.get(it.scenarioId).acceptance_criteria.length, runs: it.runs })),
    faultCandidates: candList.map((it) => ({ itemId: it.itemId, faultId: it.faultId, scenarioId: it.scenarioId, plain: it.plain, reps: it.reps })),
  };
  fs.writeFileSync(keyFile, JSON.stringify(key, null, 2));
  console.log(`${stepList.length} item langkah, ${scenList.length} item skenario, ${candList.length} kandidat fault dari ${labels.length} run + ${faultLabels.length} run fault -> ${args.outDir}`);
  console.log('Bagikan ke penilai: isi folder paket/ (atau xlsx dari scripts/rev-xlsx.py). JANGAN bagikan KEY-jangan-dibagikan.json.');
}

main();
