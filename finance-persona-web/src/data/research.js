// ─────────────────────────────────────────────────────────────────────────────
// 研究数据模块:数据分析 / 方法与模型两页所有交互组件的数据源。
// 每个区块都标注了论文产物来源(paper/tables/*.csv、paper_full.md、图13/图2 等),
// 与 public/model-meta.json(运行时读取)互为补充,不重复存放后者已有的内容。
// ─────────────────────────────────────────────────────────────────────────────

// ── 标签构造规则(paper_full.md §4,与 src/labels.py 一致)─────────────────
export const labelRules = {
  literacy: {
    bands: [
      { name: '低', range: '0–2 题', test: (n) => n <= 2 },
      { name: '中', range: '3 题', test: (n) => n === 3 },
      { name: '高', range: '4–5 题', test: (n) => n >= 4 },
    ],
    note: '“不知道 / 拒答 / 缺失”一律计为答错——未能展示该知识,即视作未掌握(NFCS 文献惯例)。',
  },
  risk: {
    // J2 自报 1–10
    bands: [
      { name: '保守', range: '1–3', lo: 1, hi: 3 },
      { name: '平衡', range: '4–7', lo: 4, hi: 7 },
      { name: '进取', range: '8–10', lo: 8, hi: 10 },
    ],
  },
  resilience: {
    threshold: 50,
    // score = 100 × (0.50·J20 + 0.20·J5 + 0.15·J4 + 0.15·G20ʳᵉᵛ)
    components: [
      {
        field: 'J20', name: '应急筹资', weight: 0.5,
        q: '若下月急需 2,000 美元,你能否凑出?',
        opts: [
          { label: '肯定可以', v: 1.0 },
          { label: '大概可以', v: 0.66 },
          { label: '大概不行', v: 0.33 },
          { label: '肯定不行', v: 0.0 },
        ],
      },
      {
        field: 'J5', name: '应急储蓄', weight: 0.2,
        q: '是否备有可覆盖 3 个月开支的应急金?',
        opts: [
          { label: '有', v: 1.0 },
          { label: '没有', v: 0.0 },
        ],
      },
      {
        field: 'J4', name: '账单压力', weight: 0.15,
        q: '通常支付账单的难易程度?',
        opts: [
          { label: '很困难', v: 0.0 },
          { label: '有点困难', v: 0.5 },
          { label: '不困难', v: 1.0 },
        ],
      },
      {
        field: 'G20', name: '医疗欠款', weight: 0.15,
        q: '是否有逾期未付的医疗账单?(反向计分)',
        opts: [
          { label: '有', v: 0.0 },
          { label: '没有', v: 1.0 },
        ],
      },
    ],
  },
}

// ── Big-5 五道客观题:真实正确率与“不知道”率(图2 / 图6,paper_full.md §3)──
export const big5 = [
  { id: 'M6', topic: '利息复利', correct: 75.1, dk: 12.8, hint: '存款按复利计息,5 年后余额会怎样?' },
  { id: 'M7', topic: '通货膨胀', correct: 61.3, dk: 20.9, hint: '利率低于通胀时,购买力实际如何变化?' },
  { id: 'M8', topic: '债券价格', correct: 27.9, dk: 39.1, hint: '市场利率上行,已发行债券价格如何变动?' },
  { id: 'M9', topic: '抵押年限', correct: 75.5, dk: 16.7, hint: '15 年期与 30 年期房贷,总利息谁更高?' },
  { id: 'M10', topic: '风险分散', correct: 48.1, dk: 43.1, hint: '买单只股票与买股票基金,谁的风险更集中?' },
]

// ── 关键变量 Spearman 相关(图5,paper_full.md §3)────────────────────────────
export const corrPairs = [
  { a: '财务满意度', b: '财务韧性', r: 0.62, note: '全部变量对中最强的一对——主观满意度与客观抗风险能力高度同步。' },
  { a: '家庭收入', b: '财务韧性', r: 0.50, note: '收入抬高现金流缓冲;它同时也与金融素养正相关。' },
  { a: '受教育程度', b: '金融素养', r: 0.34, note: '教育是客观知识最稳定的解释变量之一。' },
  { a: '年龄', b: '金融素养', r: 0.29, note: '阅历随年龄积累,素养随之缓慢上升。' },
  { a: '信用卡数量', b: '财务韧性', r: -0.19, note: '弱负相关:卡越多,韧性反而略低——数量不等于能力。' },
]

// ── 2009–2024 跨年趋势(图13 数值读取;锚点见 paper_full.md §7.8)────────────
export const trend = {
  years: [2009, 2012, 2015, 2018, 2021, 2024],
  big5Mean: [3.12, 2.99, 2.95, 2.8, 2.66, 2.73],
  fragilityPct: [null, 41.2, 33.5, 31.9, 30.6, 36.7], // 2009 缺 J20/G20,无法计算
  note: 'Big-5 均分自 2009 的约 3.13 降至 2021 的约 2.66、2024 略回升;脆弱率自 2012 的约 41% 降至 2021 的约 31%、2024 回升至约 37%。',
}

// ── 交叉验证调参:决策树深度扫描(paper/tables/tuning_depth_*.csv)────────────
// depth 99 = 不限制深度
const depthAxis = [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 99]
export const depthScan = {
  axis: depthAxis,
  literacy: {
    best: 6,
    f1: [0.4899, 0.4974, 0.5012, 0.5116, 0.508, 0.5058, 0.5075, 0.5052, 0.5011, 0.4977, 0.4976, 0.4965, 0.4953, 0.4905],
    std: [0.0046, 0.0081, 0.0049, 0.0057, 0.0011, 0.003, 0.0019, 0.0029, 0.003, 0.0028, 0.0031, 0.0052, 0.0042, 0.006],
  },
  risk: {
    best: 4,
    f1: [0.4676, 0.5245, 0.5242, 0.5195, 0.519, 0.5092, 0.5091, 0.5032, 0.4961, 0.4908, 0.4893, 0.4866, 0.4844, 0.4834],
    std: [0.0178, 0.0074, 0.0108, 0.0062, 0.007, 0.0097, 0.0048, 0.0036, 0.0059, 0.0055, 0.0044, 0.0054, 0.0069, 0.007],
  },
  resilience: {
    best: 8,
    f1: [0.7494, 0.7732, 0.7829, 0.7846, 0.7892, 0.7901, 0.7862, 0.7862, 0.7873, 0.7867, 0.7866, 0.7876, 0.7872, 0.7865],
    std: [0.0095, 0.0083, 0.0109, 0.0046, 0.0071, 0.0053, 0.0039, 0.0039, 0.0055, 0.0056, 0.0057, 0.0069, 0.0068, 0.0064],
  },
  rfGrid: '随机森林网格(n_estimators × max_depth)最优:素养 150 / 8,风险 300 / 不限,韧性 150 / 不限。',
}

// ── 四类(+两类备选)模型对比,5 折 OOF(paper/tables/model_comparison_*.csv)──
// 指标:macro_f1 / balanced_accuracy / roc_auc
export const modelComparison = {
  metrics: [
    { key: 'f1', name: '宏 F1' },
    { key: 'bal', name: '平衡准确率' },
    { key: 'auc', name: 'ROC-AUC' },
  ],
  core: ['逻辑回归', '决策树', '随机森林', 'LightGBM'],
  extra: ['HistGB', 'XGBoost'],
  rows: {
    literacy: {
      逻辑回归: { f1: 0.538, bal: 0.537, auc: 0.737 },
      决策树: { f1: 0.513, bal: 0.514, auc: 0.708 },
      随机森林: { f1: 0.544, bal: 0.544, auc: 0.745 },
      LightGBM: { f1: 0.556, bal: 0.554, auc: 0.754 },
      HistGB: { f1: 0.555, bal: 0.553, auc: 0.754 },
      XGBoost: { f1: 0.479, bal: 0.533, auc: 0.755 },
    },
    risk: {
      逻辑回归: { f1: 0.499, bal: 0.522, auc: 0.706 },
      决策树: { f1: 0.521, bal: 0.537, auc: 0.712 },
      随机森林: { f1: 0.549, bal: 0.559, auc: 0.739 },
      LightGBM: { f1: 0.553, bal: 0.565, auc: 0.746 },
      HistGB: { f1: 0.551, bal: 0.565, auc: 0.745 },
      XGBoost: { f1: 0.552, bal: 0.539, auc: 0.748 },
    },
    resilience: {
      逻辑回归: { f1: 0.805, bal: 0.819, auc: 0.899 },
      决策树: { f1: 0.784, bal: 0.803, auc: 0.89 },
      随机森林: { f1: 0.82, bal: 0.836, auc: 0.916 },
      LightGBM: { f1: 0.825, bal: 0.84, auc: 0.921 },
      HistGB: { f1: 0.825, bal: 0.841, auc: 0.921 },
      XGBoost: { f1: 0.831, bal: 0.829, auc: 0.922 },
    },
  },
  footnote: 'XGBoost 的整体准确率常常最高,但在素养任务上宏 F1 明显走低——“中”档少数类召回坍缩;按“对每个类别一视同仁”的宏 F1 口径,主模型选 LightGBM。',
}

// ── 过拟合诊断:75/25 分层留出,训练 vs 测试宏 F1(paper_full.md §6.4)────────
export const overfit = [
  { task: 'literacy', model: '决策树 (d=6)', train: 0.526, test: 0.505 },
  { task: 'literacy', model: '随机森林', train: 0.566, test: 0.539 },
  { task: 'literacy', model: '梯度提升', train: 0.639, test: 0.548 },
  { task: 'risk', model: '决策树 (d=4)', train: 0.531, test: 0.53 },
  { task: 'risk', model: '随机森林', train: 0.635, test: 0.545 },
  { task: 'risk', model: '梯度提升', train: 0.608, test: 0.556 },
  { task: 'resilience', model: '决策树 (d=8)', train: 0.812, test: 0.785 },
  { task: 'resilience', model: '随机森林', train: 0.839, test: 0.814 },
  { task: 'resilience', model: '梯度提升', train: 0.84, test: 0.816 },
]

// ── 学习曲线结论(图 T4,paper_full.md §6.5)─────────────────────────────────
export const learning = {
  slopes: { literacy: 0.0014, risk: 0.0738, resilience: -0.0003 },
  figures: { literacy: 'T4_learning_literacy.png', risk: 'T4_learning_risk.png', resilience: 'T4_learning_resilience.png' },
  note: '素养与韧性的验证曲线末段已趋平(斜率≈0),数据量基本充分;风险的验证曲线到末端仍在上升——这正是风险主模型必须用全部 16 万行训练的原因。',
}

// ── 置换重要性 Top 8(paper/tables/importance_*.csv;字段中文取自 model-meta)──
export const importanceTop = {
  literacy: [
    { field: 'A50a', imp: 0.0214, std: 0.0039 },
    { field: 'J1', imp: 0.0205, std: 0.0055 },
    { field: 'A5', imp: 0.0193, std: 0.0037 },
    { field: 'A3a', imp: 0.018, std: 0.0036 },
    { field: 'M4', imp: 0.0161, std: 0.0022 },
    { field: 'A8', imp: 0.0136, std: 0.0029 },
    { field: 'J32', imp: 0.0109, std: 0.0027 },
    { field: 'M20', imp: 0.0094, std: 0.0015 },
  ],
  risk: [
    { field: 'J1', imp: 0.0882, std: 0.0091 },
    { field: 'A3a', imp: 0.0322, std: 0.0048 },
    { field: 'B14', imp: 0.0259, std: 0.003 },
    { field: 'A9', imp: 0.0196, std: 0.0038 },
    { field: 'M4', imp: 0.0192, std: 0.0024 },
    { field: 'J32', imp: 0.0084, std: 0.002 },
    { field: 'B4', imp: 0.0082, std: 0.0014 },
    { field: 'A50a', imp: 0.008, std: 0.0032 },
  ],
  resilience: [
    { field: 'J1', imp: 0.0553, std: 0.0061 },
    { field: 'A8', imp: 0.0219, std: 0.003 },
    { field: 'J32', imp: 0.0201, std: 0.0048 },
    { field: 'B14', imp: 0.0125, std: 0.0034 },
    { field: 'C4', imp: 0.0099, std: 0.0025 },
    { field: 'J3', imp: 0.0093, std: 0.0026 },
    { field: 'B4', imp: 0.009, std: 0.0023 },
    { field: 'M1_1', imp: 0.008, std: 0.0033 },
  ],
  note: '置换重要性回答“打乱哪个特征最伤害预测”,与基于分裂的重要性互补;三个任务的标尺不同,不应横向比较绝对数值。',
}

// ── 全量 5 折 OOF 混淆矩阵(model-meta.json;行=真实类,列=预测类)────────────
// 已按论文顺序校验行和 = 类别先验 × 样本量。
export const confusion = {
  literacy: {
    classes: ['低', '中', '高'],
    m: [
      [38879, 15646, 7093],
      [11310, 13718, 11222],
      [6754, 15096, 41249],
    ],
  },
  risk: {
    classes: ['保守', '平衡', '进取'],
    m: [
      [35865, 14074, 5128],
      [21693, 37744, 14984],
      [5840, 8730, 16909],
    ],
  },
  resilience: {
    classes: ['脆弱', '韧性充足'],
    m: [
      [35780, 6010],
      [13805, 64846],
    ],
  },
}

// ── 各类别 F1(梯度提升,测试集;paper/tables/perclass_report_*.csv)──────────
export const perClass = {
  literacy: [
    { cls: '低', f1: 0.646, p: 0.664, r: 0.629 },
    { cls: '中', f1: 0.323, p: 0.297, r: 0.353 },
    { cls: '高', f1: 0.659, p: 0.679, r: 0.64 },
  ],
  risk: [
    { cls: '保守', f1: 0.602, p: 0.56, r: 0.651 },
    { cls: '平衡', f1: 0.553, p: 0.615, r: 0.503 },
    { cls: '进取', f1: 0.476, p: 0.445, r: 0.511 },
  ],
  resilience: [
    { cls: '脆弱', f1: 0.772, p: 0.718, r: 0.835 },
    { cls: '韧性充足', f1: 0.863, p: 0.904, r: 0.825 },
  ],
}

// ── 决策树前 3 层规则(paper/tables/decision_rules_*.txt 逐字结构化)──────────
// branch 文案:对 one-hot 条件给“是/否”,对标准化数值条件保留阈值并注明单位。
function leaf(cls) { return { leaf: cls } }
export const treeRules = {
  literacy: {
    title: '金融素养 · 决策树前 3 层',
    root: {
      q: '是否有自设退休账户(IRA)?',
      no: {
        q: '是否参加雇主退休计划?',
        no: { q: '自评“擅长日常理财”(标准化)≤ −0.22?', yes: leaf('低'), no: leaf('低') },
        yes: { q: '性别是否为男?', no: leaf('中'), yes: leaf('高') },
      },
      yes: {
        q: '过去 5 年是否“从未”办过车辆抵押贷款?',
        no: { q: '年龄(标准化)≤ −0.14?', yes: leaf('低'), no: leaf('中') },
        yes: { q: '性别是否为女?', no: leaf('高'), yes: leaf('高') },
      },
    },
  },
  risk: {
    title: '风险偏好 · 决策树前 3 层',
    root: {
      q: '财务满意度(标准化)≤ 0.05?',
      yes: {
        q: '是否持有非退休投资?',
        no: { q: '年龄(标准化)≤ 0.48?', yes: leaf('保守'), no: leaf('保守') },
        yes: { q: '性别是否为女?', no: leaf('进取'), yes: leaf('平衡') },
      },
      no: {
        q: '年龄(标准化)≤ 0.48?',
        yes: { q: '财务满意度(标准化)≤ 0.13?', yes: leaf('进取'), no: leaf('进取') },
        no: { q: '是否持有非退休投资?', no: leaf('保守'), yes: leaf('平衡') },
      },
    },
  },
  resilience: {
    title: '财务韧性 · 决策树前 3 层',
    root: {
      q: '财务满意度(标准化)≤ −0.10?',
      yes: {
        q: '财务满意度(标准化)≤ −0.32?',
        yes: { q: '是否有自设退休账户(IRA)?', no: leaf('脆弱'), yes: leaf('脆弱') },
        no: { q: '是否有自设退休账户(IRA)?', no: leaf('脆弱'), yes: leaf('韧性充足') },
      },
      no: {
        q: '信用记录自评是否为“很好”?',
        no: { q: '信用记录自评是否为“较好”?', no: leaf('脆弱'), yes: leaf('韧性充足') },
        yes: { q: '信用卡数量(标准化)≤ 0.29?', yes: leaf('韧性充足'), no: leaf('脆弱') },
      },
    },
  },
  note: '以上分支全部由 CART 在真实标签上学出、深度经交叉验证选定;数值条件以标准化值表述(0 ≈ 样本均值)。',
}

// ── 论文局部 what-if 参考(paper/tables/local_whatif_resilience.csv)──────────
export const paperWhatIf = {
  baseline: 0.936,
  deltas: [
    { field: 'J32', name: '信用记录自评', delta: -0.045 },
    { field: 'A8', name: '家庭收入档', delta: 0.043 },
    { field: 'J3', name: '收支结构', delta: -0.034 },
    { field: 'B14', name: '持有投资', delta: 0.029 },
    { field: 'P51', name: '大额代际赠与', delta: 0.024 },
  ],
}

// ── What-if 实验台:可调特征面板(字段题面/选项运行时取自 model-meta)──────────
export const whatIfFields = [
  'J1', 'A8', 'J32', 'J3', 'B14', 'C4', 'C1', 'B2', 'A3a', 'A5', 'M1_1', 'M4', 'A50a',
]
export const whatIfPresets = [
  { key: 'avg', name: '平均用户', desc: '全部留空——模型用训练样本的中位数 / 众数填补,等价于论文中的“平均用户”。', answers: {} },
  {
    key: 'young', name: '年轻起步', desc: '20 多岁、收入与缓冲尚薄、未配置退休账户。',
    answers: { A3a: 1, A8: 3, J1: 4, J32: 3, J3: 3, B14: 2, C4: 2, C1: 2, B2: 1, A5: 6, M1_1: 4, M4: 4, A50a: 1 },
  },
  {
    key: 'solid', name: '稳健中坚', desc: '中年、收入中上、信用良好、投资与双退休账户齐备。',
    answers: { A3a: 4, A8: 7, J1: 8, J32: 5, J3: 1, B14: 1, C4: 1, C1: 1, B2: 1, A5: 6, M1_1: 6, M4: 5, A50a: 2 },
  },
]

// ── 端到端六步(paper_full.md §5 技术路线)───────────────────────────────────
export const pipelineSteps = [
  { t: '数据协调', d: '合并 2009–2024 六波州级样本,经“规范别名表”统一各波漂移的变量名(如年龄 A3 / A3Ar),映射写入元数据,口径可审计。', mod: 'data_io.py' },
  { t: '标签构造', d: '素养按 Big-5 标准答案计 0–5 题并三档化;风险按 J2 自报三段化;韧性按四组件加权合成 0–100 分、50 为界。全部来自真实作答。', mod: 'labels.py' },
  { t: '特征工程 · 防泄漏', d: '逐任务剔除标签来源题(素养去 M6–M10、风险去 J2、韧性去四道组件题);数值中位数填补 + 标准化,类别众数填补 + 独热;封装进 Pipeline。', mod: 'features.py' },
  { t: '交叉验证训练', d: '分层 5 折 out-of-fold:每折只被“没见过它”的模型预测,拼成全量诚实成绩;统一管线对比 LR / CART / RF / 梯度提升。', mod: 'train.py' },
  { t: '调参与诊断', d: '树深 3→不限逐档扫描、RF 网格搜索均以宏 F1 选优;留出集量化过拟合差距,学习曲线检验训练充分性。', mod: 'tuning.py' },
  { t: '解释与导出', d: '置换重要性 + 部分依赖 + 局部 what-if + 前 3 层规则四角互证;主模型连同预处理与校准导出为浏览器可运行的 model.json。', mod: 'explain.py · tree_report.py' },
]

// ── 样本底盘补充口径 ──────────────────────────────────────────────────────────
export const sampleNotes = {
  resilienceWhy: '2009 波缺少 J20(应急筹资)与 G20(医疗欠款)两题,无法合成韧性标签——我们不为其造“假标签”,故韧性任务有效样本为 120,441 行。',
  investorMerge: '另含 2015–2024 投资者专项调查 9,688 行,经 TRACK + NFCSID 与主样本精确匹配,用于补充投资者字段。',
}
