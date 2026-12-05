const shell = 'wish-shell-' + BUILD_VERSION

self.addEventListener('install', event => {
  event.waitUntil(caches.open(shell).then(cache => cache.addAll(SHELL_FILES)))
})

self.addEventListener('activate', event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(
    keys.filter(key => key.startsWith('wish-shell-') && key !== shell)
      .map(key => caches.delete(key))
  )))
})

self.addEventListener('fetch', event => {
  const url = new URL(event.request.url)
  if (event.request.method !== 'GET' || url.origin !== self.location.origin) return

  const personPage = /^\/(?!(?:api|assets|icons)\/?$)[^/.]+\/?$/.test(url.pathname)
  if (event.request.mode === 'navigate' && (url.pathname === '/' || personPage)) {
    event.respondWith(fetch(event.request).catch(async () => {
      const cache = await caches.open(shell)
      return cache.match('/index.html')
    }))
  } else if (SHELL_FILES.includes(url.pathname)) {
    event.respondWith(caches.open(shell).then(async cache =>
      await cache.match(url.pathname) || fetch(event.request)
    ))
  }
})
