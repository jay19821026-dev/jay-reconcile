"""Development-only real Chromium upload/search/download acceptance test."""
import csv,io,threading,json,os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from app import Handler,ThreadingHTTPServer
from reconcile import FIELDS

def csv_text(tx):
    out=io.StringIO();w=csv.writer(out);w.writerow(FIELDS)
    w.writerow(['2026-12-27','S01','T01','O1','S1','SALE','','960','CARD','TWD'])
    w.writerow(['2026-12-27','S01','T01','O1',tx,'REFUND','O1','-180','CARD','TWD'])
    return out.getvalue()

def main():
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    work=Path('work/browser');work.mkdir(parents=True,exist_ok=True)
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch();page=browser.new_page(accept_downloads=True)
            errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(os.environ.get('JAY_TEST_URL',f'http://127.0.0.1:{server.server_port}'))
            expect(page.locator('footer')).to_contain_text('製作人 Jay')
            for side,tx in [('store','R-17'),('settlement','R-16')]:
                page.locator('#'+side).set_input_files({'name':side+'.csv','mimeType':'text/csv','buffer':csv_text(tx).encode()})
            page.locator('#run').click();expect(page.locator('#dc')).to_have_text('2')
            expect(page.locator('#sc')).to_have_text('2');expect(page.locator('#tc')).to_have_text('2')
            expect(page.locator('#rows')).to_contain_text('MISSING_IN_SETTLEMENT')
            expect(page.locator('#rows')).to_contain_text('EXTRA_IN_SETTLEMENT')
            page.locator('#search').fill('R-17');expect(page.locator('#rows tr')).to_have_count(1)
            page.locator('#search').fill('EXTRA_IN_SETTLEMENT');expect(page.locator('#rows tr')).to_have_count(1)
            page.locator('#search').fill('not-found');expect(page.locator('#rows tr')).to_have_count(0)
            page.locator('#search').fill('R-17')
            with page.expect_download() as event:page.locator('#download').click()
            download=event.value;target=work/download.suggested_filename;download.save_as(target)
            with target.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
            assert len(rows)==2 and {r['transaction_id'] for r in rows}=={'R-17','R-16'}
            assert {r['line'] for r in rows}=={'3'}
            page.locator('#search').fill('');page.screenshot(path=str(work/'desktop.png'),full_page=True)
            page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(work/'mobile.png'),full_page=True)
            page.locator('#settlement').set_input_files({'name':'settlement.csv','mimeType':'text/csv','buffer':csv_text('R-17').encode()})
            page.locator('#run').click();expect(page.locator('#result')).to_have_text('對帳通過');expect(page.locator('#dc')).to_have_text('0')
            with page.expect_download() as event:page.locator('#download').click()
            event.value.save_as(work/'matched.csv')
            assert not errors,errors
            browser.close()
        print('PASS: Chromium upload, reconcile, transaction/status/no-result search, full CSV download with line 3, matched result, empty report, desktop/mobile screenshots; no JS errors')
    finally:server.shutdown();server.server_close();thread.join()
if __name__=='__main__':main()
