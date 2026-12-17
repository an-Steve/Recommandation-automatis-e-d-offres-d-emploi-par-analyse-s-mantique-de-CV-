import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
  ],
  server: {
    proxy: {
      '/api': {
        target: 'https://cv-reco-paris8.belgiumcentral.cloudapp.azure.com',
        changeOrigin: true,
        secure: true,
      },
    },
  },
})
