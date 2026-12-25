// Загрузка Python и подготовка кэша. Вся логика расчёта в decision.zip.
if (typeof window !== 'undefined') {
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js');
  if (location.pathname === '/static/offline.html') {
    (async () => {
      const py = await loadPyodide({indexURL:'/static/runtime/'});
      const response = await fetch('/static/decision.zip');
      if (!response.ok) throw new Error('Нет расчётного пакета');
      py.unpackArchive(await response.arrayBuffer(), 'zip');
      await py.runPythonAsync(await (await fetch('/static/local.py')).text());
    })().catch(e=>{
      console.error(e);
      document.querySelector('output').textContent='Пакет не загрузился. Подключитесь к сети и повторите открытие.';
    });
  }
} else {
 const cacheName='stock-pack-71106266f9e4f0';
 const assets=['offline.html','local.py','bootstrap-grid.min.css','decision.zip','style.css','192.png','512.png','maskable.png','manifest.webmanifest','runtime/pyodide.js','runtime/pyodide.asm.js','runtime/pyodide.asm.wasm','runtime/pyodide-lock.json','runtime/python_stdlib.zip'].map(s=>'/static/'+s).concat(['/sw.js']);
 self.addEventListener('install',e=>e.waitUntil(caches.open(cacheName).then(c=>c.addAll(assets)).then(()=>self.skipWaiting())));
 self.addEventListener('activate',e=>e.waitUntil((async()=>{
   for(const k of await caches.keys()) if((k==='stock-v4'||k.startsWith('stock-pack-')) && k!==cacheName)await caches.delete(k);
   await self.clients.claim();
 })()));
 self.addEventListener('fetch',e=>{
   const u=new URL(e.request.url);
   if(u.origin!==location.origin || e.request.method!=='GET')return;
   if(assets.includes(u.pathname))e.respondWith(caches.open(cacheName).then(c=>c.match(u.pathname)).then(r=>r||fetch(e.request)));
   else if(e.request.mode==='navigate')e.respondWith(fetch(e.request).catch(()=>Response.redirect(u.origin+'/static/offline.html')));
 });
}
