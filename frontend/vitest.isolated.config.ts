import {defineConfig,configDefaults} from 'vitest/config';
import react from '@vitejs/plugin-react';

// Do not read local env files or inherit a demo build setting in personal-mode tests.
export default defineConfig({plugins:[react()],envFile:false,
 define:{'import.meta.env.VITE_READ_ONLY_DEMO_MODE':JSON.stringify('false'),'import.meta.env.VITE_PORTFOLIO_MODE':JSON.stringify('false'),'import.meta.env.VITE_DATA_MODE':JSON.stringify('local'),'import.meta.env.VITE_API_URL':JSON.stringify('')},
 test:{exclude:[...configDefaults.exclude,'src/**/*.demo.test.{ts,tsx}','src/**/*.portfolio.test.{ts,tsx}','src/**/*.readonly.test.{ts,tsx}','src/**/*.contract.test.{ts,tsx}']}});
