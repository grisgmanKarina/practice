import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App.jsx';
// Импортируем компоненты Material-UI для настройки темы и глобальных стилей
import { ThemeProvider, createTheme } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';

// Создаём тему оформления
const theme = createTheme({
  palette: {
    primary: {
      main: '#1976d2',
    },
  },
});

// Рендерим приложение, обёрнутое в:
// - ThemeProvider – передаёт тему всем компонентам Material-UI
// - CssBaseline – сбрасывает стандартные стили браузера для единообразного вида
ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <App />
    </ThemeProvider>
  </React.StrictMode>
);