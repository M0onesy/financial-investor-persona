// 纯前端随机森林推理(无依赖)。与 sklearn 导出的 model.json 完全一致。
export function encode(model, answers) {
  const MISS = new Set([98, 99]);
  return model.layout.map(c => {
    let x = answers[c.field];
    x = (x === null || x === undefined || x === "") ? NaN : Number(x);
    if (MISS.has(x)) x = NaN;
    if (c.kind === "num") return Number.isNaN(x) ? c.impute : x;
    return x === c.cat ? 1 : 0;            // onehot
  });
}
function treeProba(nodes, vec) {
  let i = 0;
  while (true) {
    const n = nodes[i];
    if (n.v) return n.v;                   // leaf: normalized probs
    i = vec[n.f] <= n.t ? n.l : n.r;
  }
}
export function predictTask(model, task, vec) {
  const T = model.tasks[task], k = T.classes.length;
  const agg = new Array(k).fill(0);
  for (const tree of T.trees) {
    const p = treeProba(tree, vec);
    for (let j = 0; j < k; j++) agg[j] += p[j];
  }
  for (let j = 0; j < k; j++) agg[j] /= T.trees.length;
  let bi = 0; for (let j = 1; j < k; j++) if (agg[j] > agg[bi]) bi = j;
  return { classes: T.classes, probs: agg, label: T.classes[bi] };
}
export function predictAll(model, answers) {
  const vec = encode(model, answers);
  const lit = predictTask(model, "literacy", vec);
  const risk = predictTask(model, "risk", vec);
  const res = predictTask(model, "resilience", vec);
  const persona = model.persona_grid[`${lit.label}|${risk.label}`];
  const fitIdx = res.classes.indexOf("韧性充足");
  const score = Math.round((fitIdx >= 0 ? res.probs[fitIdx] : 0) * 100);
  return { lit, risk, res, persona, resilienceScore: score };
}
