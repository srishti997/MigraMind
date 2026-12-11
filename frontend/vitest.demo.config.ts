import {defineConfig} from 'vitest/config';
import react from '@vitejs/plugin-react';

// Only explicit synthetic-mode tests run here; no environment files are read.
export default defineConfig({plugins:[react()],envFile:false,
 define:{'import.meta.env.VITE_READ_ONLY_DEMO_MODE':JSON.stringify('false'),'import.meta.env.VITE_PORTFOLIO_MODE':JSON.stringify('false'),'import.meta.env.VITE_DATA_MODE':JSON.stringify('synthetic'),'import.meta.env.VITE_API_URL':JSON.stringify('')},
 test:{include:['src/**/*.demo.test.{ts,tsx}']}});
