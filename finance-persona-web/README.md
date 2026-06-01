# 金融人格 · 理财 × 投资 — MBTI 式金融人格测试网站

一个基于 **Vue 3 + Vite** 的多子页静态展示网站。用户回答十余个轻松的问题,由一组**在真实 NFCS 调查数据上训练好的随机森林模型**(已导出为浏览器可运行的 `model.json`)在**浏览器端**完成推理,推断其「金融素养 × 风险偏好」并落入九种金融人格之一,同时给出一份 0–100 的「财务韧性分」。

> 设计风格:象牙纸底 + 海军蓝墨 + 黄铜金点缀的「金融编辑 / 私人银行风」,衬线标题、细账本网格质感与细腻动效,刻意区别于一般人格测试的清新风,贴合“金融”主题。全程纯静态、零后端,适合部署到 **Tencent EdgeOne**(或任意静态托管)。

---

## ✨ 核心特性

- **真·机器学习驱动**:核心分类不是写死的 if-else,而是在 ~16 万真实样本上训练、并经 5 折交叉验证的随机森林。三个模型(素养 / 风险 / 韧性)被导出为单一 `model.json`。
- **纯浏览器端推理**:`src/rf.js` 是一份**零依赖**的随机森林推理引擎,直接读取 `model.json` 运行。**你的回答不会上传到任何服务器**。该 JS 推理已用 Node 与原始 scikit-learn 模型逐样本核对,**40 个样本 × 3 任务 = 120/120 完全一致**。
- **多子页 + 路由过渡**:首页 / 测试 / 结果 / **数据分析** / 九型图鉴 / 方法与模型,使用 `vue-router` 的 **hash 模式**——静态托管零配置,刷新不 404。导航栏带**当前页下划线指示**与 hover 动效。
- **九型人格图鉴**:9 个原创**内联 SVG 徽标**(矢量、可无限缩放),每种人格配色、标语与趣味长描述。
- **响应式 + 无障碍**:移动端自适应,`prefers-reduced-motion` 友好。

---

## 🧱 技术栈

| 方面 | 选型 |
|---|---|
| 框架 | Vue 3(`<script setup>` SFC) |
| 构建 | Vite 6 |
| 路由 | vue-router 4(createWebHashHistory) |
| 模型推理 | 原生 JavaScript(无第三方库) |
| 状态 | 轻量 `reactive` store + `sessionStorage` 持久化 |
| 字体 | 纯系统字体栈(标题用系统衬线 Georgia/宋体族,正文用系统无衬线 PingFang/微软雅黑族),无任何外部字体请求 |

---

## 📂 目录结构

```
finance-persona-web/
├─ index.html                 # 入口(含 Google Fonts)
├─ package.json
├─ vite.config.js             # base: './' —— 可部署在任意路径
├─ public/
│  ├─ model.json              # ★ 训练好的随机森林(运行时按需 fetch)
│  └─ favicon.svg
├─ src/
│  ├─ main.js
│  ├─ App.vue                 # 外壳:导航 + 路由过渡 + 页脚
│  ├─ rf.js                   # ★ 零依赖随机森林推理(与 sklearn 一致)
│  ├─ store.js                # 加载模型 / 保存作答 / 计算结果
│  ├─ router/index.js         # hash 路由
│  ├─ styles/tokens.css       # 设计变量(配色/字体/圆角/动效)
│  ├─ data/content.js         # 全站文案(维度介绍/方法/免责声明)
│  ├─ components/
│  │  ├─ NavBar.vue  AppFooter.vue
│  │  ├─ ProgressBar.vue  ScoreMeter.vue
│  │  └─ PersonaEmblem.vue    # 9 种原创 SVG 徽标
│  └─ views/
│     ├─ HomeView.vue         # 首页(英雄区 + 数据背书 + 三维度 + 洞察/九型预览)
│     ├─ DataView.vue         # 数据分析(真实图表 + 叙述)
│     ├─ QuizView.vue         # 测试(逐题作答 / 进度 / 前后切换)
│     ├─ ResultView.vue       # 结果(人格大卡 + 置信度 + 韧性环形分)
│     ├─ GalleryView.vue      # 九型图鉴
│     └─ MethodView.vue       # 方法与模型(平实介绍 + 真实 CV 成绩单)
└─ model-export/
   └─ export_rf.py            # ★ 由原始数据/模型复现 model.json 的脚本
```

---

## 🚀 本地开发

需要 **Node.js ≥ 18**(推荐 20/22)。

```bash
# 1. 安装依赖
npm install

# 2. 本地开发(热更新,默认 http://localhost:5173)
npm run dev

# 3. 生产构建(产物输出到 dist/)
npm run build

# 4. 本地预览构建产物
npm run preview
```

---

## 🤖 模型说明与复现

### 它是怎么工作的

1. **标签来自真实问卷**:金融素养用 Big-5 客观题(0–5 答对数 → 低/中/高);风险偏好用受访者自报的投资风险意愿(→ 保守/平衡/进取);财务韧性用应急筹资、储蓄、账单与债务组合(→ 脆弱/韧性充足)。
2. **输入是可作答的特征**:测试中的 16 道题对应年龄、性别、学历、收入档、是否持有投资/退休账户、财务满意度、信用自评、自评理财能力等——**每个任务都已剔除其标签来源题以防泄漏**。
3. **三个随机森林**:各 60 棵树,在分层子样本上训练。导出的 `model.json` 包含每棵树的结构、问卷题目与选项、九宫格人格映射及元数据。
4. **诚实的成绩单**(5 折交叉验证宏 F1,见网站「方法」页与 `model.json`):金融素养 ≈ 0.53,风险偏好 ≈ 0.53,财务韧性 ≈ 0.81。财务韧性最易预测,素养与风险为中等可预测——与「客观资源约束比主观知识/态度更易被特征解释」一致。

### 重新生成 `model.json`

`model.json` 由 `model-export/export_rf.py` 生成。该脚本依赖**主分析项目**的真实数据与 `src/persona.py`(人格定义)。复现步骤:

```bash
# 在主分析项目(含 data/processed 与 src/)根目录下:
python export_rf.py        # 产出 export/model.json
# 然后用 Node 核对推理一致性(可选),最后把 model.json 拷到本站 public/
```

> `model.json` 约 4.7 MB,EdgeOne 会自动 gzip(传输约 ~1 MB);站点在进入测试时才按需 `fetch`,并带加载动画。

### 关于中文本地化(重要)

问卷中的**收入(人民币档位)**、**职工基本养老保险 / 企业年金**、**个人养老金 / 商业养老保险**等为面向中文用户的本地化表述;但模型仍以**原始美国 NFCS 样本**训练,这些字段在模型内部按**相对档位 / 是否持有**理解,而非按人民币绝对金额。因此中文版结果应作为**自我认识与教育参考**,而非精确测量。信用卡题的“没有(0 张)”对应 NFCS 中“无信用卡”这一真实取值,模型已在该取值上训练。

---

## ☁️ 部署到 Tencent EdgeOne

本站是纯静态产物(`dist/`),且使用 **hash 路由**,因此**无需任何 URL 重写规则**。任选其一:

### 方式 A:EdgeOne Pages 关联 Git 仓库(推荐)

1. 把本项目推送到 GitHub / GitLab 等仓库。
2. 登录 **腾讯云 EdgeOne 控制台 → Pages → 创建项目 → 导入 Git 仓库**。
3. 构建配置:
   - **框架预设**:Vue / Vite(或「其它」)
   - **安装命令**:`npm install`
   - **构建命令**:`npm run build`
   - **输出目录**:`dist`
4. 部署完成后即获得 `*.edgeone.app` 域名,可再绑定自定义域名并自动签发证书。

### 方式 B:直接上传构建产物

```bash
npm run build      # 生成 dist/
```
在 EdgeOne Pages **「直接上传」** 中上传整个 `dist/` 目录即可。

### 方式 C:EdgeOne CLI

```bash
npm i -g edgeone
edgeone pages init      # 按提示登录与初始化
npm run build
edgeone pages deploy ./dist
```

> 若你改用 `createWebHistory`(去掉 URL 中的 `#`),则需在 EdgeOne 配置「SPA 回退」:将未命中的路径重写到 `/index.html`。当前默认 hash 模式无需此步。

---

## 🎨 二次开发

- **改文案**:`src/data/content.js`(维度介绍、方法说明、免责声明)。
- **改配色 / 字体 / 圆角**:`src/styles/tokens.css` 顶部的 CSS 变量(如 `--jade`、`--gold`、`--paper`)。
- **改人格名称 / 描述 / 配色**:在主项目的 `src/persona.py` 修改后重跑 `export_rf.py` 重新导出。
- **增删题目或更换模型**:在 `export_rf.py` 的 `QUIZ` 规格里增删题目并重训导出;`model.json` 即问卷与模型的**单一数据源**,前端会自动按其渲染题目,无需改前端代码。

---

## 📜 数据来源与免责声明

- **数据来源**:FINRA Investor Education Foundation · National Financial Capability Study(NFCS)2009–2024。<https://finrafoundation.org/nfcs-data-and-downloads>
- **免责声明**:本测试基于美国 NFCS 调查样本训练,结果为**统计推断而非精确测量**,且**不构成任何投资建议**。NFCS 为非概率配额样本,结论仅供自我认识与教育参考。

## License

代码可用于学习与课程作业用途。NFCS 数据版权归 FINRA Foundation 所有,请遵循其使用条款。
