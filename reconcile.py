#!/usr/bin/env python3
"""逐筆對帳核心：純 Python 標準庫，亦可被 UI 或命令列呼叫。"""
from __future__ import annotations
import argparse, csv, json, sys
from collections import defaultdict
from dataclasses import dataclass, asdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from datetime import date

FIELDS = ("business_date","store_id","terminal_id","order_id","transaction_id","type","original_order_id","amount","payment_method","currency")

@dataclass(frozen=True)
class Row:
    side: str; line: int; business_date: str; store_id: str; terminal_id: str
    order_id: str; transaction_id: str; type: str; original_order_id: str
    amount: Decimal; payment_method: str; currency: str
    @property
    def key(self): return (self.business_date,self.store_id,self.terminal_id,self.currency,self.transaction_id)
    @property
    def cross_key(self): return (self.store_id,self.terminal_id,self.currency,self.transaction_id)

def load_csv(path: Path, side: str):
    rows=[]
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader=csv.DictReader(f)
        if not reader.fieldnames: raise ValueError(f"{path}: 缺少表頭")
        missing=[x for x in FIELDS if x not in reader.fieldnames]
        if missing: raise ValueError(f"{path}: 缺少欄位 {', '.join(missing)}")
        for raw in reader:
            line = reader.line_num
            try: amount=Decimal((raw.get("amount") or "").strip())
            except InvalidOperation as e: raise ValueError(f"{path} 第 {line} 行 amount 無效") from e
            def s(k): return (raw.get(k) or "").strip()
            if not amount.is_finite(): raise ValueError(f"第 {line} 行金額必須為有限數值")
            if s('type').upper() not in ('SALE','REFUND'): raise ValueError(f"第 {line} 行交易類型無效")
            if (s('type').upper()=='SALE' and amount<=0) or (s('type').upper()=='REFUND' and amount>=0): raise ValueError(f"第 {line} 行銷售須正數、退款須負數")
            for field in ('business_date','store_id','terminal_id','currency'):
                if not s(field): raise ValueError(f"第 {line} 行 {field} 不可空白")
            try: date.fromisoformat(s('business_date'))
            except ValueError as e: raise ValueError(f"第 {line} 行營業日無效") from e
            rows.append(Row(side,line,s("business_date"),s("store_id"),s("terminal_id"),s("order_id"),s("transaction_id"),s("type").upper(),s("original_order_id"),amount,s("payment_method").upper(),s("currency").upper()))
    return rows

def reconcile(store, settlement):
    diffs=[]
    def add(status, row, detail, other=None):
        diffs.append({"side": row.side if other is None else "both", "line": row.line, "transaction_id": row.transaction_id, "status": status, "detail": detail, "other_line": other.line if other else ""})
    groups={"store":defaultdict(list),"settlement":defaultdict(list)}
    for row in store+settlement:
        # 退款沒有任一共用識別欄位時，不猜測配對。
        if not row.transaction_id or (row.type == "REFUND" and not row.original_order_id):
            add("UNVERIFIED_ORIGINAL_ORDER" if row.type == "REFUND" else "MISSING_TRANSACTION_ID", row, "缺少唯一識別欄位，未以金額自動配對")
        else: groups[row.side][row.key].append(row)
    all_keys=set(groups["store"])|set(groups["settlement"])
    used=set()
    for key in sorted(all_keys):
        a,b=groups["store"].get(key,[]),groups["settlement"].get(key,[])
        if len(a)>1:
            for r in a[1:]: add("DUPLICATE_KEY",r,f"門市端重複鍵；相關行號 {','.join(str(x.line) for x in a)}")
        if len(b)>1:
            for r in b[1:]: add("DUPLICATE_KEY",r,f"結算端重複鍵；相關行號 {','.join(str(x.line) for x in b)}")
        n=min(len(a),len(b))
        for i in range(n):
            x,y=a[i],b[i]; used.add(y.line)
            checks=(("AMOUNT_MISMATCH",x.amount!=y.amount,f"門市 {x.amount} ≠ 結算 {y.amount}"),("TYPE_MISMATCH",x.type!=y.type,f"門市 {x.type} ≠ 結算 {y.type}"),("ORIGINAL_ORDER_MISMATCH",x.original_order_id!=y.original_order_id,f"門市原訂單 {x.original_order_id or '(空)'} ≠ 結算 {y.original_order_id or '(空)'}"),("PAYMENT_METHOD_MISMATCH",x.payment_method!=y.payment_method,f"門市 {x.payment_method} ≠ 結算 {y.payment_method}"))
            for status,bad,detail in checks:
                if bad: add(status,x,detail,y)
        if b:
            for r in a[n:]: add("MISSING_IN_SETTLEMENT",r,"結算缺筆")
        if a:
            for r in b[n:]: add("EXTRA_IN_SETTLEMENT",r,"結算多筆")
    # 僅日期不同的單邊資料：唯一候選才標跨日，避免猜錯。
    s_only=[r for r in store if r.key not in groups["settlement"] and r.transaction_id and not (r.type=="REFUND" and not r.original_order_id)]
    t_only=[r for r in settlement if r.key not in groups["store"] and r.transaction_id and not (r.type=="REFUND" and not r.original_order_id)]
    for x in s_only:
        candidates=[y for y in t_only if y.cross_key==x.cross_key]
        if len(candidates)==1 and sum(r.cross_key==x.cross_key for r in s_only)==1:
            y=candidates[0]; used.add(y.line); add("CROSS_DATE_PENDING",x,f"營業日 {x.business_date} ≠ {y.business_date}，待人工確認",y)
            for field,status in (("amount","AMOUNT_MISMATCH"),("type","TYPE_MISMATCH"),("original_order_id","ORIGINAL_ORDER_MISMATCH"),("payment_method","PAYMENT_METHOD_MISMATCH")):
                if getattr(x,field)!=getattr(y,field): add(status,x,f"{field}: {getattr(x,field)} ≠ {getattr(y,field)}",y)
    # 重建單邊差異，排除已標跨日者。
    existing={(d["side"],d["line"],d["status"]) for d in diffs}
    for x in s_only:
        if not any(d["line"]==x.line and d["status"]=="CROSS_DATE_PENDING" for d in diffs): add("MISSING_IN_SETTLEMENT",x,"門市檔沒有對應資料")
    for y in t_only:
        if y.line not in used: add("EXTRA_IN_SETTLEMENT",y,"結算檔沒有對應資料")
    diffs.sort(key=lambda d:(d["line"],d["side"],d["status"]))
    summary={"storeCount":len(store),"settlementCount":len(settlement),"storeNet":str(sum((x.amount for x in store),Decimal(0))),"settlementNet":str(sum((x.amount for x in settlement),Decimal(0))),"diffRows":len(diffs),"passed":not diffs}
    return diffs,summary

def main(argv=None):
    p=argparse.ArgumentParser(); p.add_argument("--store",type=Path,required=True); p.add_argument("--settlement",type=Path,required=True); p.add_argument("--out-csv",type=Path,default=Path("diff_report.csv")); p.add_argument("--out-json",type=Path,default=Path("summary.json")); a=p.parse_args(argv)
    try: diffs,summary=reconcile(load_csv(a.store,"store"),load_csv(a.settlement,"settlement"))
    except (OSError,ValueError) as e: print(f"錯誤：{e}",file=sys.stderr); return 2
    with a.out_csv.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=("side","line","other_line","transaction_id","status","detail")); w.writeheader(); w.writerows(diffs)
    a.out_json.write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(summary,ensure_ascii=False,indent=2)); return 0 if summary["passed"] else 1
if __name__=="__main__": sys.exit(main())
