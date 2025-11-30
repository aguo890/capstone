// frontend/app/src/index.tsx

import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom'; // Import BrowserRouter
import { AuthProvider } from './context/AuthContext'; // Import our new AuthProvider
import App from './App';
import './index.css';
import './GlobalScrollbar.css';

const root = ReactDOM.createRoot(
  document.getElementById('root') as HTMLElement
);

root.render(
  <React.StrictMode>
    <BrowserRouter>  {/* Router must be the parent for navigation to work in context */}
      <AuthProvider> {/* AuthProvider is now a child */}
        <App />
      </AuthProvider>
    </BrowserRouter>
  </React.StrictMode>
);