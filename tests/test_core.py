import pandas as pd
import ml,pytest
from calc import solve
from static.reference import dynamic,tail
d=pd.read_csv('data/sales.csv')
def calc(**kw):
    return solve([80,120,150],[60,80,100,120,140],d.units.tail(56).tolist(),**kw)
def test_partial_tail():assert tail([0,50,100],[.5,.4,.1],.8)==pytest.approx(75)
def test_risk():assert [r['cvar'] for r in calc()['rows']]==pytest.approx([11200,8000,4800,2400,3200])
def test_regret():assert [r['regret'] for r in calc()['rows']]==pytest.approx([5800,3800,1800,1400,1600])
def test_ranks():assert sum(i['first'] for i in calc()['rows'])==pytest.approx(100)
def test_winner():assert calc()['choice']==120
def test_level():
    with pytest.raises(ValueError):calc(alpha=1)
def test_missing_day():
    with pytest.raises(ValueError):ml.clean(d.drop(index=240))
def test_nonnegative():
    with pytest.raises(ValueError):ml.clean(d.assign(units=-1))
def test_lag():
    x=ml.design(d);t=d.copy();t.loc[300:,'units']=1
    pd.testing.assert_frame_equal(x[ml.F].iloc[:245],ml.design(t)[ml.F].iloc[:245])
def test_balance():
    last=140
    for _,demand,supply,stock,lost,order in dynamic(d.units,7,140):
        assert stock==last+supply-demand+lost
        last=stock
def test_determinism():assert calc()==calc()
def test_equal_costs():
    s=solve([1,2,3],[1,2],[1]*56,stock=0,hold=1,short=1)
    assert all(sum(i['ranks'])==pytest.approx(1) for i in s['rows'])
def test_fit():
    o,m,p=ml.train(d)
    assert len(p)==84 and len(m)==3 and o['boost']['mae']==pytest.approx(24.67226,abs=.001)
    assert (p.q10<=p.q50).all() and (p.q50<=p.q90).all()
