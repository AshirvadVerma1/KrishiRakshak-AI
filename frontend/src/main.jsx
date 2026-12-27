import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import '@fontsource/manrope/400.css';
import '@fontsource/manrope/700.css';
import '@fontsource/manrope/800.css';
import '@fontsource/mukta/400.css';
import '@fontsource/mukta/700.css';
import './index.css';
import { LangProvider } from './context/Lang';
import { getSession } from './services/api';
import Landing from './pages/Landing';
import Login from './pages/Login';
import FarmerApp from './pages/FarmerApp';
import AdminApp from './pages/AdminApp';

function Guard({ role, children }) {
  return getSession(role) ? children : <Navigate to={`/${role}/login`} replace />;
}

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <LangProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/farmer/login" element={<Login key="f" role="farmer" />} />
          <Route path="/admin/login" element={<Login key="a" role="admin" />} />
          <Route path="/farmer/*" element={<Guard role="farmer"><FarmerApp /></Guard>} />
          <Route path="/admin/*" element={<Guard role="admin"><AdminApp /></Guard>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </LangProvider>
  </StrictMode>,
);
