import { defineConfig, loadEnv } from 'vite'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')

  return {
    base: env.BASE_PATH || '/',
    build: {
      target: 'es2022',
      rollupOptions: {
        output: {
          manualChunks: (id: string) =>
            id.includes('node_modules/three') ? 'three' : undefined,
        },
      },
    },
    server: {
      host: '127.0.0.1',
      port: 47180,
    },
  }
})
