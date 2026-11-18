import { createServer } from 'vite';

const server = await createServer({
  envDir: false,
  server: {
    host: '127.0.0.1',
    port: 4175,
    strictPort: true,
  },
  define: {
    'import.meta.env.VITE_API_URL': JSON.stringify('/api'),
  },
});

await server.listen();

console.log('Vite dev server listening on http://127.0.0.1:4175');
