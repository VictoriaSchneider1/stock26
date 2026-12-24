// Служебный код PWA. Расчёты выполняет Python.
if (typeof window !== 'undefined') {
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js');
  if (location.pathname === '/static/offline.html') {
    loadPyodide({indexURL:'/static/runtime/'}).then(async py => {
      await py.runPythonAsync(await (await fetch('/static/decision.py')).text());
      await py.runPythonAsync(await (await fetch('/static/local.py')).text());
    }).catch(()=>document.querySelector('output').textContent='Нет среды Python. Подключитесь к сети и обновите страницу.');
  }
} else {
 const cacheName='stock-v4';
 const assets=['offline.html','local.py','decision.py','style.css','192.png','512.png','manifest.webmanifest','runtime/pyodide.js','runtime/pyodide.asm.js','runtime/pyodide.asm.wasm','runtime/pyodide-lock.json','runtime/python_stdlib.zip'].map(s=>'/static/'+s).concat(['/sw.js']);
 self.addEventListener('install',e=>e.waitUntil(caches.open(cacheName).then(c=>c.addAll(assets)).then(()=>self.skipWaiting())));
 self.addEventListener('activate',e=>e.waitUntil(caches.delete('stock-v3').then(()=>self.clients.claim())));
 self.addEventListener('fetch',e=>{
   let u=new URL(e.request.url);
   if(u.origin!==location.origin || e.request.method!=='GET')return;
   if(assets.includes(u.pathname))e.respondWith(caches.open(cacheName).then(c=>c.match(e.request)).then(r=>r||fetch(e.request)));
   else if(e.request.mode==='navigate')e.respondWith(fetch(e.request).catch(()=>Response.redirect(u.origin+'/static/offline.html')));
 });
}
