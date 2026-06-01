# PROJECT_GUIDE

这份文档是当前仓库的主解析文档。目标不是只告诉你“命令怎么跑”，而是让接手者看完后能清楚知道：

- 项目研究什么
- 数据从哪里来，怎么进入模型
- 在哪里改配置，怎么一键跑完整流程
- 单人测试问卷填哪里，运行哪个入口，结果输出到哪
- 做网站时如何导出 `model.json` / `model-meta.json`，以及最终静态部署是否需要 `models/`
- `src/` 每个模块、每个核心函数负责什么，改动后会影响哪里

如果你手头还有旧 walkthrough、早期设计文档或课堂草稿，与本文件不一致时，以当前代码和本文件为准。

## 1. 项目一句话

本项目使用 NFCS 真实调查数据训练三个模型：

- 金融素养 `literacy`
- 风险偏好 `risk`
- 财务韧性 `resilience`

然后把“金融素养 x 风险偏好”映射成 3x3 九宫格金融人格，并输出：

- 训练模型
- 论文指标
- 论文图表
- 单人或多人问卷预测结果

## 2. 你现在最先要知道的事

### 2.1 在 PyCharm 里怎么一键跑全流程

现在的主用法不是 PowerShell，而是：

1. 打开 [src/config.py](../src/config.py)
2. 修改你要的配置
3. 在 PyCharm 里直接运行 [src/run_all.py](../src/run_all.py)

默认配置已经是“完整重跑”口径：

- `USE_REAL_DATA = True`
- `NFCS_SCOPE = "tracking"`
- `REBUILD_PROCESSED = True`
- `RETRAIN = True`
- `RUN_FIGURES = True`

也就是默认会从 `data/raw/` 开始，一路跑到：

- `data/processed/`
- `models/`
- `paper/figures/`
- `paper/tables/`

### 2.2 如果只是给别人做一次测试

最简单的路径是：

1. 生成问卷模板  
   `python -m src.predict_persona --write-questionnaire notes/examples/persona_questionnaire_template.xlsx`
2. 打开 [notes/examples/persona_questionnaire_template.xlsx](examples/persona_questionnaire_template.xlsx)，在 `问卷填写` sheet 填数据
3. 运行预测  
   `python -m src.predict_persona --input notes/examples/persona_questionnaire_template.xlsx --output notes/examples/persona_test_result.xlsx`
4. 到 [notes/examples/persona_test_result.xlsx](examples/persona_test_result.xlsx) 看结果

### 2.3 做网站时 `models/` 要不要上传

最终静态网站不需要上传 `models/*.pkl`，也不需要后端。

当前站点在 [finance-persona-web](../finance-persona-web) 下，部署时只发布 Vite 构建出的 `dist/`。浏览器运行时会读取随站发布的 `public/model-meta.json` 和 `public/model.json`；它们由本地导出脚本把当前 `models/*.pkl`、`models/metrics.json`、人格映射和论文表格转成可前端展示与推理的 LightGBM / 校准管线。

重新导出：

```bash
python finance-persona-web/model-export/export_model.py --validation-cases 200
cd finance-persona-web
node model-export/validate_model.mjs
```

`models/*.pkl` 仍是分析项目和导出阶段的权威源，但不进入最终静态托管产物。

## 3. 当前数据口径

当前真实论文默认口径是：

- 主输入：`data/raw/` 下的官方 NFCS 镜像目录
- 默认范围：`NFCS_SCOPE="tracking"`
- 主样本：`NFCS 2024 State Tracking Data 250623.csv`
- 覆盖年份：2009 / 2012 / 2015 / 2018 / 2021 / 2024
- 处理后缓存：`data/processed/nfcs_2009_2024_tracking_model_ready.csv`

Investor tracking 不作为三任务主样本主体，只作为投资字段补充和稳健性辅助来源。

## 4. 目录地图

| 路径 | 作用 | 是否手工维护 |
|---|---|---|
| [data/raw](../data/raw) | 官方原始数据镜像 | 是，手工放入 |
| [data/processed](../data/processed) | 清洗后的稳定缓存 | 否，可再生成 |
| [data/synthetic](../data/synthetic) | 无 raw 时的 fallback 合成数据 | 一般不用手工改 |
| [models](../models) | 训练好的模型与指标 | 运行生成 |
| [paper/figures](../paper/figures) | 论文图 | 运行生成 |
| [paper/tables](../paper/tables) | 论文表 | 运行生成 |
| [notes/examples](examples) | 问卷模板、CSV 模板、示例结果 | 可以保留示例 |
| [src](../src) | 全部核心代码 | 是 |

## 5. 端到端数据流

完整链路是：

```text
data/raw 官方镜像
  -> src/data_io.py 自动发现文件、标准化列名、合并 Investor
  -> data/processed/*.csv / *_metadata.json
  -> src/labels.py 构造三任务标签
  -> src/features.py 选择特征并建立预处理器
  -> src/train.py 交叉验证、训练、校准、落盘模型
  -> models/*.pkl + models/*.json
  -> src/explain.py 重要性和 what-if
  -> src/visualize.py 生成 F1-F16 图
  -> paper/tables/*.csv + paper/figures/*.png
  -> src/persona.py / src.predict_persona.py 对外做问卷推理
```

## 6. `config.py` 中控台怎么用

[src/config.py](../src/config.py) 现在是唯一中控台。其他模块不应该再自行去读环境变量或藏硬编码参数。

### 6.1 A. 一键运行主开关

这是最常改的一组：

| 配置 | 作用 | 常见改法 |
|---|---|---|
| `USE_REAL_DATA` | 是否使用真实 NFCS 数据 | `False` 时走合成 fallback |
| `NFCS_SCOPE` | 数据范围 | `"tracking"` 或 `"year"` |
| `NFCS_YEAR` | 单年模式年份 | 例如 `"2024"` |
| `REBUILD_PROCESSED` | 是否重建 processed 缓存 | 开发中常切成 `False` |
| `RETRAIN` | 是否强制重训模型 | 看结果复现时一般保持 `True` |
| `NFCS_MAX_ROWS` | 抽样烟测规模 | 如 `3000`、`5000` |
| `ENABLE_XGBOOST` | 是否把 XGBoost 纳入模型池 | 做对比实验时开启 |
| `TASKS_TO_RUN` | 这次跑哪些任务 | 可设成 `("resilience",)` |

### 6.2 B. 阶段控制

这一组控制 `run_all.py` 每个大阶段是否执行：

| 配置 | 控制内容 |
|---|---|
| `RUN_TRAINING` | 是否训练或复用模型 |
| `RUN_GLOBAL_IMPORTANCE` | 是否生成 `importance_*.csv` |
| `RUN_LOCAL_WHATIF` | 是否生成 `local_whatif_resilience.csv` |
| `RUN_FIGURES` | 是否生成论文图 |
| `FIGURES_TO_GENERATE` | 具体生成哪些 F 图 |
| `EXPORT_PERSONA_GRID_TABLE` | 是否导出九宫格分布表 |

### 6.3 C. 训练与校准超参

| 配置 | 作用 |
|---|---|
| `RANDOM_SEED` | 全局随机种子 |
| `N_SPLITS` | OOF 交叉验证折数上限 |
| `CALIBRATION_MAX_CV` | 概率校准折数上限 |

### 6.4 D. 模型库超参

模型参数现在都在这里：

- `LR_PARAMS`
- `CART_PARAMS`
- `RF_PARAMS`
- `LGBM_PARAMS`
- `XGB_PARAMS`
- `HISTGB_PARAMS`
- `PRIMARY_MODEL_PRIORITY`

也就是说，如果你想调 LightGBM、随机森林、HistGB，不要去 `models.py` 里搜字面量，先改 `config.py`。

### 6.5 E. 解释分析超参

| 配置 | 作用 |
|---|---|
| `IMPORTANCE_SAMPLE_SIZE` | permutation importance 抽样规模 |
| `IMPORTANCE_N_REPEATS` | 打乱重复次数 |
| `IMPORTANCE_TOP_K` | 输出前多少个重要特征 |
| `LOCAL_WHATIF_TOP_K` | 输出多少个局部影响特征 |
| `LOCAL_WHATIF_TARGET_CLASS` | 局部解释的目标类别 |
| `LOCAL_WHATIF_SAMPLE_INDEX` | 默认解释第几条样本 |

### 6.6 F. 图表生成超参

| 配置 | 作用 |
|---|---|
| `FIGURE_DPI` | 图像保存清晰度 |
| `PDP_FEATURES` | PDP 优先绘制哪些特征 |
| `PDP_SAMPLE_SIZE` | PDP 抽样规模 |
| `PDP_GRID_RESOLUTION` | PDP 网格分辨率 |
| `FONT_CANDIDATES` | 中文字体候选 |
| `PALETTE` | 全局配色 |

### 6.7 G. 固定研究定义

这一组不是“运行开关”，而是研究定义本身：

- `LIT_ITEMS`
- `LIT_ANSWER_KEY`
- `RISK_VAR_SXS`
- `B10_TO_RISK`
- `RES_VARS`
- `RES_BINARY_CUTOFF`
- `ALL_FEATURE_POOL`
- `NUMERIC_FEATURES`
- `LEAK_GUARD`

改这里，就等于改论文口径，必须同步检查数据字典、论文正文和结果。

## 7. PyCharm 一键运行到底做了什么

现在 [src/run_all.py](../src/run_all.py) 会按阶段执行：

1. 从 `data/raw/` 或 `data/processed/` 加载数据
2. 构造标签并缓存 `*_with_labels.csv`
3. 根据 `RUN_TRAINING` / `RETRAIN` 决定训练还是复用模型
4. 根据配置生成 importance 与 local what-if
5. 根据 `FIGURES_TO_GENERATE` 出论文图
6. 导出九宫格分布表

它启动时会先打印一份配置摘要，方便你在 PyCharm 控制台直接确认这次到底按什么口径跑。

## 8. 网站团队接手指南

### 8.1 当前网站最适合复用哪个入口

静态网站直接复用 [finance-persona-web](../finance-persona-web)。核心入口是：

1. `finance-persona-web/model-export/export_model.py`：把当前 pkl 模型导出成 `public/model.json` 与轻量 `public/model-meta.json`
2. `finance-persona-web/src/rf.js`：浏览器端 LightGBM + isotonic 校准推理
3. `finance-persona-web/src/store.js`：加载模型、保存作答、计算结果

Python 侧的 `src.predict_persona.predict_dataframe(df)`、`predict_file()` 和 `src.persona.PersonaEngine` 仍用于本地批量预测、Excel/CSV 流程或研究复核，不再作为网站上线的后端依赖。

### 8.2 网站最少需要哪些文件

开发和重新导出时需要：

- [models/literacy_main.pkl](../models/literacy_main.pkl)
- [models/risk_main.pkl](../models/risk_main.pkl)
- [models/resilience_main.pkl](../models/resilience_main.pkl)
- [models/metrics.json](../models/metrics.json)
- [src/persona.py](../src/persona.py)
- [src/predict_persona.py](../src/predict_persona.py)
- [paper/tables/persona_grid_distribution.csv](../paper/tables/persona_grid_distribution.csv)

最终部署时只需要 `finance-persona-web/dist/` 里的静态文件。`models/*.pkl`、Python 源码和原始数据不需要进入线上站点。

### 8.3 网站怎么接模型

推荐模式：

1. 在本地运行 `export_model.py` 生成 `public/model.json` 和 `public/model-meta.json`
2. 用 `validate_model.mjs` 核对 JS 推理与 Python 模型导出样本一致
3. 运行 `npm run build`
4. 上传 `dist/` 到静态托管

问卷题目、选项、指标和人格映射在轻量 `model-meta.json` 内；预处理参数、LightGBM 树和校准器在完整 `model.json` 内。前端不需要暴露 `A3a`、`B14`、`P51` 这类 NFCS 编码给用户，只按导出的中文题干和选项渲染。

### 8.4 上线前要检查什么

- `public/model.json` 是否为 `version: 2`、`kind: "calibrated_lightgbm_pipeline"`
- `model-meta.json` 是否包含 28 个可作答特征和三任务当前指标，且不包含大体积树结构
- `node model-export/validate_model.mjs` 是否通过
- `npm run build` 是否通过
- 首页和 `content.js` 引用的图片是否都存在于 `public/figures`
- 页面文案是否仍把当前上线模型误写成旧版随机森林或 16 题

## 9. 结果文件怎么看

### 9.1 模型与指标

重点看：

- [models/metrics.json](../models/metrics.json)
- [models/params.json](../models/params.json)

最值得关注的字段：

- `n`
- `n_by_year`
- `n_features`
- `features`
- `main_model`
- `oof_metrics`
- `confusion_matrix`
- `data_signature`

### 9.2 论文图和表

看这两个目录：

- [paper/figures](../paper/figures)
- [paper/tables](../paper/tables)

### 9.3 processed 元数据

每次真实数据清洗后都会有元数据 JSON，例如：

- `data/processed/*_metadata.json`

这里能看到：

- 实际读取了哪个官方文件
- 读了多少行
- 哪些年份
- 是否合并了 Investor
- 合并键是什么

## 10. 源码总览

### 10.1 `src/config.py`

定位：全项目中控台。

| 函数或对象 | 输入 | 输出 | 被谁调用 | 维护风险 |
|---|---|---|---|---|
| `_env_bool/_env_int/_env_str` | 环境变量名、默认值 | 解析后的配置值 | 本文件内部 | 如果改坏，会影响所有环境变量覆盖逻辑 |
| `features_for(task)` | 任务名 | 该任务可用特征列 | `features.py` | 会直接影响训练特征 |
| `selected_figures()` | 无 | 标准化后的 F 编号元组 | `run_all.py` | 图表调度依赖它 |
| `runtime_summary()` | 无 | 运行配置摘要字典 | `run_all.py`、`train.py` | 调试和确认口径依赖它 |

### 10.2 `src/data_io.py`

定位：真实数据入口总闸门。

| 函数 | 输入 | 输出 | 被谁调用 | 维护风险 |
|---|---|---|---|---|
| `_read_any(path)` | `Path` | `DataFrame` | 内部 | 文件格式兼容层 |
| `_clean_columns(df)` | 原始表 | 清洗列名后的表 | 内部 | 列名清洗会影响全部后续匹配 |
| `_coalesce_aliases(df)` | 原始表 | 标准列名表、别名映射 | 内部 | 跨波次字段兼容核心 |
| `_find_nfcs_file(year, survey, tracking)` | 年份、类型 | 文件路径 | 内部 | 负责从 raw 镜像中自动发现官方文件 |
| `processed_paths(year, scope)` | 年份、范围 | 处理后 csv 和 metadata 路径 | `load_data`、`run_all` | 决定缓存命名 |
| `labels_path(year, scope)` | 年份、范围 | 带标签缓存路径 | `train.py`、`run_all.py` | 决定标签缓存命名 |
| `_merge_investor_fields(sxs, inv_path, metadata)` | 主表、Investor 路径 | 合并后表 | `_build_real_year/_build_real_tracking` | 合并键写错会污染字段 |
| `_build_real_year(year)` | 年份 | 单年模型输入 | `load_data()` | 单年模式真实入口 |
| `_build_real_tracking()` | 无 | 全量 tracking 模型输入 | `load_data()` | 默认真实论文入口 |
| `load_data()` | 无 | 当前配置对应的数据表 | `labels.py`、`train.py`、`run_all.py` | 所有上游都依赖它 |
| `load_state_tracking(year)` | 年份 | trend 图原始 tracking 表 | `visualize.py` | 趋势图依赖它 |
| `data_signature(df, feature_cols)` | 数据表、特征列表 | 签名字典 | `train.py`、`run_all.py` | 决定模型能否复用 |

### 10.3 `src/labels.py`

定位：把原始问卷列转换成监督学习标签。

| 函数 | 输入 | 输出 | 被谁调用 | 维护风险 |
|---|---|---|---|---|
| `_num(df, col)` | 表和列名 | 数值化后的列 | 本模块内部 | 缺列、非法值都从这里走 |
| `literacy_score(df)` | 原始表 | Big-5 得分 | `build_all_labels` | DK 和空值必须按错误处理 |
| `literacy_label(df)` | 原始表 | `lit_class` | `build_all_labels` | 受 `config.lit_bucket()` 控制 |
| `risk_label_sxs(df)` | 原始表 | `risk_class` | `build_all_labels` | `J2` 只接受 1..10 |
| `risk_label_investor(df)` | 原始表 | `risk_class_inv` | `build_all_labels` | Investor 子样本辅助用 |
| `resilience_observed_mask(df)` | 原始表 | 韧性标签是否可观测 | `resilience_score` | 保证“标签不凭空填补” |
| `resilience_score(df)` | 原始表 | 0-100 韧性分 | `build_all_labels` | 四个核心组件缺一不可 |
| `resilience_label(df)` | 原始表 | `resilience_class` | `build_all_labels` | 受 `RES_BINARY_CUTOFF` 控制 |
| `build_all_labels(df)` | 数据表 | 加完所有标签的表 | `train.py`、`run_all.py` | 下游训练、图表、推理全依赖 |

### 10.4 `src/features.py`

定位：根据任务拿出特征，并组装预处理器。

| 函数 | 输入 | 输出 | 被谁调用 | 维护风险 |
|---|---|---|---|---|
| `_normalise_missing(X)` | 特征表 | 统一缺失值后的表 | `get_xy()` | 缺失规范影响填补结果 |
| `make_preprocessor(feature_cols)` | 特征列名 | sklearn `ColumnTransformer` | `train.py` | 数值列和类别列分类要准确 |
| `get_xy(df, task)` | 全表、任务名 | `X`, `y`, `feats` | `train.py`、`run_all.py` | 是训练输入的真正出口 |

### 10.5 `src/models.py`

定位：定义模型池，不做训练。

| 函数 | 输入 | 输出 | 被谁调用 | 维护风险 |
|---|---|---|---|---|
| `get_model_zoo()` | 无 | 模型名字典 | `train.py` | 超参现在全部来自 `config.py` |
| `primary_model_name(zoo)` | 模型池 | 主模型名 | `train.py` | 受 `PRIMARY_MODEL_PRIORITY` 控制 |
| `backend_summary()` | 无 | 后端摘要字符串 | `train.py`、`run_all.py` | 用来解释 LightGBM / XGBoost 状态 |

补充说明：

- `LightGBM=installed-disabled` 表示你本机装了 LightGBM，但 `config.py` 里把 `ENABLE_LIGHTGBM` 关了
- `LightGBM=not-installed` 表示当前环境里没有装 LightGBM，代码会自动回退到 sklearn HistGB
- `XGBoost=installed-disabled` 表示 XGBoost 已安装，但 `ENABLE_XGBOOST=False`

### 10.6 `src/train.py`

定位：负责训练、OOF 评估、校准、落盘。

| 函数 | 输入 | 输出 | 被谁调用 | 维护风险 |
|---|---|---|---|---|
| `_selected_tasks(tasks)` | 任务列表或空 | 标准化任务元组 | `main()` | 保证任务名合法 |
| `_labels_output_path()` | 无 | 标签缓存路径 | `main()` | 与运行口径对应 |
| `_cv_predict_proba(pipe, X, y, classes, n_splits)` | 管道和数据 | OOF 概率与预测 | `train_task()` | 交叉验证核心 |
| `train_task(df, task)` | 带标签数据、任务名 | 单任务训练结果包 | `main()` | 训练核心函数 |
| `main(tasks)` | 任务列表 | 全部任务指标字典 | `run_all.py`、CLI | 训练总入口 |

它会写出：

- `models/{task}_main.pkl`
- `models/metrics.json`
- `models/params.json`
- `paper/tables/model_comparison_{task}.csv`

### 10.7 `src/evaluate.py`

定位：统一计算分类指标。

| 函数 | 输入 | 输出 | 被谁调用 | 维护风险 |
|---|---|---|---|---|
| `compute_metrics(y_true, y_pred, y_proba, classes)` | 真值、预测、概率、类别 | 指标字典 | `train.py` | 多分类和二分类都靠它 |
| `confusion(y_true, y_pred, classes)` | 真值、预测、类别 | 混淆矩阵 | `train.py` | F9 图依赖它 |

### 10.8 `src/explain.py`

定位：模型解释，不负责绘图。

| 函数 | 输入 | 输出 | 被谁调用 | 维护风险 |
|---|---|---|---|---|
| `global_importance(model, X, y, n_repeats, top)` | 模型和样本 | importance 表 | `run_all.py` | 参数已统一来自 `config.py` |
| `local_whatif(model, x_row, target_class, baseline, top)` | 单行样本 | 基准概率、局部影响序列 | `run_all.py` | 目标类别默认来自配置 |
| `shap_global(model, X_sample, max_display)` | 模型和样本 | SHAP 对象或 `None` | 目前可选 | 依赖是否装了 shap |

### 10.9 `src/visualize.py`

定位：生成论文图 F1-F16。

主要特点：

- `FIGURE_DPI`、字体候选、PDP 参数都已从 `config.py` 读取
- F9、F11 已支持动态任务数量，不再写死必须 3 个任务
- F8、F10、F12 依赖韧性模型

主要函数：

| 函数 | 产物 | 主要输入 |
|---|---|---|
| `f1_concept()` | `F1_concept.png` | 无 |
| `f2_big5(df)` | `F2_big5_correct.png` | 带标签数据 |
| `f3_risk(df)` | `F3_risk_by_gender.png` | 带标签数据 |
| `f4_fragility(df)` | `F4_fragility_by_income.png` | 带标签数据 |
| `f5_corr(df)` | `F5_correlation.png` | 带标签数据 |
| `f6_missing(df)` | `F6_missing_dk.png` | 带标签数据 |
| `f7_model_comparison()` | `F7_model_comparison.png` | 论文表目录 |
| `f8_roc_pr(model, X, y, classes)` | `F8_roc_pr.png` | 韧性模型与数据 |
| `f9_confusion()` | `F9_confusion.png` | `models/metrics.json` |
| `f10_calibration(model, X, y, classes)` | `F10_calibration.png` | 韧性模型与数据 |
| `f11_importance(imp_dict)` | `F11_importance.png` | importance 表 |
| `f12_pdp(model, X, classes)` | `F12_pdp.png` | 韧性模型与数据 |
| `f13_trend()` | `F13_trend.png` | 官方 tracking 数据 |
| `f14_grid(df)` | `F14_persona_grid.png` | 带标签数据 |
| `f15_class_distribution(df)` | `F15_class_distribution.png` | 带标签数据 |
| `f16_resilience_score(df)` | `F16_resilience_score.png` | 带标签数据 |

### 10.10 `src/persona.py`

定位：九宫格人格组合逻辑。

| 函数或类 | 输入 | 输出 | 被谁调用 | 维护风险 |
|---|---|---|---|---|
| `resilience_to_score(p_resilient)` | 韧性充足概率 | 0-100 分数 | `PersonaEngine` | 单人结果展示依赖它 |
| `classify_persona(lit_class, risk_class)` | 两个类别 | 人格名称与描述 | `PersonaEngine` | 九宫格映射核心 |
| `PersonaEngine` | 无 | 加载好的三模型引擎 | `predict_persona.py`、导出校验 | Python 批量预测与研究复核依赖它;静态网站不直接调用 |
| `PersonaEngine.predict_proba_bundle(X_row)` | 单行特征 | 全概率结果包 | `predict_persona.py` | 当前最完整的推理结果 |
| `PersonaEngine.predict(X_row)` | 单行特征 | 精简结果包 | 外部可选调用 | 只返回最终结果，不含全概率 |
| `grid_distribution(df)` | 带标签数据 | 九宫格分布表 | `run_all.py` | 导出论文表用 |

### 10.11 `src/predict_persona.py`

定位：问卷入口、批量推理入口、导出阶段特征规格来源。

#### 最重要的公共接口

| 接口 | 用途 |
|---|---|
| `predict_dataframe(df)` | 给 Python 批量预测或研究复核调用 |
| `predict_file(input_path, output_path)` | 给命令行或批量文件流程调用 |
| `write_questionnaire(path)` | 生成 Excel 问卷模板 |
| `write_template(path)` | 生成 CSV 稳定模板 |
| `main()` | 命令行主入口 |

#### 核心内部函数

| 函数 | 输入 | 输出 | 作用 |
|---|---|---|---|
| `questionnaire_column(spec)` | 字段规格 | 问卷表头 | 统一列名规范 |
| `_accepted_columns(spec)` | 字段规格 | 可接受别名列表 | 兼容旧表头和新表头 |
| `_load_expected_features()` | 无 | 模型特征列表 | 读取 `metrics.json` 防止模板漂移 |
| `_ensure_models_exist()` | 无 | 无 | 先检查模型文件是否齐全 |
| `_to_model_frame(df)` | 中文问卷表 | 模型输入表和审计表 | 真正的转码核心 |
| `_read_input_frame(path)` | 文件路径 | `DataFrame` | 兼容 csv/xlsx 输入 |
| `_write_output_frame(df, path)` | 结果表和路径 | 无 | 兼容 csv/xlsx 输出 |

#### 这层改动时最容易踩坑的地方

- 改问卷字段时不要手工同时改模板文件，优先改 `FIELD_SPECS`
- 如果新增字段但没更新 `_accepted_columns()` 逻辑，旧表头兼容可能失效
- 如果 `metrics.json` 的特征列变化，问卷模板与模型输入会自动对齐，但也要确认新字段是否真的被填到了

### 10.12 `src/make_synthetic.py`

定位：没有真实 raw 时的 fallback 数据生成器。

| 函数 | 输入 | 输出 | 被谁调用 | 维护风险 |
|---|---|---|---|---|
| `_logistic(x)` | 数组 | logistic 值 | 内部 | 合成分布辅助 |
| `_cat_from_latent(latent, thresholds, codes, noise, rng)` | 潜变量与阈值 | 分类编码 | 内部 | 决定模拟问卷分布 |
| `make_synthetic(n, seed)` | 样本量、种子 | 合成 DataFrame | `data_io.py` | 只用于 fallback，不是论文主结果 |
| `main()` | 无 | 写出合成 csv | 直接运行时 | 开发调试备用 |

## 11. 常用运行方式

### 11.1 PyCharm 全量真实复现

主推荐：

1. 打开 [src/config.py](../src/config.py)
2. 保持或修改默认值
3. 运行 [src/run_all.py](../src/run_all.py)

### 11.2 命令行等价方式

```bash
python src/run_all.py
python -m src.run_all
```

### 11.3 单年模式

把 `config.py` 改成：

```python
NFCS_SCOPE = "year"
NFCS_YEAR = "2024"
```

然后直接运行 `run_all.py`。

### 11.4 小样本烟测

把 `config.py` 改成：

```python
NFCS_MAX_ROWS = 3000
RUN_FIGURES = False
```

这样更适合快速验证流程能否跑通。

## 12. 如果你要从原始数据手动重跑一遍

最稳妥的方式是：

1. 清空你想重建的运行产物
2. 在 `config.py` 里设置  
   `REBUILD_PROCESSED = True`  
   `RETRAIN = True`
3. 运行 `src/run_all.py`

一般会被重建的目录有：

- `data/processed/`
- `models/`
- `paper/figures/`
- `paper/tables/`

不要删 `data/raw/`，它是你的原始输入。

## 13. 常见维护动作

### 13.1 新增 raw 数据

做法：

1. 直接把官方目录按原名放进 `data/raw/`
2. 不要手工改名成旧式 `NFCS_2021_SxS.csv`
3. 打开 `config.py`，设 `REBUILD_PROCESSED = True`
4. 运行 `run_all.py`
5. 检查 `data/processed/*metadata.json`

### 13.2 新增特征

顺序建议：

1. 改 `config.ALL_FEATURE_POOL`
2. 明确它是数值还是类别特征
3. 检查是否属于标签源题，必要时加入 `LEAK_GUARD`
4. 小样本先烟测
5. 再全量重训

### 13.3 修改标签定义

这属于高风险改动。至少同步检查：

- `src/config.py`
- `src/labels.py`
- [data/data_dictionary.md](../data/data_dictionary.md)
- [paper/理财人格x投资人格_完整论文.md](../paper/%E7%90%86%E8%B4%A2%E4%BA%BA%E6%A0%BCx%E6%8A%95%E8%B5%84%E4%BA%BA%E6%A0%BC_%E5%AE%8C%E6%95%B4%E8%AE%BA%E6%96%87.md)

### 13.4 改网站预测字段

优先改：

- `src/predict_persona.py` 里的 `FIELD_SPECS`

不要先去手工改模板文件，因为模板文件和网站 `model-meta.json` 都从 `FIELD_SPECS` 派生。改完后重新运行 `finance-persona-web/model-export/export_model.py`，前端问卷会随新版导出自动更新。

## 14. 仓库文件索引

### 根目录

- [README.md](../README.md)
- [requirements.txt](../requirements.txt)
- [LICENSE](../LICENSE)

### `data/`

- [data/data_dictionary.md](../data/data_dictionary.md)
- [data/data_collection_roadmap.md](../data/data_collection_roadmap.md)
- [data/raw/.gitkeep](../data/raw/.gitkeep)
- [data/processed/.gitkeep](../data/processed/.gitkeep)

### `notes/`

- [notes/PROJECT_GUIDE.md](PROJECT_GUIDE.md)
- [notes/examples/persona_questionnaire_template.xlsx](examples/persona_questionnaire_template.xlsx)
- [notes/examples/persona_test_template.csv](examples/persona_test_template.csv)
- [notes/examples/persona_test_template_README.csv](examples/persona_test_template_README.csv)
- [notes/examples/persona_test_result.xlsx](examples/persona_test_result.xlsx)
- [notes/examples/persona_test_result.csv](examples/persona_test_result.csv)

### `models/`

- [models/literacy_main.pkl](../models/literacy_main.pkl)
- [models/risk_main.pkl](../models/risk_main.pkl)
- [models/resilience_main.pkl](../models/resilience_main.pkl)
- [models/metrics.json](../models/metrics.json)
- [models/params.json](../models/params.json)

### `paper/`

- [paper/理财人格x投资人格_完整论文.md](../paper/%E7%90%86%E8%B4%A2%E4%BA%BA%E6%A0%BCx%E6%8A%95%E8%B5%84%E4%BA%BA%E6%A0%BC_%E5%AE%8C%E6%95%B4%E8%AE%BA%E6%96%87.md)
- [paper/references.bib](../paper/references.bib)
- [paper/figures](../paper/figures)
- [paper/tables](../paper/tables)

### `src/`

- [src/config.py](../src/config.py)
- [src/data_io.py](../src/data_io.py)
- [src/labels.py](../src/labels.py)
- [src/features.py](../src/features.py)
- [src/models.py](../src/models.py)
- [src/train.py](../src/train.py)
- [src/evaluate.py](../src/evaluate.py)
- [src/explain.py](../src/explain.py)
- [src/visualize.py](../src/visualize.py)
- [src/persona.py](../src/persona.py)
- [src/predict_persona.py](../src/predict_persona.py)
- [src/make_synthetic.py](../src/make_synthetic.py)

## 15. 最后一句维护建议

以后如果你改了代码、改了数据口径、改了运行方式，更新顺序最好是：

1. 先改代码
2. 再改 [data/data_dictionary.md](../data/data_dictionary.md)
3. 再改这份 [notes/PROJECT_GUIDE.md](PROJECT_GUIDE.md)
4. 最后改 [README.md](../README.md)

这样最不容易出现“README 看起来对，但底层已经变了”的情况。


### 新增模块速查(树类分析增强版)

- `src/cn_labels.py`：字段/取值→中文标签字典,供所有图表使用(图里不再出现 A8/J2)。
- `src/cn_font.py`：显式绑定 Noto CJK 字体,保证中文不乱码。
- `src/tuning.py`：交叉验证深度曲线(T1)、随机森林网格搜索、训练-测试差距、学习曲线(T4);产物在 `paper/tables/tuning_*` 与 `tuning_summary.json`。
- `src/tree_report.py`：决策树可视化(T2)、按题目/选项重要性(T3)、各类别报告(T5)、if-else 规则导出(`paper/tables/decision_rules_*.txt`);三任务各出一套。
- `src/make_persona_assets.py`：九种人格原创图标(`paper/figures/personas/`)与九宫格图鉴(P0)。

这些阶段已接入 `src/run_all.py`,由 `RUN_TUNING / RUN_TREE_REPORT / RUN_PERSONA_ASSETS` 控制,默认随主流程一起跑。
