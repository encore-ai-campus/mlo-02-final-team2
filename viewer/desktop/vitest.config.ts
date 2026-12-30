import { defineConfig } from 'vitest/config'
import { aliases } from './aliases'

export default defineConfig({
  define: { __FAKE__: 'true' },
  resolve: { alias: aliases },
  test: { include: ['test/**/*.test.ts'], environment: 'node' },
})
