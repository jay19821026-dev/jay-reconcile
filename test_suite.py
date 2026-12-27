import unittest, threading,json,io,csv,urllib.request
from decimal import Decimal
from reconcile import Row,reconcile,FIELDS
from app import Handler,ThreadingHTTPServer
def row(side,tx='T1',amount='100',**kw):
    values=dict(side=side,line=2,business_date='2026-12-27',store_id='S1',terminal_id='T1',order_id='O1',transaction_id=tx,type='SALE',original_order_id='',amount=Decimal(amount),payment_method='CARD',currency='TWD');values.update(kw);return Row(**values)
class Tests(unittest.TestCase):
    def check(self,a,b,expected):
        d,s=reconcile(a,b);self.assertFalse(s['passed']);self.assertEqual({x['status'] for x in d},set(expected));return d
    def test_1_missing_extra(self): self.check([row('store','R17')],[row('settlement','R16')],['MISSING_IN_SETTLEMENT','EXTRA_IN_SETTLEMENT'])
    def test_2_duplicate(self): self.check([row('store','R1'),row('store','R2',line=3)],[row('settlement','R1'),row('settlement','R1',line=3)],['DUPLICATE_KEY','EXTRA_IN_SETTLEMENT','MISSING_IN_SETTLEMENT'])
    def test_3_amounts(self):
        d=self.check([row('store','A','300'),row('store','B','700',line=3)],[row('settlement','A','700'),row('settlement','B','300',line=3)],['AMOUNT_MISMATCH']);self.assertEqual(len(d),2)
    def test_4_original(self): self.check([row('store',original_order_id='A')],[row('settlement',original_order_id='B')],['ORIGINAL_ORDER_MISMATCH'])
    def test_5_date_payment(self): self.check([row('store'),row('store','B',line=3)],[row('settlement',business_date='2026-12-28'),row('settlement','B',line=3,payment_method='CASH')],['CROSS_DATE_PENDING','PAYMENT_METHOD_MISMATCH'])
    def test_6_unverified(self): self.check([row('store','',type='REFUND',amount='-100')],[row('settlement','',type='REFUND',amount='-100')],['UNVERIFIED_ORIGINAL_ORDER'])
    def test_ui_api(self):
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            url=f'http://127.0.0.1:{server.server_port}'
            for path in ('/','/app.js','/style.css'): self.assertEqual(urllib.request.urlopen(url+path).status,200)
            def text(side):
                buf=io.StringIO();w=csv.writer(buf);w.writerow(FIELDS);r=row(side);w.writerow([str(getattr(r,k)) for k in FIELDS]);return buf.getvalue()
            req=urllib.request.Request(url+'/api/reconcile',json.dumps({s:text(s) for s in ('store','settlement')}).encode(),{'Content-Type':'application/json'})
            self.assertTrue(json.load(urllib.request.urlopen(req))['summary']['passed'])
        finally: server.shutdown();server.server_close();thread.join()
if __name__=='__main__': unittest.main(verbosity=2)
