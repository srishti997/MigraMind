import {defineConfig} from 'vitest/config';
import react from '@vitejs/plugin-react';
export default defineConfig({plugins:[react()],envFile:false,define:{'import.meta.env.VITE_READ_ONLY_DEMO_MODE':JSON.stringify('false'),'import.meta.env.VITE_PORTFOLIO_MODE':JSON.stringify('true'),'import.meta.env.VITE_DATA_MODE':JSON.stringify(''),'import.meta.env.VITE_API_URL':JSON.stringify(''),'import.meta.env.VITE_HOSTED_DEMO':JSON.stringify('')},test:{include:['src/**/*.portfolio.test.{ts,tsx}']}});
