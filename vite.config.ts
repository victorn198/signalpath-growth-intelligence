import { rmSync } from 'node:fs'
import { prepareStatic } from './scripts/prepare-static.mjs'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig(({ mode, isPreview }) => {
  // Unit tests do not serve or distribute a snapshot.
  const publicDir = mode === 'test' || isPreview ? false : prepareStatic()
  const clean = () => { if (publicDir) rmSync(publicDir, { recursive: true, force: true }) }
  return {
    publicDir,
    plugins: [react(), {
      name: 'signalpath-static-lifecycle',
      closeBundle: clean,
      configureServer(server) { server.httpServer?.once('close', clean) },
    }],
    base: './',
    build: {
      rollupOptions: {
        output: {
          manualChunks: {
            react: ['react', 'react-dom'],
            charts: ['echarts/core', 'echarts/charts', 'echarts/components', 'echarts/renderers', 'echarts/features', 'echarts-for-react/lib/core'],
            table: ['@tanstack/react-table'],
          },
        },
      },
    },
    server: { watch: { ignored: ['**/.venv/**', '**/__pycache__/**', '**/.pytest_cache/**', '**/target/**'] } },
  }
})
