import {defineConfig} from 'vitest/config';
export default defineConfig({envFile:false,test:{include:['src/**/*.contract.test.ts']}});
