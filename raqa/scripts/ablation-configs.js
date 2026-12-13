// Matriks konfigurasi ablasi RAQA. Satu variabel diubah per konfigurasi; semua parameter lain
// (model, seed, temperature, tau, budget, skenario, audit seed) SAMA dengan A0.
//
// priority: 'must'   = menjawab langsung masukan pembimbing (kontribusi tiap sumber/komponen)
//           'should' = memperkuat, dijalankan bila waktu cukup
// phase:    'ablation' = dijalankan dengan memori kosong terisolasi
//           'hitl'     = hanya bermakna SETELAH memori berisi verdict manusia (studi H2)
const ALL = ['catalog', 'traces', 'defects', 'qa_docs', 'verdicts'];
const without = (x) => ALL.filter((s) => s !== x);

const CONFIGS = [
  { id: 'A0', label: 'Full RAQA (semua sumber, BM25+dense)', retrieval: true, sources: ALL, retrievers: ['bm25', 'dense'], priority: 'must', phase: 'ablation' },
  { id: 'A1', label: 'Tanpa retrieval (= B2)', retrieval: false, sources: [], retrievers: ['bm25', 'dense'], priority: 'must', phase: 'ablation' },
  { id: 'A2', label: '− test case & acceptance criteria (catalog)', retrieval: true, sources: without('catalog'), retrievers: ['bm25', 'dense'], priority: 'must', phase: 'ablation' },
  { id: 'A3', label: '− execution traces', retrieval: true, sources: without('traces'), retrievers: ['bm25', 'dense'], priority: 'must', phase: 'ablation' },
  { id: 'A4', label: '− defect reports', retrieval: true, sources: without('defects'), retrievers: ['bm25', 'dense'], priority: 'should', phase: 'ablation' },
  { id: 'A6', label: 'BM25 saja (tanpa dense)', retrieval: true, sources: ALL, retrievers: ['bm25'], priority: 'must', phase: 'ablation' },
  { id: 'A7', label: 'Dense saja (tanpa BM25)', retrieval: true, sources: ALL, retrievers: ['dense'], priority: 'must', phase: 'ablation' },
  // A5 sengaja di fase HITL: dengan memori kosong, sumber 'verdicts' kosong sehingga A5 identik dengan A0.
  { id: 'A5', label: '− reviewer verdicts (memori manusia)', retrieval: true, sources: without('verdicts'), retrievers: ['bm25', 'dense'], priority: 'should', phase: 'hitl' },
  // --- Fase 'revision' (revisi JUITA, Des 2026; pra-registrasi: raqa/PRAREG-REVISI-DES2026.md). ---
  // Semua lengan = A0 (semua sumber, BM25+dense) kecuali satu variabel lewat env. '{rep}' diganti nomor ulangan.
  // R-RAND: peluang eskalasi 12/22 = laju eskalasi berbasis skor run A0 asli (abl-A0: 12 'reviewer' dari 22 langkah,
  // audit tidak dihitung), dibekukan sebelum run. Seed acak berbeda per ulangan (2026 + rep).
  { id: 'R-FULL', label: 'Gate penuh (= A0; juga run acuan aplikasi bersih untuk eksperimen fault)', retrieval: true, sources: ALL, retrievers: ['bm25', 'dense'], priority: 'must', phase: 'revision', env: { RAQA_GATE_MODE: 'full' } },
  { id: 'R-RULE', label: 'Gate aturan self-referential saja (live)', retrieval: true, sources: ALL, retrievers: ['bm25', 'dense'], priority: 'must', phase: 'revision', env: { RAQA_GATE_MODE: 'rule' } },
  { id: 'R-RAND', label: 'Gate acak, anggaran eskalasi sama dengan A0 (live)', retrieval: true, sources: ALL, retrievers: ['bm25', 'dense'], priority: 'must', phase: 'revision', env: { RAQA_GATE_MODE: 'random', RAQA_GATE_RANDOM_RATE: '0.5455', RAQA_GATE_RANDOM_SEED: '{2026+rep}' } },
  { id: 'R-NONE', label: 'Tanpa eskalasi berbasis skor (hanya audit 5%)', retrieval: true, sources: ALL, retrievers: ['bm25', 'dense'], priority: 'must', phase: 'revision', env: { RAQA_GATE_MODE: 'none' } },
  { id: 'R-PLANNER', label: 'Aturan berhenti: hanya done=true planner; pengulangan = stagnasi', retrieval: true, sources: ALL, retrievers: ['bm25', 'dense'], priority: 'must', phase: 'revision', env: { RAQA_STOP_RULE: 'planner' } },
  { id: 'R-CHECK', label: 'Aturan berhenti: completion check LLM saat pengulangan pertama', retrieval: true, sources: ALL, retrievers: ['bm25', 'dense'], priority: 'must', phase: 'revision', env: { RAQA_STOP_RULE: 'check' } },
  { id: 'R-A1N', label: "A1' tanpa retrieval, c_act netral (=1)", retrieval: false, sources: [], retrievers: ['bm25', 'dense'], priority: 'must', phase: 'revision', env: { RAQA_NORET_NEUTRAL: '1' } },
];

/** Ganti placeholder '{rep}' dan '{2026+rep}' pada nilai env konfigurasi. @param {Record<string,string>|undefined} env @param {number} rep */
function resolveEnv(env, rep) {
  const out = {};
  for (const [k, v] of Object.entries(env || {})) {
    out[k] = String(v).replace('{2026+rep}', String(2026 + rep)).replace('{rep}', String(rep));
  }
  return out;
}

module.exports = { CONFIGS, ALL, resolveEnv };
