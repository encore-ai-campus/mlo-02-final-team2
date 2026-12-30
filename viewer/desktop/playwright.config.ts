import { defineConfig } from '@playwright/test'

// 먼저 npm run build:fake로 만든 out/을 켠다.
export default defineConfig({ testDir: 'e2e', timeout: 60_000, workers: 1, reporter: 'list', outputDir: 'e2e-out' })
