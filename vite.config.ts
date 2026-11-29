import { defineConfig } from 'vite'

export default defineConfig({
  root: 'web',
  build: { commonjsOptions: { include: [/node_modules/, /validate-set\.cjs$/] } },
})
