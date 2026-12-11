import {defineConfig} from 'vitest/config';
export default defineConfig({envFile:false,define:{'import.meta.env.VITE_READ_ONLY_DEMO_MODE':JSON.stringify('true'),'import.meta.env.VITE_PORTFOLIO_MODE':JSON.stringify('false'),'import.meta.env.VITE_DATA_MODE':JSON.stringify(''),'import.meta.env.VITE_API_URL':JSON.stringify('')},test:{include:['src/**/*.readonly.test.{ts,tsx}']}});
