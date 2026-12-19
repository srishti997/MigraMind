import {defineConfig} from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  root:'personal-stage', envDir:false, publicDir:false,
  plugins:[react(),tailwindcss()],
  define:{
    'import.meta.env.VITE_API_URL':JSON.stringify(''),
    'import.meta.env.VITE_PORTFOLIO_MODE':JSON.stringify('false'),
    'import.meta.env.VITE_READ_ONLY_DEMO_MODE':JSON.stringify('false'),
    'import.meta.env.VITE_DATA_MODE':JSON.stringify('local')
  }
})
