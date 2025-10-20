// frontend/app/src/index.tsx

import React from 'react';
import ReactDOM from 'react-dom/client';
// Import BrowserRouter here
import { BrowserRouter } from 'react-router-dom';
import App from './App';

const root = ReactDOM.createRoot(
  document.getElementById('root') as HTMLElement
);

root.render(
  <React.StrictMode>
    {/* By wrapping <App /> here, the entire application has access to routing */}
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </React.StrictMode>
);