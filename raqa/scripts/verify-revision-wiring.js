#!/usr/bin/env node
// Verifikasi kit eksperimen revisi (Des 2026) TANPA Ollama dan TANPA browser.
//   1. Fungsi murni: c_act (termasuk A1' netral), aturan eskalasi per mode gate, placeholder env.
//   2. Gate: mode 'full' identik dengan rumus asli; mode lain tidak mengubah urutan undian audit;
//      laju eskalasi mode 'random' mendekati rate.
//   3. Aturan berhenti repeat/planner/check dan stopReason, dengan proposeStep/score/execute tiruan.
//   4. REGRESI: setiap log run asli (raqa/runs/abl*-*/results.json) diputar ulang lewat kode baru dengan
//      pengaturan default; keputusan gate, status selesai, verdict dan jumlah langkah harus sama persis.
//
//   node scripts/verify-revision-wiring.js
const fs = require('fs');
const os = require('os');
const path = require('path');
const { FakeEmbeddings } = require('@langchain/core/utils/testing');
const { RAQAAgent, computeCAct, escalateByRule } = require('../src/agent');
const { CONFIG } = require('../src/config');
const { makeStubReviewer } = require('../src/stubReviewer');
const { CONFIGS, resolveEnv } = require('./ablation-configs');

let failures = 0;
let checks = 0;
const check = (ok, msg, quiet = false) => { checks += 1; if (!ok || !quiet) console.log(`  ${ok ? 'OK  ' : 'GAGAL'} ${msg}`); if (!ok) failures += 1; };
const memDir = fs.mkdtempSync(path.join(os.tmpdir(), 'raqa-verify-rev-'));
const mkAgent = (opts = {}) => new RAQAAgent({
  embeddings: new FakeEmbeddings(), memoryDir: memDir, persistMemory: false, reviewerKind: 'stub',
  reviewer: makeStubReviewer(), ...opts,
});

(async () => {
  console.log('\n[1] default konfigurasi = perilaku asli');
  for (const k of ['RAQA_GATE_MODE', 'RAQA_STOP_RULE', 'RAQA_NORET_NEUTRAL']) check(process.env[k] === undefined, `${k} tidak di-set di shell uji`);
  check(CONFIG.gate.mode === 'full' && CONFIG.stopRule === 'repeat' && CONFIG.gate.noRetrievalNeutral === false, 'default: gate full, stop repeat, c_act tanpa retrieval = 0');
  const a = mkAgent();
  check(a.gateMode === 'full' && a.stopRule === 'repeat' && a.noRetNeutral === false && a.hint === null, 'agen default memakai nilai asli');

  console.log('\n[2] c_act');
  const ids = new Set(['u1', 'u2']);
  check(computeCAct({ retrievalEnabled: true, citedUnits: ['u1'], retrievedIds: ids }) === 1, 'retrieval, kutipan valid -> 1');
  check(computeCAct({ retrievalEnabled: true, citedUnits: [], retrievedIds: ids }) === 0, 'retrieval, tanpa kutipan -> 0');
  check(computeCAct({ retrievalEnabled: true, citedUnits: ['u1', 'x'], retrievedIds: ids }) === 0, 'retrieval, kutipan karangan -> 0');
  check(computeCAct({ retrievalEnabled: false, citedUnits: ['u1'], retrievedIds: ids }) === 0, 'tanpa retrieval (A1 asli) -> 0');
  check(computeCAct({ retrievalEnabled: false, noRetNeutral: true, citedUnits: [], retrievedIds: new Set() }) === 1, "tanpa retrieval, netral (A1') -> 1");

  console.log('\n[3] aturan eskalasi');
  const s = (c_t, selfReferential = false) => ({ c_t, selfReferential });
  check(escalateByRule('full', s(0.79), 0.8, null, 0) && !escalateByRule('full', s(0.8), 0.8, null, 0), 'full: c_t < tau');
  check(escalateByRule('rule', s(1, true), 0.8, null, 0) && !escalateByRule('rule', s(0.075), 0.8, null, 0), 'rule: hanya self-referential (c_t rendah lain tidak dieskalasi)');
  check(escalateByRule('random', s(1), 0.8, 0.1, 0.5) && !escalateByRule('random', s(0, true), 0.8, 0.9, 0.5), 'random: hanya undian, tak bergantung skor');
  check(!escalateByRule('none', s(0, true), 0.8, null, 0), 'none: tidak pernah');
  let threw = false; try { mkAgent({ gateMode: 'random', randomRate: 0 }); } catch { threw = true; }
  check(threw, 'mode random tanpa rate ditolak');

  console.log('\n[4] gate: full identik rumus asli; audit sama di semua mode; laju random');
  const grid = Array.from({ length: 400 }, (_, i) => ({ c_t: [0, 0.075, 0.3, 0.7, 0.925, 1][i % 6], selfReferential: i % 6 === 0, c_act: 1, c_loc: 1, c_orc: 1 }));
  const runGate = async (opts) => { const ag = mkAgent(opts); const out = []; for (const sc of grid) out.push(await ag.gate('g', { type: 'expectTitle' }, sc, [])); return out; };
  const full = await runGate({});
  const ref = (() => { const ag = mkAgent(); return grid.map((sc) => { const d = ag.rng(); const aud = d < ag.auditRate; return sc.c_t >= CONFIG.gate.tau && !aud ? 'auto' : (aud ? 'audit' : 'reviewer'); }); })();
  check(full.every((g, i) => g.by === ref[i]), `full: ${grid.length} keputusan identik dengan rumus asli`);
  for (const mode of ['rule', 'random', 'none']) {
    const o = await runGate({ gateMode: mode, randomRate: 0.5455, randomSeed: 2027 });
    check(o.every((g, i) => g.auditDraw === full[i].auditDraw), `${mode}: urutan undian audit sama dengan full`);
    if (mode === 'random') {
      const nonAudit = o.filter((g) => g.by !== 'audit');
      const rate = nonAudit.filter((g) => g.by === 'reviewer').length / nonAudit.length;
      check(Math.abs(rate - 0.5455) < 0.08, `random: laju eskalasi ${rate.toFixed(3)} ~ 0.5455`);
      const o2 = await runGate({ gateMode: mode, randomRate: 0.5455, randomSeed: 2027 });
      check(o2.every((g, i) => g.randomDraw === o[i].randomDraw), 'random: seed sama -> undian sama');
    }
    if (mode === 'none') check(o.every((g) => g.by !== 'reviewer'), 'none: tidak ada eskalasi selain audit');
    if (mode === 'rule') check(o.every((g, i) => (g.by === 'reviewer') === (grid[i].selfReferential && g.by !== 'audit' && full[i].by !== 'audit')), 'rule: eskalasi = self-referential');
  }

  console.log('\n[5] aturan berhenti dan stopReason (agen tiruan)');
  const P = (name, extra = {}) => ({ done: false, type: 'expectVisible', role: 'heading', name, value: null, path: null, pattern: null, attribute: null, citedUnits: [], rationale: '', ...extra });
  const sim = async (opts, proposals, { failOn = null, check: checkFn = null } = {}) => {
    const ag = mkAgent(opts);
    const seenHints = [];
    let k = 0;
    ag.proposeStep = async () => { seenHints.push(ag.hint); if (k >= proposals.length) throw new Error('habis'); return { proposal: proposals[k++], units: [], obs: { url: 'u', title: 't', summary: '' } }; };
    ag.score = async () => ({ c_act: 1, c_loc: 1, c_orc: 1, c_t: 1, candidates: [], hallucinated: false, selfReferential: false });
    ag.execute = async (step) => { if (failOn && step.target?.name === failOn) throw new Error('gagal'); ag.trace.push(step); };
    if (checkFn) ag.checkCompletion = async () => checkFn();
    const log = await ag.runScenario({ id: 'X', goal: 'g' }, 6);
    return { log, seenHints, ag };
  };
  let r = await sim({}, [P('A'), P('A')]);
  check(r.log.verdict === 'PASS' && r.log.stopReason === 'repeat' && r.log.steps[1].note === 'auto-done: pengulangan step identik', 'repeat: pengulangan -> PASS (catatan sama dengan asli)');
  r = await sim({ stopRule: 'planner' }, [P('A'), P('A')]);
  check(r.log.verdict === 'INCOMPLETE' && !r.log.done && r.log.stopReason === 'stagnation', 'planner: pengulangan -> stagnasi, INCOMPLETE');
  r = await sim({ stopRule: 'planner' }, [P('A'), P('B', { done: true })]);
  check(r.log.verdict === 'PASS' && r.log.stopReason === 'planner-done', 'planner: done=true -> PASS');
  r = await sim({ stopRule: 'check' }, [P('A'), P('A')], { check: () => ({ covered: true, missingCriteria: [], rationale: '', unitIds: [] }) });
  check(r.log.verdict === 'PASS' && r.log.stopReason === 'check-covered' && r.log.checks.length === 1, 'check: tercakup -> PASS');
  r = await sim({ stopRule: 'check' }, [P('A'), P('A'), P('B'), P('B')], { check: () => ({ covered: false, missingCriteria: ['kriteria X'], rationale: '', unitIds: [] }) });
  check(r.log.stopReason === 'stagnation' && r.log.verdict === 'INCOMPLETE', 'check: belum tercakup, pengulangan kedua -> stagnasi');
  check(r.seenHints[0] === null && r.seenHints[1] === null && /kriteria X/.test(r.seenHints[2] || ''), 'check: petunjuk baru masuk prompt SETELAH check gagal');
  check(r.ag.trace.length === 2 && r.ag.trace.map((t) => t.target.name).join() === 'A,B', 'check: langkah ulang tidak dieksekusi');
  r = await sim({}, [P('A'), P('B')], { failOn: 'B' });
  check(r.log.verdict === 'FAIL' && r.log.stopReason === 'exec-fail', 'assertion gagal -> FAIL, exec-fail');
  r = await sim({}, [P('A'), P('B'), P('C'), P('D'), P('E'), P('F')]);
  check(r.log.stopReason === 'budget' && r.log.verdict === 'INCOMPLETE', 'budget habis -> budget');

  console.log('\n[6] konfigurasi fase revision');
  const rev = CONFIGS.filter((c) => c.phase === 'revision');
  check(rev.map((c) => c.id).join() === 'R-FULL,R-RULE,R-RAND,R-NONE,R-PLANNER,R-CHECK,R-A1N', `7 lengan: ${rev.map((c) => c.id).join(', ')}`);
  check(resolveEnv(rev.find((c) => c.id === 'R-RAND').env, 3).RAQA_GATE_RANDOM_SEED === '2029', 'seed acak R-RAND ulangan 3 = 2029');
  const a0 = CONFIGS.find((c) => c.id === 'A0');
  check(rev.filter((c) => c.retrieval).every((c) => c.sources.join() === a0.sources.join() && c.retrievers.join() === a0.retrievers.join()), 'lengan beretrieval = sumber & retriever A0');

  console.log('\n[7] REGRESI: putar ulang log run asli lewat kode baru (default)');
  const runsDir = path.join(__dirname, '..', 'runs');
  const dirs = fs.readdirSync(runsDir).filter((d) => /^abl(4b|8b)?(-r\d)?-A\d$/.test(d) && fs.existsSync(path.join(runsDir, d, 'results.json'))).sort();
  let scen = 0;
  for (const d of dirs) {
    const res = JSON.parse(fs.readFileSync(path.join(runsDir, d, 'results.json'), 'utf8'));
    const summ = JSON.parse(fs.readFileSync(path.join(runsDir, d, 'summary.json'), 'utf8'));
    const ag = mkAgent({ retrieval: summ.retrieval, auditSeed: summ.auditSeed, auditRate: summ.auditRate });
    let mismatch = [];
    for (const sres of res) {
      let k = 0;
      ag.trace = [];
      ag.proposeStep = async () => {
        if (k >= sres.trace.length) throw new Error('replay: trace habis (sesuai error asli)');
        const t = sres.trace[k++];
        return { proposal: { done: t.done, type: t.type, role: t.role, name: t.name, value: t.value, path: t.path ?? null, pattern: t.pattern ?? null, attribute: t.attribute, citedUnits: t.citedUnits || [], rationale: '' }, units: [], obs: {} };
      };
      ag.score = async (p) => {
        const t = sres.trace[k - 1];
        const selfReferential = p.type === 'expectAttribute' && !!p.attribute && !!p.value && p.value.trim().toLowerCase() === p.attribute.trim().toLowerCase();
        return { ...t.scores, candidates: [], hallucinated: t.hallucinated, selfReferential };
      };
      ag.execute = async (step) => {
        if (step.type === 'goto' && k === 0) { if (sres.infraError) throw new Error('infra'); return; }
        if (sres.trace[k - 1]?.executionFailed) throw new Error('gagal seperti log asli');
        ag.trace.push(step);
      };
      const log = await ag.runScenario({ id: sres.id, goal: 'g', startPath: '/' }, summ.maxSteps);
      const llm = log.steps.filter((x) => x.gate !== 'fixed-start');
      const same = log.done === sres.done && log.verdict === sres.verdict && llm.length === sres.steps
        && JSON.stringify(llm.map((x) => x.gate)) === JSON.stringify(sres.gate);
      if (!same) mismatch.push(`${sres.id} (asli ${sres.verdict}/${sres.steps}/${sres.gate.join('')}, ulang ${log.verdict}/${llm.length}/${llm.map((x) => x.gate).join('')})`);
      scen += 1;
    }
    check(mismatch.length === 0, `${d}: ${res.length} skenario identik${mismatch.length ? ' -- BEDA: ' + mismatch.join('; ') : ''}`);
  }
  check(dirs.length >= 6, `${dirs.length} run asli diputar ulang (${scen} skenario)`);

  console.log(`\n${failures === 0 ? `SEMUA ${checks} PEMERIKSAAN LULUS` : `${failures} dari ${checks} PEMERIKSAAN GAGAL`}`);
  process.exit(failures ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
