import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // This project lives on a Windows-mounted drive under WSL2 (/mnt/c),
    // where inotify events don't propagate reliably, so chokidar's default
    // watcher silently misses file edits. Polling is slower but actually
    // detects changes here.
    watch: {
      usePolling: true,
      interval: 300,
    },
  },
})
