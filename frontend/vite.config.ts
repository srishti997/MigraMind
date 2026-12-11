import {defineConfig,loadEnv} from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
import {applicationMode} from './src/portfolioConfig';
import {validateProductionApiOrigin} from './src/securityConfig';
export default defineConfig(({mode,command})=>{
 const env=loadEnv(mode,'.','');
 if(command==='build')applicationMode(env);
 if(command==='build')validateProductionApiOrigin(env.VITE_API_URL||'');
 if(command==='build'&&env.VITE_DATA_MODE&&!['local','synthetic'].includes(env.VITE_DATA_MODE))throw new Error('VITE_DATA_MODE must be local or synthetic');
 const proxy=env.VITE_READ_ONLY_DEMO_MODE==='true'?undefined:{'/api':env.MIGRAMIND_API_PROXY||'http://127.0.0.1:8000'};
 const portfolioHtml=(env.VITE_PORTFOLIO_MODE==='true'||env.VITE_READ_ONLY_DEMO_MODE==='true')?{name:'portfolio-no-theme-storage',transformIndexHtml(html:string){const pattern=/<script id="initial-theme">[\s\S]*?<\/script>/;if(!pattern.test(html))throw new Error('Expected theme bootstrap not found');return html.replace(pattern,'')}}:null;
 return {plugins:[portfolioHtml,react(),tailwindcss()],server:{proxy},preview:{proxy}};
});
