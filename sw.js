/* Maqra'ati service worker: works with or without internet.
   - App files: network first (so updates arrive), cached copy when offline.
   - Mushaf fonts: cached after first use (or downloaded all at once from the app).
   - Reciter audio downloaded for offline: kept in AUDIO cache under the original URL
     and served with byte ranges so the player can seek inside a surah file. */
const V = "maqrati-v79", FONTS = "maqrati-v2-fonts", AUDIO = "maqrati-audio", ASR = "maqrati-asr", LIB = "maqrati-lib", LONG = "maqrati-long";   /* ASR: the recitation listener, kept across updates; LIB: the last answers of the open library */
const SHELL = ["./", "./index.html", "./quran.json", "./mushaf.json", "./manifest.json", "./icon-192.png", "./icon-512.png",
  "./data/yasser_saudi.json", "./data/usama.json", "./data/bandar.json", "./data/husary_iza3a.json", "./data/qarafi.json", "./data/badr.json", "./data/mustafa.json", "./data/juhani.json", "./data/burhaji.json", "./data/talib.json", "./data/ayyub.json", "./data/yasser_haram.json", "./data/yasser_juz.json", "./data/bandar_haram.json", "./data/shaheen.json", "./data/tablawi.json", "./data/tablawi_mjw.json", "./data/tafsir.json",
  "./data/mukhtasar7.json", "./data/isharat.json", "./data/themes.json", "./data/cov/saadi.jpg", "./data/cov/jalalayn.jpg",
  "./asr/worker.js", "./asr/core.js", "./asr/ph.js", "./asr/fb.bin"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(V).then(c => Promise.all(SHELL.map(u => c.add(new Request(u, { cache: "no-cache" })).catch(() => {})))).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => ![V, FONTS, AUDIO, ASR, LIB, LONG].includes(k)).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

function timeout(p, ms) { return Promise.race([p, new Promise((_, r) => setTimeout(() => r(new Error("timeout")), ms))]); }

async function appFile(req) {
  const key = new URL(req.url); key.search = "";
  try {
    /* the page itself is always checked with the server (no stale copy from the HTTP cache), so updates arrive at once */
    const nav = req.mode === "navigate" || key.pathname.endsWith("/index.html") || key.pathname.endsWith("/");
    const res = await timeout(nav ? fetch(req.url, { cache: "no-cache", credentials: "same-origin" }) : fetch(req), nav ? 3000 : 8000);
    if (res.ok) { const c = res.clone(); caches.open(V).then(x => x.put(key.href, c)); }
    return res;
  } catch (e) {
    const m = await caches.match(key.href) || (req.mode === "navigate" ? await caches.match("./index.html") : null);
    if (m) return m;
    throw e;
  }
}

/* Reciter timings are corrected often: always checked with the server (a short answer when nothing changed), the saved copy only when it does not answer soon. */
const TIMES = /\/data\/[^/]+\.json$/;
async function fresh(req, e) {
  const key = new URL(req.url); key.search = "";
  const net = fetch(key.href, { cache: "no-cache", credentials: "same-origin" }).then(async res => {
    if (res.ok) { try { const c = await caches.open(V); await c.put(key.href, res.clone()); } catch (x) { /* no room */ } }
    return res;
  });
  e.waitUntil(net.catch(() => {}));      /* an answer that comes late is still kept for the next time */
  try { const res = await timeout(net, 4000); if (res.ok) return res; } catch (x) { /* offline or slow */ }
  return await caches.match(key.href) || net;
}

/* Large files that rarely change (the mushaf text): the saved copy opens at once, and a newer one is fetched behind it
   for the next opening. A file whose layout changes must therefore get a new name. */
const BIG = /\/(quran|mushaf)\.json$|\/icon-\d+\.png$|\/data\/st\/.+\.json$/;
async function savedFirst(req, e) {
  const key = new URL(req.url); key.search = "";
  const hit = await caches.match(key.href);
  const net = fetch(req).then(async res => {
    if (res.ok && !(hit && hit.headers.get("etag") && hit.headers.get("etag") === res.headers.get("etag"))) try { const c = await caches.open(V); await c.put(key.href, res.clone()); } catch (x) { /* no room: the file is still given to the page */ }
    return res;
  });
  if (!hit) return net;
  e.waitUntil(net.catch(() => {}));
  return hit;
}

async function rangeFrom(cached, req) {
  if (cached.type === "opaque") return cached;   // saved unread (the server sends no CORS): the browser itself skips to the byte it asked for
  const range = req.headers.get("range");
  if (!range) return cached;
  const blob = await cached.blob(), size = blob.size;   // Blob.slice does not copy the whole file
  const m = /bytes=(\d*)-(\d*)/.exec(range) || [];
  let start = m[1] ? +m[1] : 0, end = m[2] ? +m[2] : size - 1;
  if (!m[1] && m[2]) { start = Math.max(0, size - +m[2]); end = size - 1; }
  end = Math.min(end, size - 1);
  if (start >= size) return new Response(null, { status: 416, headers: { "Content-Range": `bytes */${size}` } });
  return new Response(blob.slice(start, end + 1), {
    status: 206,
    headers: { "Content-Type": cached.headers.get("Content-Type") || "audio/mpeg", "Content-Range": `bytes ${start}-${end}/${size}`,
      "Content-Length": String(end - start + 1), "Accept-Ranges": "bytes" }
  });
}

async function audio(req) {
  const c = await caches.open(AUDIO);
  const hit = await c.match(req.url, { ignoreVary: true });
  if (hit) return rangeFrom(hit, req);
  return fetch(req);
}

/* The open libraries (api.quranpedia.net, quranenc.com): what was opened before opens at once, also without internet. An answer is asked for again
   when it is older than a week; of the answers the last 600 are kept. */
let libN = 0;
async function library(req, e) {
  const c = await caches.open(LIB), hit = await c.match(req.url);
  const old = hit && Date.now() - (+hit.headers.get("x-saved") || 0) > 7 * 864e5;
  const net = () => fetch(req).then(async res => {
    if (res.ok) try { const b = await res.clone().blob(); await c.delete(req.url);
      await c.put(req.url, new Response(b, { headers: { "Content-Type": res.headers.get("Content-Type") || "application/json", "x-saved": String(Date.now()) } }));   /* the page may not read the server's own date */
      if (++libN % 25 === 1) { const k = await c.keys(); for (const x of k.slice(0, Math.max(0, k.length - 600))) await c.delete(x); } } catch (x) { /* no room */ }
    return res;
  });
  if (!hit) return net();
  if (old) e.waitUntil(net().catch(() => {}));
  return hit;
}

/* the texts of the long tafsirs, up to 7 MB for a surah: only the last ones are kept on the phone. The introduction of a surah is a piece of such a file
   (a Range request): it is kept as an answer of its own, under the address with the range behind it */
async function longText(req) {
  const part = req.headers.get("range"), key = part ? req.url + "?" + part : req.url;
  const c = await caches.open(LONG), hit = await c.match(key); if (hit) return hit;
  const res = await fetch(req);
  if (part ? res.status === 206 : res.ok) try { await c.put(key, part ? new Response(await res.clone().blob(), { headers: { "Content-Type": "text/plain; charset=utf-8" } }) : res.clone());
    const k = await c.keys(); for (const x of k.slice(0, Math.max(0, k.length - 16))) await c.delete(x); } catch (x) { /* no room */ }
  return res;
}

self.addEventListener("fetch", e => {
  const r = e.request; if (r.method !== "GET") return;
  const u = new URL(r.url);
  if (r.destination === "audio" || /\.(mp3|m4a|ogg|wav|opus)$/i.test(u.pathname)) { e.respondWith(audio(r)); return; }
  if (u.origin === location.origin && u.pathname.includes("/asr/ort-")) { e.respondWith(caches.match(u.href).then(m => m || fetch(r))); return; }   // big and never changes
  if (u.origin === location.origin && TIMES.test(u.pathname)) { e.respondWith(fresh(r, e)); return; }
  if (u.origin === location.origin && BIG.test(u.pathname)) { e.respondWith(savedFirst(r, e)); return; }
  if (u.origin === location.origin) { e.respondWith(appFile(r)); return; }
  if (/tafsir_api[@/]3dc9adbd/.test(u.pathname) || u.hostname === "raw.githubusercontent.com" && r.headers.get("range")) { e.respondWith(longText(r)); return; }
  if (/(^|\.)(raw\.githubusercontent\.com|jsdelivr\.net|gstatic\.com|googleapis\.com)$/.test(u.hostname) || u.hostname === "verses.quran.foundation" && /\.woff2$/.test(u.pathname)) {
    e.respondWith(caches.match(r).then(m => m || fetch(r).then(res => { if (res.ok) { const c = res.clone(); caches.open(FONTS).then(x => x.put(r, c)); } return res; })));
    return;
  }
  if (u.hostname === "api.quranpedia.net" || u.hostname === "quranenc.com") { e.respondWith(library(r, e)); return; }
  if (u.hostname === "mp3quran.net") {
    e.respondWith(fetch(r).then(res => { if (res.ok) { const c = res.clone(); caches.open(V).then(x => x.put(r, c)); } return res; })
      .catch(() => caches.match(r).then(m => m || Promise.reject(new Error("offline")))));
  }
});
