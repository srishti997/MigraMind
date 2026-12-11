export function validatePortfolioConfig(env:Record<string,string|undefined>){
 const flag=env.VITE_PORTFOLIO_MODE;
 if(flag && flag!=='true')throw new Error('VITE_PORTFOLIO_MODE must be true when set');
 if(flag==='true'&&(env.VITE_DATA_MODE||env.VITE_API_URL||env.VITE_HOSTED_DEMO||env.MIGRAMIND_API_PROXY))throw new Error('Portfolio mode cannot use API, proxy, hosted demo or data mode configuration');
}

export function applicationMode(env:Record<string,string|undefined>){
 validatePortfolioConfig(env);
 if(env.VITE_DATA_MODE&&!['local','synthetic'].includes(env.VITE_DATA_MODE))throw new Error('Invalid data mode');
 const live=env.VITE_READ_ONLY_DEMO_MODE;
 if(live && live!=='true')throw new Error('VITE_READ_ONLY_DEMO_MODE must be true when set');
 if(live==='true'&&(env.VITE_PORTFOLIO_MODE||env.VITE_DATA_MODE||env.VITE_API_URL||env.VITE_HOSTED_DEMO||env.MIGRAMIND_API_PROXY))throw new Error('Read-only demo cannot use other mode, API or proxy configuration');
 if(live==='true')return 'read-only-demo';
 if(env.VITE_PORTFOLIO_MODE==='true')return 'portfolio';
 return env.VITE_DATA_MODE==='synthetic'?'synthetic':'personal';
}
