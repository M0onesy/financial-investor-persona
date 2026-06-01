<script setup>
import { dataSource } from '../data/content.js'
</script>
<template>
  <footer class="ft">
    <div class="container ft-in">
      <div>
        <div class="ft-brand">◆ 金融人格 · 理财 × 投资</div>
        <p class="faint">基于真实 NFCS 调查数据训练的 LightGBM 模型,在你的浏览器中完成推理。</p>
      </div>
      <div class="ft-meta faint">
        <a :href="dataSource.url" target="_blank" rel="noopener">数据来源:FINRA Foundation · NFCS</a>
        <a href="https://github.com/M0onesy/financial-investor-persona.git" target="_blank" rel="noopener">GitHub 仓库:M0onesy/financial-investor-persona</a>
        <span>结果为统计推断,不构成投资建议。</span>
      </div>
    </div>
  </footer>
</template>
<style scoped>
.ft{margin-top:80px;border-top:1px solid var(--line);background:linear-gradient(180deg,transparent,rgba(232,224,208,.4))}
.ft-in{display:flex;justify-content:space-between;gap:30px;flex-wrap:wrap;padding-top:34px;padding-bottom:40px}
.ft-brand{font-family:var(--serif);font-weight:700;margin-bottom:6px}
.ft-meta{display:flex;flex-direction:column;gap:6px;text-align:right;font-size:.86rem}
.ft-meta a{text-decoration:underline;text-underline-offset:3px}
@media (max-width:600px){.ft-meta{text-align:left}}
</style>
