"""Дневной ряд. Момент прогноза — утро первого дня плановой недели."""
from pathlib import Path
import hashlib, json
import joblib
import numpy as np
import pandas as pd
from catboost import CatBoostRegressor, Pool
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import mean_pinball_loss

Q=[.1,.5,.9]
F=['last','week','before','month','spread','weekday','month_no','trend']
LABELS=['Вчера','7 дней','Пред. неделя','28 дней','Разброс','День недели','Месяц','Тренд']
def clean(d):
    x=d[['date','units']].copy()
    x['date']=pd.to_datetime(x.date).dt.normalize()
    x['units']=pd.to_numeric(x.units)
    x=x.sort_values('date').reset_index(drop=True)
    if len(x)<540 or x.isna().any().any() or not x.date.diff()[1:].eq(pd.Timedelta(days=1)).all():
        raise ValueError("Нужно от 540 последовательных дней без пропусков и повторов.")
    if not x.units.between(0,100000).all() or (x.units%1!=0).any() or x.units.sum()==0:
        raise ValueError("Проверьте целочисленные количества от 0 до 100000.")
    x.units=x.units.astype(int)
    return x

def design(d):
    x=clean(d).set_index('date').units
    x=x.reindex(pd.date_range(x.index[0],periods=len(x)+1))
    h=x.shift(1)
    f=pd.DataFrame(index=x.index)
    f['last']=h
    f['week']=h.rolling(7).sum()
    f['before']=f.week.shift(7)
    f['month']=h.rolling(28).sum()
    f['spread']=h.rolling(28).std()
    f['weekday']=x.index.weekday
    f['month_no']=x.index.month
    f['trend']=f.week-f.before
    f['target']=x.rolling(7).sum().shift(-6)
    # Квантили недельных сумм за последние восемь непересекающихся недель.
    hist=pd.concat([f.week.shift(i*7) for i in range(8)],axis=1)
    for a in Q:
        f[str(a)]=hist.quantile(a,axis=1)
    return f.iloc[56:].copy()

def get_model(depth,a,it):
    return Pipeline([('fill',SimpleImputer(strategy='median')),('model',CatBoostRegressor(
        loss_function=f'Quantile:alpha={a}',iterations=it,depth=depth,learning_rate=.055,
        random_seed=26,thread_count=2,allow_writing_files=False,verbose=False))])

def scores(y,p):
    y=np.asarray(y)
    losses=[mean_pinball_loss(y,p[:,i],alpha=a) for i,a in enumerate(Q)]
    e=abs(y-p[:,1])
    return {k:round(float(v),5) for k,v in dict(mae=e.mean(),rmse=np.sqrt((e**2).mean()),
        smape=np.mean(200*e/np.maximum(np.abs(y)+abs(p[:,1]),1e-9)),
        p10=losses[0],p50=losses[1],p90=losses[2],loss=np.mean(losses),
        cover=((y>=p[:,0])&(y<=p[:,2])).mean(),width=(p[:,2]-p[:,0]).mean()).items()}

def evaluate(train,test,depth,it):
    models=[get_model(depth,a,it).fit(train[F],train.target) for a in Q]
    raw=np.column_stack([m.predict(test[F]) for m in models])
    return models,np.sort(raw.clip(min=0),axis=1)

def train(d,it=100):
    raw=clean(d)
    f=design(raw)
    z=f.dropna()
    tr,te=z.iloc[:-90],z.iloc[-84:]
    def naive(df):
        return df[[str(a) for a in Q]].values
    cv=[]
    for i,(t,v) in enumerate(TimeSeriesSplit(n_splits=3,test_size=42,gap=6).split(tr)):
        a,b=tr.iloc[t],tr.iloc[v]
        for depth in [0,3,5]:
            pred=naive(b) if not depth else evaluate(a,b,depth,it)[1]
            cv.append(dict(fold=i+1,depth=depth,end=str(a.index[-1].date()),start=str(b.index[0].date()),**scores(b.target,pred)))
    by=pd.DataFrame(cv).groupby('depth').loss.mean()
    depth=int(by.loc[[3,5]].idxmin())
    models,pr=evaluate(tr,te,depth,it)
    nxt=f.iloc[[-1]]
    q=sorted(max(0.,float(m.predict(nxt[F])[0])) for m in models)
    def shap(df):
        pool=Pool(models[1][0].transform(df[F]))
        return models[1][1].get_feature_importance(pool,type='ShapValues',thread_count=2)
    local=shap(nxt)[0]
    pred=te[['target']].copy()
    pred[['q10','q50','q90']]=pr
    pred['baseline']=naive(te)[:,1]
    out=dict(version=hashlib.sha256(raw.to_csv(index=False,lineterminator='\n').encode()).hexdigest(),
        depth=depth,iterations=it,seed=26,n=len(raw),train=len(tr),start=str(tr.index[0].date()),
        end=str(tr.index[-1].date()),test_from=str(te.index[0].date()),test_to=str(te.index[-1].date()),
        forecast=str(nxt.index[0].date()),quantiles=q,baseline=naive(nxt)[0].tolist(),
        base=scores(te.target,naive(te)),boost=scores(te.target,pr),
        cv=cv,importance=dict(zip(LABELS,np.abs(shap(te)[:,:-1]).mean(axis=0).tolist())),
        shap=dict(zip(LABELS,local[:-1].tolist())),intercept=float(local[-1]),
        last56=raw.units.tail(56).tolist())
    return out,models,pred
if __name__=='__main__':
    data=pd.read_csv("data/sales.csv")
    out,models,pred=train(data)
    Path('models_store').mkdir(exist_ok=True)
    joblib.dump(models,"models_store/quantiles.joblib")
    Path('data/run.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
    pred.to_csv('data/check.csv',index_label='date')
    print(out)
