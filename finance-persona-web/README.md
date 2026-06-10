# 金融人格 · 理财 x 投资测试网站

一个基于 **Vue 3 + Vite** 的纯静态多页面网站。用户回答 28 个按钮选择题后，浏览器会用随站发布的轻量 `public/model-meta.json` 先渲染问卷，并在需要推理时加载完整 `public/model.json`，用当前项目导出的 **LightGBM / 梯度提升 + isotonic 校准管线**完成本地推理，给出「金融素养 x 风险偏好」九宫格人格与 0-100 财务韧性分。

全程零后端，适合部署到 Tencent EdgeOne、GitHub Pages、Netlify 或任意静态托管。用户作答不会上传到服务器。

## 核心特性

- **当前模型口径**：`model.json` 与 `model-meta.json` 由仓库根目录的 `models/*.pkl`、`models/metrics.json`、`paper/tables/*.csv` 和 `src/persona.py` 导出，是网站推理与展示的单一数据源。
- **浏览器端机器学习推理**：`src/rf.js` 实现零依赖 LightGBM 树推理、缺失值填补、标准化、one-hot 编码、isotonic 校准与概率归一化。
- **真实指标展示**：方法页直接读取 `model.json` 中的 5 折 OOF 指标。当前主模型指标为金融素养 macro-F1 0.556 / balanced accuracy 0.554，风险偏好 0.553 / 0.565，财务韧性 0.825 / 0.840。
- **28 题动态问卷**：题目、选项、编码方式都来自导出的模型 JSON；年龄与信用卡数量也使用分档按钮选项，避免自由输入。
- **完整静态内容**：首页、测试、结果、数据分析、九型图鉴、方法页均通过 hash 路由运行，刷新不需要服务器重写。
- **可交互的研究全景（v2 升级）**：「数据分析」与「方法与模型」两页重建为 14 座深色「实验台」：
  - 数据页 LAB 01–06：六波样本底盘、**标签构造实验台**（Big-5 三态作答 / J2 滑杆 / 韧性四组件加权计算器）、可点按的真实分布、跨年趋势双轴折线（逐年读数）、相关性先验、九宫格交互分布；
  - 方法页 LAB 01–08：学出来的树 vs 人工 if-else（前 3 层真实规则树可展开）、端到端六步可点流程、四类模型对比（任务 × 指标切换，可加看 XGBoost / HistGB）、深度扫描曲线（±1σ 带 + 最优点）、过拟合哑铃图、学习曲线、置换重要性（点按看原始题面）、OOF 混淆矩阵热力图；
  - **LAB 08 What-if 实验台**：按需加载完整 `model.json`，在浏览器里实时运行同一 LightGBM——改任意条件即重算三轴画像与韧性分，逐项给出「相对平均用户」的概率贡献（平均用户 = 模型自身的中位数 / 众数填补，与论文 §7.7 局部 what-if 同口径），并对所选变量做真实的局部依赖扫描。
  - 全部图表为手写 SVG，无图表库依赖；数据硬编码于 `src/data/research.js`，逐块注明论文产物来源（`paper/tables/*.csv`、图 2 / 5 / 13 等）。

## 技术栈

| 方面 | 选型 |
|---|---|
| 框架 | Vue 3 (`<script setup>` SFC) |
| 构建 | Vite 6 |
| 路由 | vue-router 4 (`createWebHashHistory`) |
| 模型推理 | 原生 JavaScript，无运行时第三方 ML 依赖 |
| 状态 | 轻量 `reactive` store + `sessionStorage` |
| 部署 | 纯静态 `dist/` |

## 目录结构

```text
finance-persona-web/
├─ index.html
├─ package.json
├─ vite.config.js
├─ public/
│  ├─ model.json              # v2 LightGBM / calibrated pipeline 完整推理模型
│  ├─ model-meta.json         # 轻量题目、指标与人格元数据
│  ├─ figures/                # 首页与数据页图表
│  └─ favicon.svg
├─ src/
│  ├─ rf.js                   # 前端 LightGBM + isotonic 推理
│  ├─ store.js                # 加载模型、保存作答、计算结果
│  ├─ data/content.js         # 全站文案
│  ├─ data/research.js        # 实验台数据源（逐块注明论文 tables/figures 来源）
│  ├─ components/
│  │  └─ labs/                # LabPanel / SegTabs / Lightbox / RuleTree / WhatIfLab
│  └─ views/
├─ validate_sfc.mjs           # 离线校验:用 @vue/compiler-sfc 编译全部 .vue
└─ model-export/
   ├─ export_model.py         # 从当前 pkl/metrics/tables 导出 public/model.json
   └─ validate_model.mjs      # Node 端核对 JS 推理与 Python 导出样本
```

## 本地开发

需要 **Node.js >= 18**，推荐 20/22。

> **本次升级后请重新构建**：交互升级改动了源码，旧的 `dist/` 已从交付包中移除以免误部署。
> 此外 `node_modules`（若存在）是在 Windows 上安装的，其中 esbuild 只含 `win32-x64` 二进制——在 macOS / Linux 上请先删除 `node_modules` 再 `npm install`。

```bash
npm install
npm run dev
npm run build
npm run preview
```

## 模型说明

当前 `public/model.json` schema 为 `version: 2`、`kind: "calibrated_lightgbm_pipeline"`，包含完整前端推理所需内容：

- 28 道可作答题的字段、题干、选项与编码值；
- 三个任务的预处理参数、LightGBM 树结构和 isotonic 校准器；
- 来自 `models/metrics.json` 的当前 5 折 OOF 指标；
- 九宫格人格映射、人格分布表与财务韧性分说明。

`public/model-meta.json` 只保留题目、指标、人格映射与韧性说明，不包含树结构和校准器，用于让问卷、图鉴和方法页更快打开。

任务口径：

1. **金融素养**：Big-5 客观题答对数构成低 / 中 / 高标签。
2. **风险偏好**：J2 自报投资风险意愿构成保守 / 平衡 / 进取标签。
3. **财务韧性**：应急筹资、储蓄、账单与债务组合构成脆弱 / 韧性充足标签。

随机森林与决策树仍保留在研究报告中，作为模型对比、课程要求与可解释性材料；网站当前上线推理使用全量 LightGBM 主模型。

## 重新生成 `model.json`

在仓库根目录运行：

```bash
python finance-persona-web/model-export/export_model.py --validation-cases 200
```

脚本会读取根目录的 `models/literacy_main.pkl`、`models/risk_main.pkl`、`models/resilience_main.pkl`、`models/metrics.json`、`paper/tables/persona_grid_distribution.csv` 与 `src/persona.py`，然后写入：

```text
finance-persona-web/public/model.json
finance-persona-web/public/model-meta.json
finance-persona-web/model-export/export/validation_cases.json
```

核对浏览器推理与导出样本：

```bash
cd finance-persona-web
node model-export/validate_model.mjs
```

验证要求是三任务预测类别完全一致，概率最大误差不超过 `1e-5`。

## 部署

本站是纯静态产物，且使用 hash 路由，因此不需要后端服务，也不需要 SPA 回退规则。

```bash
npm run build
```

将 `dist/` 上传到任意静态托管即可。运行时只需要构建产物中的静态文件，不需要 Python、`.pkl` 模型或数据库。

## 二次开发

- **改文案**：编辑 `src/data/content.js` 和各 `src/views/*.vue`。
- **改图表**：把图片放入 `public/figures/`，再更新 `content.js` 或页面引用。
- **改人格名称 / 描述 / 配色**：更新根项目 `src/persona.py` 后重新导出 `model.json`。
- **改题目或模型**：更新根项目特征/模型后重新运行 `model-export/export_model.py`；前端会按新版 `model.json` 自动渲染问卷。

## 数据来源与免责声明

- **数据来源**：FINRA Investor Education Foundation · National Financial Capability Study (NFCS) 2009-2024。<https://finrafoundation.org/nfcs-data-and-downloads>
- **免责声明**：本测试基于美国 NFCS 调查样本训练，结果是统计推断与教育参考，不构成任何投资建议。
