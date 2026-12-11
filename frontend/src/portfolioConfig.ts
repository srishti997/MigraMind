export function validatePortfolioConfig(env:Record<string,string|undefined>){
 const flag=env.VITE_PORTFOLIO_MODE;
 if(flag && flag!=='true')throw new Error('VITE_PORTFOLIO_MODE must be true when set');
 if(flag==='true'&&(env.VITE_DATA_MODE||env.VITE_API_URL||env.VITE_HOSTED_DEMO||env.MIGRAMIND_API_PROXY))throw new Error('Portfolio mode cannot use API, proxy, hosted demo or data mode configuration');
}
