import {defineConfig} from '@playwright/test';
export default defineConfig({testDir:'./portfolio-e2e',testMatch:'**/*.pw.ts',use:{browserName:'chromium',headless:true,serviceWorkers:'block'},workers:1});
