"""Учебный эталон ИИ для сравнения с собственной реализацией студента (§ 1.6)."""
from math import ceil,log,isfinite
from random import Random
from statistics import mean,stdev

def dynamic(series,delay,target):
    stock=target
    queue=[0]*delay
    path=[]
    for day,d in enumerate(series,1):
        delivery=queue.pop(0)
        stock+=delivery
        sold=min(stock,d)
        stock-=sold
        order=max(0,target-stock-sum(queue))
        queue.append(order)
        path.append([day,d,delivery,stock,d-sold,order])
    return path

def tail(loss,p,alpha):
    mass=1-alpha
    total=0
    for cost,prob in sorted(zip(loss,p),reverse=True):
        portion=min(mass,prob)
        total+=portion*cost
        mass-=portion
        if mass<=1e-12: break
    return total/(1-alpha)

def normalize(x):
    lo,hi=min(x),max(x)
    return [(a-lo)/(hi-lo) if hi>lo else 0 for a in x]

def divergence(x):
    if sum(x)==0:return 0
    return max(0,1+sum((v/sum(x))*log(v/sum(x)) for v in x if v>0)/log(len(x)))

def solve(q,orders,history,stock=20,hold=40,short=160,alpha=.8,w=.5,n=1000):
    if not (len(q)==3 and 2<=len(orders)<=15 and len(set(orders))==len(orders)
            and all(isfinite(v) and 0<=v<=1e7 for v in [*q,*orders,stock,hold,short])
            and q[0]<=q[1]<=q[2] and all(v==int(v) for v in [*orders,stock])
            and 0<alpha<1 and 0<=w<=1 and min(short,hold)>0):
        raise ValueError("Проверьте квантили, ставки, остаток и 2–15 разных целых партий.")
    # Ближайший узел по уровню квантиля: границы 0.30 и 0.70.
    p=[.3,.4,.3]
    def matrix(demand):
        return [[hold*max(0,stock+a-d)+short*max(0,d-stock-a) for d in demand] for a in orders]
    def score(mass,mat):
        best=list(map(min,zip(*mat)))
        risk=[tail(row,mass,alpha) for row in mat]
        regret=[sum(pi*(v-b) for pi,v,b in zip(mass,row,best)) for row in mat]
        return risk,regret
    mat=matrix(q)
    risk,regret=score(p,mat)
    a,b=divergence(risk),divergence(regret)
    obj=a/(a+b) if a+b>1e-10 else .5
    safety=1.645*stdev(history)*7**.5
    target=ceil(mean(history)*7+safety)
    path=dynamic(history,7,target)
    stress=sum(row[4] for row in path)/max(sum(history),1)
    # Заданный приоритет, энтропия и частота дефицита в модели с задержкой.
    weight=.5*w+.3*obj+.2*(.5+.5*stress)
    rng=Random(26)
    ranks=[[0.]*len(orders) for _ in orders]
    for _ in range(n):
        mass=[rng.gammavariate(40*v,1) for v in p]
        mass=[v/sum(mass) for v in mass]
        x,y=score(mass,mat)
        u=rng.uniform(max(0,weight-.2),min(1,weight+.2))
        vals=[round(u*i+(1-u)*j,10) for i,j in zip(normalize(x),normalize(y))]
        for i,v in enumerate(vals):
            k=sum(z<v for z in vals)
            count=vals.count(v)
            for j in range(k,k+count):ranks[i][j]+=1/(count*n)
    rows=[dict(order=t,cost=c,cvar=r,regret=g,first=100*rank[0],ranks=rank)
          for t,c,r,g,rank in zip(orders,mat,risk,regret,ranks)]
    return dict(rows=rows,choice=max(rows,key=lambda r:(r['first'],-r['regret']))['order'],
        classic=max(0,target-stock),safety=safety,stress=stress,weight=weight,obj=obj,path=path)
