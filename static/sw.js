const DATA_CACHE = "darsak-data";
const PDF_CACHE = "darsak-pdfs";
const DATA_PATHS = ["/", "/api/me", "/api/lessons"];

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => event.waitUntil(self.clients.claim()));

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  const isPdf = url.pathname.endsWith("/pdf");
  const method = event.request.method;

  if (method === "GET" && DATA_PATHS.includes(url.pathname)) {
    event.respondWith(networkFirst(url.pathname));
  } else if (method === "GET" && isPdf && !url.search) {
    event.respondWith(savedFirst(event.request, url.pathname));
  } else if (method === "POST" && isPdf) {
    event.waitUntil(removePdf(url.pathname));
  }
});

async function networkFirst(path) {
  const cache = await caches.open(DATA_CACHE);
  try {
    const response = await fetch(path, { signal: AbortSignal.timeout(8000) });
    if (response.ok) await cache.put(path, response.clone());
    return response;
  } catch {
    const saved = await cache.match(path, { ignoreVary: true });
    return saved || Response.error();
  }
}

async function savedFirst(request, path) {
  const cache = await caches.open(PDF_CACHE);
  const saved = await cache.match(path, { ignoreVary: true });
  return saved || fetch(request);
}

async function removePdf(path) {
  const cache = await caches.open(PDF_CACHE);
  await cache.delete(path, { ignoreVary: true });
}