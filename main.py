import io,os,secrets,json,joblib
from pathlib import Path
from functools import lru_cache
import pandas as pd
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import FastAPI,Request,HTTPException
from fastapi.responses import RedirectResponse,Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy import create_engine,text
from dotenv import load_dotenv
from starlette.concurrency import run_in_threadpool
from calc import mode,solve
import ml, panels as panel_module

load_dotenv()
db=create_engine(os.environ['DATABASE_URL'],pool_pre_ping=True)
app=FastAPI(title="Запасы • 26")
app.add_middleware(SessionMiddleware,secret_key=os.environ["SECRET_KEY"],same_site='lax',
                   https_only=os.getenv("HTTPS")=="1")
app.mount("/static",StaticFiles(directory="static"),name='static')
tpl=Jinja2Templates(directory='templates')
ph=PasswordHasher()
store=Path('models_store')
store.mkdir(exist_ok=True)
default=json.loads(Path("data/run.json").read_text(encoding='utf8'))
source='Olist • informatica_acessorios'
license_name='CC BY-NC-SA 4.0'
def dump(x):return json.dumps(x,ensure_ascii=False,allow_nan=False)
def rows(sql,**kw):
    with db.begin() as c:
        r=c.execute(text(sql),kw)
        return r.mappings().all() if r.returns_rows else []
def go(where='/'):return RedirectResponse(where,303)
def require(r):
    if not r.session.get("uid"):raise HTTPException(401,"Войдите в систему")
    return r.session['uid']
def project(r,p):
    z=rows("SELECT * FROM projects WHERE uid=:u AND id=:p",u=require(r),p=p)
    if not z:raise HTTPException(404,"Проект недоступен")
    return z[0]
def addrun(pid,d,out,src,lic,artifact=None):
    return rows("""INSERT INTO runs(pid,source,license,dataset,digest,metrics,artifact) VALUES
      (:p,:s,:l,CAST(:d AS jsonb),:h,CAST(:m AS jsonb),:a) RETURNING id""",
      p=pid,s=src,l=lic,d=d.to_json(orient='records',date_format='iso'),h=out['version'],
      m=dump(out),a=artifact)[0]['id']
def create(uid,name,opts=None):
    pid=rows("INSERT INTO projects(uid,name,settings) VALUES(:u,:n,CAST(:o AS jsonb)) RETURNING id",
             u=uid,n=name,o=dump(opts or {}))[0]['id']
    addrun(pid,pd.read_csv('data/sales.csv'),default,source,license_name,
           'quantiles.joblib' if (store/'quantiles.joblib').exists() else None)
    return pid
@lru_cache(maxsize=6)
def models(name):return joblib.load(store/name)
def parameters(m):
    return dict(q=[round(t) for t in m['quantiles']],orders=[60,80,100,120,140],
                stock=20,hold=40,short=160,alpha=.8,w=.5)
@app.get('/sw.js')
def worker():
    return Response(Path('static/sw.js').read_bytes(),media_type="application/javascript",headers={'Cache-Control':'no-cache'})
@app.get('/')
def home(request:Request,p:int=0,rid:int=0):
    s=request.session
    ctx=dict(csrf=s.setdefault("csrf",secrets.token_urlsafe()),error=s.pop("note",None),mode=mode)
    if s.get('uid'):
        ps=rows("SELECT * FROM projects WHERE uid=:u ORDER BY id",u=s["uid"])
        ctx['ps']=ps
        if ps:
            pr=project(request,p or ps[0]['id'])
            runs=rows("SELECT id,source,metrics,created FROM runs WHERE pid=:p ORDER BY id DESC",p=pr.id)
            run=next((i for i in runs if i.id==rid),runs[0])
            m=run.metrics
            params=parameters(m)
            opts=pr.settings
            if opts.get("rid")==run.id:params.update(opts['args'])
            result=solve(history=m['last56'],**params)
            ctx.update(**panel_module.panels(opts,result,m),pr=pr,runs=runs,run=run,m=m,o=opts,a=params,result=result)
    return tpl.TemplateResponse(request=request,name='index.html',context=ctx,headers={'Cache-Control':'no-store'})
@app.post('/action')
async def action(request:Request):
    s=request.session
    f=await request.form()
    if not s.get('csrf') or not secrets.compare_digest(s['csrf'],f.get('csrf','')):raise HTTPException(403)
    op=f['op']
    url='/'
    try:
        if op in ('register','login'):
            login=f['login'].strip()[:50]
            pw=f['password']
            us=rows('SELECT * FROM users WHERE login=:l',l=login)
            if op=='register':
                if us or len(login)<3 or len(pw)<8:raise ValueError("Имя занято или слишком короткое. Пароль от 8 символов.")
                us=rows("INSERT INTO users(login,pw,role) VALUES(:l,:h,:r) RETURNING *",
                        l=login,h=ph.hash(pw),r=f['role'])
                create(us[0].id,'Компьютерные аксессуары')
            if not us or not ph.verify(us[0].pw,pw):raise ValueError("Проверьте имя и пароль.")
            s.clear()
            s.update(uid=us[0].id,login=login,role=us[0].role)
            return go()
        if op=='exit':
            s.clear()
            return go()
        u=require(request)
        if op=='new':
            return go('/?p='+str(create(u,f['name'][:80])))
        p=int(f['p'])
        pr=project(request,p)
        url=f'/?p={p}'
        if op=='delete':
            rows('DELETE FROM projects WHERE id=:p',p=p)
            return go()
        if op=='copy':
            new=create(u,pr.name[:72]+' • копия')
            rows("DELETE FROM runs WHERE pid=:p",p=new)
            mapping={}
            for rr in rows("SELECT * FROM runs WHERE pid=:p ORDER BY id",p=p):
                mapping[rr.id]=addrun(new,pd.DataFrame(rr.dataset),rr.metrics,rr.source,rr.license,rr.artifact)
            cfg=pr.settings.copy()
            if cfg: cfg['rid']=mapping[cfg['rid']]
            rows("UPDATE projects SET settings=CAST(:o AS jsonb) WHERE id=:p",o=dump(cfg),p=new)
            return go('/?p='+str(new))
        if op=='train':
            if s['role']!='Аналитик':raise HTTPException(403)
            file=f.get('data')
            d=pd.read_csv('data/sales.csv')
            src,lic=source,license_name
            if file and file.filename:
                if file.size>3000000:raise ValueError("Предел файла 3 МБ")
                d=(pd.read_excel if file.filename.endswith('.xlsx') else pd.read_csv)(file.file)
                src,lic=f['source'].strip(),f['license'].strip()
                if not src or not lic:raise ValueError("Заполните источник и лицензию.")
            d=ml.clean(d)
            it=int(f['iterations'])
            if it not in [50,100,150]:raise ValueError("Недопустимые параметры.")
            out,ms,_=await run_in_threadpool(ml.train,d,it)
            name=secrets.token_hex(16)+'.joblib'
            joblib.dump(ms,store/name)
            rid=addrun(p,d,out,src,lic,name)
            return go(url+f'&rid={rid}')
        rid=int(f['rid'])
        run=rows('SELECT * FROM runs WHERE id=:r AND pid=:p',p=p,r=rid)
        if not run:raise HTTPException(404)
        run=run[0]
        m=run.metrics
        url+=f'&rid={rid}'
        args=parameters(m)
        if op=='predict':
            if run.artifact and (store/run.artifact).exists():
                x=ml.design(pd.DataFrame(run.dataset)).iloc[[-1]][ml.F]
                args['q']=sorted(max(0,round(t.predict(x)[0])) for t in models(run.artifact))
        elif op=='solve':
            args={k:float(f[k]) for k in ['stock','hold','short','alpha','w']}
            args['q']=[int(f[k]) for k in ['q10','q50','q90']]
            args['orders']=[int(t) for t in f['orders'].replace(',',' ').split()]
            file=f.get('alternatives')
            if file and file.filename:
                alt=(pd.read_excel if file.filename.endswith('.xlsx') else pd.read_csv)(file.file)
                args['orders']=[float(v) for v in alt['order']]
        else:raise HTTPException(400)
        result=solve(history=m['last56'],**args)
        opts=dict(rid=rid,args=args,goal=f.get('goal',''),people=f.get('people',''),cat=f.get('cat',''))
        if op=='predict':opts={**pr.settings,'rid':rid,'args':args}
        if op=='solve':opts=panel_module.details(f,opts)
        rows("UPDATE projects SET name=:n,settings=CAST(:o AS jsonb) WHERE id=:p",
             n=f.get('name',pr.name)[:80],o=dump(opts),p=p)
        rows("INSERT INTO decisions(rid,inputs,results) VALUES(:r,CAST(:a AS jsonb),CAST(:x AS jsonb))",
             r=rid,a=dump(args),x=dump(result))
    except (ValueError,KeyError,VerifyMismatchError,TypeError,OverflowError) as e:
        s['note']=str(e)[:160] if isinstance(e,ValueError) else "Проверьте поля, пароль и формат таблицы."
    return go(url)
@app.get('/api/projects')
def projects(request:Request):
    return [dict(i) for i in rows('SELECT id,name,settings FROM projects WHERE uid=:u',u=require(request))]
@app.get('/api/result/{p}')
def result(request:Request,p:int,rid:int):
    pr=project(request,p)
    rr=rows('SELECT * FROM runs WHERE pid=:p AND id=:r',p=p,r=rid)
    if not rr:raise HTTPException(404)
    m=rr[0].metrics
    a=pr.settings['args'] if pr.settings.get('rid')==rid else parameters(m)
    return dict(model=m,inputs=a,output=solve(history=m['last56'],**a))
@app.get('/report/{p}')
def export(request:Request,p:int,rid:int):
    z=result(request,p,rid)
    data=io.BytesIO()
    with pd.ExcelWriter(data,engine='openpyxl') as writer:
        pd.DataFrame(z['output']['rows']).to_excel(writer,sheet_name='Решение',index=False)
        pd.DataFrame([z['inputs']]).to_excel(writer,sheet_name='Параметры',index=False)
        m=z['model']
        pd.DataFrame([m['boost'],m['base']],index=['CatBoost','Базовая']).assign(
            run=rid,sha256=m['version']).to_excel(writer,sheet_name='Модели')
    return Response(data.getvalue(),media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition":"attachment; filename=order.xlsx"})
@app.post('/api/sync')
def sync(request:Request,x:dict):
    if request.headers.get("X-Stock")!="sync" or require(request)!=x["uid"]:raise HTTPException(403)
    pr=project(request,int(x["p"]))
    rid=int(x["rid"])
    r=rows("SELECT metrics FROM runs WHERE id=:r AND pid=:p",p=pr.id,r=rid)
    if not r:raise HTTPException(404)
    a=x['args']
    if set(a)!=set(parameters(r[0].metrics)):raise HTTPException(422)
    try:res=solve(history=r[0].metrics["last56"],**a)
    except (ValueError,TypeError):raise HTTPException(422)
    rows("UPDATE projects SET settings=CAST(:o AS jsonb) WHERE id=:p",
         o=dump({**pr.settings,"rid":rid,"args":a}),p=pr.id)
    rows("INSERT INTO decisions(rid,inputs,results) VALUES(:r,CAST(:a AS jsonb),CAST(:x AS jsonb))",
         r=rid,a=dump(a),x=dump(res))
    return {"order":res['choice']}
