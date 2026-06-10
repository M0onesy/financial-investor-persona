# 金融人格 x 投资人格研究项目

本项目基于 FINRA Foundation 的 NFCS 真实问卷数据，构建三个监督学习任务：

- `literacy`：金融素养
- `risk`：风险偏好
- `resilience`：财务韧性

再把“金融素养 x 风险偏好”组合成 3x3 九宫格人格画像，并输出论文图表、模型文件、批量预测结果与单人测试结果。

详细解析与维护手册见 [notes/PROJECT_GUIDE.md](notes/PROJECT_GUIDE.md)。

## 1. 目录角色

```text
data/raw/         官方 NFCS 原始镜像目录
data/processed/   清洗后的稳定输入缓存
models/           训练好的模型与指标
paper/figures/    论文图
paper/tables/     论文表
notes/examples/   问卷模板与预测示例
src/config.py     全项目中控台
src/run_all.py    一键全流程总入口
```

## 2. 安装

```bash
pip install -r requirements.txt
```

## 3. PyCharm 一键全流程

当前默认用法就是：

1. 打开 [src/config.py](src/config.py)
2. 修改你要的运行参数
3. 在 PyCharm 里直接运行 [src/run_all.py](src/run_all.py)

默认配置已经改成最适合“一键完整复现”的口径：

- `USE_REAL_DATA = True`
- `NFCS_SCOPE = "tracking"`
- `REBUILD_PROCESSED = True`
- `RETRAIN = True`
- `RUN_FIGURES = True`

也就是默认会从 `data/raw/` 重新发现数据，重建 `data/processed/`，重训 `models/`，并重新生成 `paper/figures/` 和 `paper/tables/`。

### 最常改的配置

直接在 [src/config.py](src/config.py) 顶部修改：

- `NFCS_SCOPE = "tracking"`：跑 2009-2024 全量 tracking
- `NFCS_SCOPE = "year"`：切到单年模式
- `NFCS_YEAR = "2024"`：单年模式指定年份
- `NFCS_MAX_ROWS = 5000`：本地烟测，只抽样少量数据
- `RUN_FIGURES = False`：先不出图，只验证训练
- `ENABLE_XGBOOST = True`：把 XGBoost 加入模型对比

## 4. 命令行兼容入口

虽然现在主推荐是 PyCharm 直接运行，但命令行仍然保留：

```bash
python src/run_all.py
python -m src.run_all
```

环境变量也仍然可以覆盖 `config.py` 默认值，例如：

```bash
USE_REAL_DATA=1 NFCS_SCOPE=year NFCS_YEAR=2024 NFCS_MAX_ROWS=3000 python -m src.run_all
```

在 PowerShell 中可写为：

```powershell
$env:NFCS_SCOPE='year'
$env:NFCS_YEAR='2024'
python -m src.run_all
```

## 5. 单人或多人测试

推荐走“Excel 问卷版”。

### 第一步：生成问卷模板

```bash
python -m src.predict_persona --write-questionnaire notes/examples/persona_questionnaire_template.xlsx
```

### 第二步：填写问卷

打开 [notes/examples/persona_questionnaire_template.xlsx](notes/examples/persona_questionnaire_template.xlsx)，在 `问卷填写` sheet 里填写。

- 每行 1 个受试者
- 每列 1 道题
- 标题带“必填”的列必须填写

### 第三步：生成结果

```bash
python -m src.predict_persona --input notes/examples/persona_questionnaire_template.xlsx --output notes/examples/persona_test_result.xlsx
```

结果会写到：

- [notes/examples/persona_test_result.xlsx](notes/examples/persona_test_result.xlsx)

输出字段包括：

- 三任务预测类别
- `resilience_score`
- 九宫格人格中英文名与描述
- 各类别概率
- `model_*` 标准化输入回显

### CSV 稳定版

如果你要程序化或批量处理，也可以继续使用 CSV：

```bash
python -m src.predict_persona --write-template notes/examples/persona_test_template.csv
python -m src.predict_persona --input notes/examples/persona_test_template.csv --output notes/examples/persona_test_result.csv
```

## 6. 主要产物在哪看

- 模型文件：`models/*.pkl`
- 模型指标：`models/metrics.json`
- 论文图：`paper/figures/F*.png`
- 论文表：`paper/tables/*.csv`
- 清洗缓存：`data/processed/*.csv`

## 7. 网站部署与模型导出

如果使用本仓库随附的 [finance-persona-web](finance-persona-web) 静态站，最终上线不需要后端，也不需要把 `.pkl` 模型部署到服务器。部署包只需要 Vite 构建出的静态文件，其中 `public/model.json` 是由当前模型导出的浏览器可推理版本，`public/model-meta.json` 是轻量题目/指标/人格元数据。

重新生成网站模型文件时，需要在本地分析项目中保留：

- [src/predict_persona.py](src/predict_persona.py)
- [src/persona.py](src/persona.py)
- [src/config.py](src/config.py)
- `models/literacy_main.pkl`
- `models/risk_main.pkl`
- `models/resilience_main.pkl`
- `models/metrics.json`

然后运行：

```bash
python finance-persona-web/model-export/export_model.py --validation-cases 200
```

脚本会写入 `finance-persona-web/public/model.json` 与 `finance-persona-web/public/model-meta.json`；网站运行时读取这两个 JSON 和静态图片。

更完整的交接说明见 [notes/PROJECT_GUIDE.md](notes/PROJECT_GUIDE.md)。

## 8. 本次升级新增(树类分析增强版)

在原有真实数据建模基础上,本版本新增/改进了以下内容,以对标课程参考范例并增强可解释性:

**新增模块(`src/`)**
- `tuning.py` — **模型参数选定依据与过拟合控制**:对每个任务用 5 折交叉验证扫描决策树 `max_depth`(画出"深度选择曲线",见 `paper/figures/T1_depth_*.png`)、对随机森林做 `n_estimators × max_depth` 网格搜索,并在 75/25 留出集上报告**训练-测试 Macro-F1 差距**(过拟合诊断),结果汇总于 `paper/tables/tuning_summary.json`。
- `tree_report.py` — **决策树可视化 + 题目级/选项级特征重要性**(`T2_*`、`T3_*`)、**各类别 precision/recall/F1 报告**(`T5_perclass_*`)、以及**决策树 if-else 规则导出**(`paper/tables/decision_rules_*.txt`)。三任务各出一套。
- `tuning.py` 另含**学习曲线**(`T4_learning_*.png`),用于诊断"训练不足"(更多数据是否还能提升)。
- `make_persona_assets.py` — 为九种人格绘制**原创扁平图标**(`paper/figures/personas/*.png`)并拼成**九宫格人格图鉴**(`P0_persona_gallery.png`)。
- `cn_labels.py` / `cn_font.py` — 中文字段/取值标签字典 + 稳健的 Noto CJK 字体绑定:**所有图表不再出现 A8/J2 等原始字段名,且中文不乱码**。

**报告**
- `paper/理财人格x投资人格_完整论文.md` — 当前论文主文档,已经把原主论文与树模型专项报告合并为单一完整论文,包含实证研究正文、树模型分析增强章节、金融人格图鉴与可复现性声明。

**配置(`src/config.py` 新增 H 节)**
- `FIT_MAX_ROWS`(默认 `0`=全量):单核环境下可设为如 `50000` 做分层子采样训练预览与烟测。当前仓库随附的 `models/*.pkl`、`models/metrics.json` 与论文主图为全量 LightGBM 口径；调参与学习曲线等耗时诊断仍可按配置使用子样本。
- `TUNE_MAX_ROWS` / `DT_DEPTH_GRID` / `RF_GRID` / `TREE_VIZ_TASK` — 调参与决策树报告的规模与口径。
- `RUN_TUNING` / `RUN_TREE_REPORT` / `RUN_PERSONA_ASSETS` — 这三个附加阶段已接入 `run_all.py`,默认随主流程一起跑。

## 9. 接入 data 后立即重跑(两种方式)

本仓库**不内置原始数据**(体积大且免费公开)。准备好数据后即可一键重跑、生成全新结果:

- **方式 A(推荐,从原始数据重建)**:把官方 NFCS 目录放到 `data/raw/`(保持下载时的目录结构),保持 `REBUILD_PROCESSED=True`,运行 `python -m src.run_all`。
- **方式 B(直接用已处理 CSV)**:把 `nfcs_2009_2024_tracking_model_ready.csv` 与 `..._with_labels.csv` 放到 `data/processed/`,并将 `src/config.py` 中 `REBUILD_PROCESSED` 设为 `False`,再运行。

> 数据下载地址与各波次直链见 `paper/理财人格x投资人格_完整论文.md` 参考文献 [12]:https://finrafoundation.org/nfcs-data-and-downloads  
> 列名跨波差异已在 `data_io.py` 的 `CANONICAL_ALIASES` 做标准化;若遇新别名,在该字典补一行即可。


## 10. 论文与可复现性(学术版)

`paper/理财人格x投资人格_完整论文.md` 是当前唯一的论文主文档,已经把原 `paper/paper.md` 与 `paper/树模型分析报告.md` 合并为**单一完整论文**。内容包含:摘要、引言、相关工作、数据、**分类依据与标签构造(§4,明确每个标签阈值的依据与防泄漏)**、特征工程与数据处理流程(§5,逐步)、建模方法(§6,含交叉验证选参、过拟合的训练-测试差距、学习曲线的训练充分性诊断、概率校准)、结果(§7,九个小节)、讨论、局限、结论、树模型分章详解,以及**可复现性声明**(产物→生成脚本的对应表)。

**全部图表与表格(除 `paper/figures/personas/` 下 9 个原创人格图标外)均由 `src/` 代码生成**,运行 `python -m src.run_all` 即可一键复现。新增数据侧图 **F15(三任务类别分布)** 与 **F16(财务韧性 0–100 分布与阈值)** 已接入流程。
