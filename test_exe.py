import os,subprocess,time,urllib.request,json,socket,io,csv
from pathlib import Path
from test_suite import row
from reconcile import FIELDS

def main():
    with socket.socket() as sock: sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    env=os.environ.copy();env['PATH']=os.environ.get('SystemRoot',r'C:\Windows')+r'\System32';env.pop('PYTHONPATH',None);env.pop('PYTHONHOME',None)
    exe=Path('outputs/JayReconcile.exe').resolve()
    process=subprocess.Popen([str(exe),'--no-browser','--port',str(port)],env=env)
    url=f'http://127.0.0.1:{port}/'
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(url,timeout=1).close();break
            except OSError: time.sleep(.2)
        else:raise RuntimeError('EXE startup failed')
        def text(rows):
            buf=io.StringIO();w=csv.writer(buf);w.writerow(FIELDS)
            for r in rows:w.writerow([str(getattr(r,k)) for k in FIELDS])
            return buf.getvalue()
        cases=[([row('store','R17')],[row('settlement','R16')],{'MISSING_IN_SETTLEMENT','EXTRA_IN_SETTLEMENT'}),([row('store','R1'),row('store','R2',line=3)],[row('settlement','R1'),row('settlement','R1',line=3)],{'DUPLICATE_KEY','MISSING_IN_SETTLEMENT','EXTRA_IN_SETTLEMENT'}),([row('store','A','300'),row('store','B','700')],[row('settlement','A','700'),row('settlement','B','300')],{'AMOUNT_MISMATCH'}),([row('store',original_order_id='A')],[row('settlement',original_order_id='B')],{'ORIGINAL_ORDER_MISMATCH'}),([row('store'),row('store','B')],[row('settlement',business_date='2026-12-28'),row('settlement','B',payment_method='CASH')],{'CROSS_DATE_PENDING','PAYMENT_METHOD_MISMATCH'}),([row('store','',type='REFUND',amount='-100')],[row('settlement','',type='REFUND',amount='-100')],{'UNVERIFIED_ORIGINAL_ORDER'})]
        for a,b,expected in cases:
            request=urllib.request.Request(url+'api/reconcile',json.dumps({'store':text(a),'settlement':text(b)}).encode(),{'Content-Type':'application/json'})
            data=json.load(urllib.request.urlopen(request));assert not data['summary']['passed'];assert {d['status'] for d in data['diffs']}==expected
        os.environ['JAY_TEST_URL']=url
        from test_browser import main as browser_test
        browser_test()
        print('PASS: packaged EXE, Python removed from PATH, six scenarios plus real Chromium acceptance')
    finally:
        subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'],capture_output=True)
if __name__=='__main__':main()
