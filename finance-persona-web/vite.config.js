import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// base: './' 让产物可部署在任意路径(含 EdgeOne 子目录)。
export default defineConfig({
  plugins: [vue()],
  base: './',
  build: { target: 'es2020', chunkSizeWarningLimit: 1200 }
})
