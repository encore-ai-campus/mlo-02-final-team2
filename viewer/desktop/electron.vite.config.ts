import { resolve } from 'node:path'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'electron-vite'
import { aliases } from './aliases'

// mode가 production이면 정식판, fake면 서버 없이 도는 시험판이다.
export default defineConfig(({ mode }) => {
  const define = { __FAKE__: JSON.stringify(mode !== 'production') }
  return {
    main: {
      define,
      resolve: { alias: aliases },
      build: { rollupOptions: { input: 'main/index.ts' } },
    },
    preload: {
      resolve: { alias: aliases },
      // sandbox를 켠 창의 preload는 CommonJS여야 한다.
      build: { rollupOptions: { input: 'preload/index.ts', output: { format: 'cjs', entryFileNames: 'index.cjs' } } },
    },
    renderer: {
      root: 'renderer',
      define,
      resolve: { alias: aliases },
      server: { fs: { allow: [resolve('..')] } },
      build: { minify: true, rollupOptions: { input: resolve('renderer/index.html') } },
      plugins: [react()],
    },
  }
})
