import os,pytest,secrets,re
from fastapi.testclient import TestClient
if os.getenv('TEST_DB')!='1':
    pytest.skip('Только на отдельной тестовой базе с TEST_DB=1',allow_module_level=True)
from main import app,rows
def csrf(c):
    html=c.get('/').text
    return re.search('name=csrf value="([^"]+)"',html)[1]
def signup(c,role='Аналитик'):
    login=secrets.token_hex(8)
    c.post('/action',data=dict(op='register',csrf=csrf(c),role=role,login=login,password=secrets.token_hex(8)))
    p=c.get('/api/projects').json()[0]['id']
    return p,rows('SELECT id FROM runs WHERE pid=:p',p=p)[0].id
def test_access():
    a,b=TestClient(app),TestClient(app)
    p,r=signup(a)
    assert b.get('/api/projects').status_code==401
    signup(b)
    assert b.get(f'/api/result/{p}?rid={r}').status_code==404
    assert a.post('/action',data={'op':'delete','p':p}).status_code==403
def test_export():
    a=TestClient(app)
    p,r=signup(a)
    assert a.get(f'/report/{p}?rid={r}').content[:2]==b'PK'
    assert a.get(f'/api/result/{p}?rid={r}').json()['output']['choice']==120
def test_roles():
    a=TestClient(app)
    p,r=signup(a,'Эксперт')
    assert a.post('/action',data=dict(op='train',csrf=csrf(a),p=p)).status_code==403
def test_run():
    a=TestClient(app)
    p,r=signup(a)
    for op in ['train','predict','copy']:
        resp=a.post('/action',data=dict(op=op,csrf=csrf(a),p=p,rid=r,iterations=50))
        assert resp.status_code==200
    assert len(a.get('/api/projects').json())==2
    assert len(rows('select id from runs where pid=:p',p=p))==2
