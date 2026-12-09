import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          maplibre: ['maplibre-gl', '@vis.gl/react-maplibre'],
        },
      },
    },
    chunkSizeWarningLimit: 1100,
  },
})
