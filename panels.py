"""Экран анализа участников и влияния задержки на остатки."""
from static.reference import dynamic
from statistics import mean
from fastapi import HTTPException
def stakeholder_rows(notes):
    roles=['Без атрибутов','Требующий','Дискреционный','Зависимый',
           'Латентный носитель власти','Опасный','Доминирующий','Определяющий']
    result=[]
    for line in notes.replace(',', '\n').splitlines():
        if not line.strip():continue
        v=line.strip().rsplit(maxsplit=1)
        if len(v)!=2 or v[-1] not in [f'{i//4}/{i//2%2}/{i%2}' for i in range(8)]:
            raise ValueError('Участник указывается в формате «Директор 1/1/1». По одному на строку.')
        code=int(v[1].replace('/',''),2)
        result.append([v[0],v[1],roles[code],v[1].count('1')])
    denom=max(1,sum(r[3] for r in result))
    return [r[:3]+[round(100*r[3]/denom,1)] for r in result]
people='Директор 1/1/1, Закупщик 1/1/0, Покупатель 0/1/1, Кладовщик 0/1/0, Поставщик 1/1/0, Аналитик 0/1/0'
def panels(opts,result,m):
    z=[]
    for delay in [3,7,10]:
        path=dynamic(m['last56'],delay,opts.get('target',140))
        z.append([delay,sum(i[4] for i in path),round(mean(i[3] for i in path),2),[i[3] for i in path]])
    scores=[]
    for r in result['rows']:
        scores.append([r['order'],1+sum(i['cvar']<r['cvar'] for i in result['rows']),
                       1+sum(i['regret']<r['regret'] for i in result['rows']),r['ranks']])
    return dict(actors=stakeholder_rows(opts.get('people',people)),points=z,ranks=scores,people=people)
def details(f,opts):
    stakeholder_rows(opts['people'])
    target=int(f.get('target','140'))
    if not 1<=target<=10**6:raise ValueError('Целевой запас должен быть от 1 до 1 000 000.')
    opts['target']=target
    opts['root']=f.get('root','')
    return opts
