import json
from js import document as doc,window,localStorage,decodeURIComponent
from pyodide.ffi import create_proxy
from pyodide.http import pyfetch
el=doc.getElementById
out=doc.querySelector('output')
if window.location.hash:
    localStorage.setItem('stock26',decodeURIComponent(window.location.hash[1:]))
    window.history.replaceState(None,'','/static/offline.html')
x=json.loads(localStorage.getItem('stock26') or '{}')

async def sync(event=None):
    if not x.get('dirty'):return
    el('sync').textContent='Сохранено здесь. При появлении сети откройте эту страницу для синхронизации.'
    try:
        r=await pyfetch('/api/sync',method='POST',headers={'Content-Type':'application/json','X-Stock':'sync'},body=json.dumps(x))
        if r.ok:
            x['dirty']=False
            localStorage.setItem('stock26',json.dumps(x))
            el('sync').textContent='Параметры отправлены на сервер.'
    except Exception:pass

async def run(event=None):
    try:
        a=x['args'].copy()
        a['orders']=list(map(int,el('orders').value.split()))
        a['stock']=int(el('stock').value)
        res=solve(history=x['history'],**a)
        out.textContent='Заказать '+str(res['choice'])+' шт.\n'+'\n'.join('%d шт. · CVaR %.0f · первое место %.1f%%'%(v['order'],v['cvar'],v['first']) for v in res['rows'])
        if event is not None:
            x.update(args=a,dirty=True)
            localStorage.setItem('stock26',json.dumps(x))
        await sync()
    except ValueError:out.textContent='Проверьте остаток и варианты заказа.'

def clear(e):
    localStorage.removeItem('stock26')
    window.location.reload()
if x:
    el('label').textContent=x['name']+' · учебный эталон ИИ. Копия видна в этом браузере.'
    el('stock').value=str(int(x['args']['stock']))
    el('orders').value=' '.join(str(int(i)) for i in x['args']['orders'])
    el('calc').onclick=create_proxy(run)
    el('remove').onclick=create_proxy(clear)
    window.addEventListener('online',create_proxy(sync))
    await run()
else:out.textContent="Сначала сохраните проект из основной страницы при наличии сети."
