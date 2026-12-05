import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

const shellFiles = ['manifest.webmanifest', 'icons/192.png', 'icons/512.png']

export default defineConfig({
  plugins: [
    vue(),
    {
      name: 'wish-service-worker',
      apply: 'build',
      generateBundle: {
        order: 'post',
        handler(_, bundle) {
          const worker = readFileSync(new URL('./pwa/sw.js', import.meta.url), 'utf8')
          const hash = createHash('sha256').update(worker)
          for (const file of Object.values(bundle)) {
            hash.update(file.type === 'asset' ? file.source : file.code)
          }
          for (const file of shellFiles) {
            hash.update(readFileSync(new URL('./public/' + file, import.meta.url)))
          }
          const urls = [...Object.keys(bundle), ...shellFiles].map(file => '/' + file)
          this.emitFile({
            type: 'asset',
            fileName: 'sw.js',
            source: 'const BUILD_VERSION = ' + JSON.stringify(hash.digest('hex')) + '\n' +
              'const SHELL_FILES = ' + JSON.stringify(urls) + '\n' + worker,
          })
        },
      },
    },
  ],
  server: {
    proxy: { '/api': 'http://127.0.0.1:8000' },
  },
})
