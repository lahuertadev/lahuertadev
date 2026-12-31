import React, { useEffect, useState } from 'react';
import axios from 'axios';
import { ThemeProvider } from '@mui/material/styles';
import MiniDrawer from './components/Header';
import Footer from './components/Footer';
import TutorialButton from './components/TutorialButton';
import { Outlet } from 'react-router-dom';
import { headerOptions } from './constants/headerOptions';
import { authCsrfUrl } from './constants/urls';
import { useAuth } from './context/AuthContext';
import { useDarkModeSync } from './hooks/useDarkModeSync';
import './App.css';

function App() {
  const { user } = useAuth();
  const theme = useDarkModeSync();
  // En web el menú arranca abierto y mantiene el estado que elija el usuario al navegar; en mobile arranca cerrado.
  // 599.95px = breakpoint 'sm' de MUI, el mismo que usa Header para decidir si es mobile.
  const [drawerOpen, setDrawerOpen] = useState(() => !window.matchMedia('(max-width:599.95px)').matches);

  // Fuerza Django para que cree la cookie csrftoken apenas arranca la app.
  useEffect(() => {
    axios.get(authCsrfUrl, { withCredentials: true }).catch(() => {});
  }, []);

  // Los items sin `roles` son visibles para cualquier usuario logueado.
  const visibleOptions = headerOptions.filter((opt) => !opt.roles || opt.roles.includes(user?.role));

  // El tutorial en curso (TutorialProvider y el guía) está en TutorialLayout, que envuelve también las
  // pantallas de impresión; el botón de tutoriales va solo acá, en la app.
  return (
    <ThemeProvider theme={theme}>
      <div className="App h-[100svh] flex flex-col overflow-hidden bg-surface">
        <MiniDrawer
          title='La Huerta'
          menuOptions={visibleOptions}
          open={drawerOpen}
          onOpenChange={setDrawerOpen}
        />
        {/* Mismo ancho de drawer (240/65) que Header y Footer aplican por su cuenta: Tailwind
            necesita las clases arbitrarias completas y literales para compilarlas, así que no
            se puede centralizar en una constante interpolada sin romper el JIT. */}
        <main
          className={`flex-grow overflow-y-auto px-4 sm:px-8 py-6 transition-[margin-left] duration-200 ease-in-out ${
            drawerOpen ? 'sm:ml-[240px]' : 'sm:ml-[65px]'
          }`}
        >
          <Outlet />
        </main>
        <Footer open={drawerOpen} />
        <TutorialButton />
      </div>
    </ThemeProvider>
  );
}

export default App;