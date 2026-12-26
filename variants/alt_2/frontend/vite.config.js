import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// base 用相对路径：dist 可被任意静态服务器从任意目录托管
export default defineConfig({
  plugins: [vue()],
  base: './',
  build: { outDir: 'dist', emptyOutDir: true }
})
