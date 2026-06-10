// 站点静态文案(与论文口径一致)
export const dimensions = [
  { key: 'literacy', emoji: '📘', title: '金融素养', en: 'Financial Literacy',
    desc: '“懂不懂”。以 Lusardi–Mitchell 的 Big-5 客观知识题(利息复利、通胀、债券、抵押、风险分散)为标签,模型从你的人口学与行为特征推断你的客观知识档位:低 / 中 / 高。' },
  { key: 'risk', emoji: '🎯', title: '风险偏好', en: 'Risk Appetite',
    desc: '“敢不敢”。以受访者自报的投资风险承受意愿为标签,推断你更接近保守、平衡还是进取——你愿意为收益承担多少波动。' },
  { key: 'resilience', emoji: '🛟', title: '财务韧性', en: 'Financial Resilience',
    desc: '“扛不扛得住”。综合应急筹资、储蓄缓冲、账单压力与债务负担,给出 0–100 的韧性分,衡量你应对突发支出的底气。' },
]

// 方法页:平实介绍,口径与当前模型产物一致
export const methodIntro = [
  '本测试的分类由当前项目训练出的<strong>LightGBM 梯度提升模型</strong>完成,并带 isotonic 概率校准。模型已导出为浏览器可运行的 JSON,你的回答不会上传到任何服务器。',
  '训练数据来自 FINRA Investor Education Foundation 的 National Financial Capability Study(NFCS)2009–2024 六波合并样本。金融素养与风险偏好使用 160,967 名受访者,财务韧性使用 120,441 条有效标签样本。',
  '你在测试中回答的是 28 道可观测的人口学与行为问题;模型据此推断你的素养与风险档位,交叉成九种金融人格,并叠加一份财务韧性分。',
]

// 首页统计背书
export const facts = [
  { n: '160,967', l: '真实受访样本' },
  { n: '2009–2024', l: '六波追踪数据' },
  { n: '28', l: '可作答输入特征' },
  { n: '5 折', l: '交叉验证评估' },
]

// 数据分析页:论文图集说明(交互实验台已取代原静态卡片,此处仅存档图注口径)
export const dataInsights = [
  { img: 'F15_class_distribution.png', title: '三个维度的真实分布',
    text: '素养高/中/低约 39.2% / 22.5% / 38.3%,“中间档”最少;风险以“平衡”居多(46.2%);韧性“充足”为 65.3%。' },
  { img: 'F16_resilience_score.png', title: '财务韧性分的分布',
    text: '四组件加权合成 0–100,以 50 为界,34.7% 的有效样本处于“脆弱”区间。' },
  { img: 'F13_trend.png', title: '2009–2024 的变化',
    text: 'Big-5 均分自 2009 的约 3.13 降至 2021 的约 2.66、2024 略回升;财务脆弱率自 2012 的约 41% 降至 2021 的约 31%,2024 回升至约 37%。' },
  { img: 'F14_persona_grid.png', title: '九宫格人格分布',
    text: '占比最高为“稳健配置师”(21.12%);低素养两类合计近 30%;“莽撞探险家”8.49% 是干预重点。' },
]

export const disclaimer =
  '本测试基于美国 NFCS 调查样本训练,结果为统计推断而非精确测量,且不构成任何投资建议。NFCS 为非概率配额样本,推断结论仅供自我认识与教育参考。中文版问卷中的收入、养老金等选项为面向中文用户的本地化表述,模型仍以原始美国样本训练,相应字段按“相对档位”理解。'

export const dataSource = {
  name: 'FINRA Foundation · National Financial Capability Study (NFCS) 2009–2024',
  url: 'https://finrafoundation.org/nfcs-data-and-downloads',
}
