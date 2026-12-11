import React from 'react';
import {createRoot} from 'react-dom/client';
import {Authentication} from './Authentication';
import {PortfolioLanding} from './PortfolioLanding';
import {portfolioMode} from './portfolioMode';
createRoot(document.getElementById('root')!).render(<React.StrictMode>{portfolioMode?<PortfolioLanding/>:<Authentication/>}</React.StrictMode>);
