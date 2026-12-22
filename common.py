"""Shared standalone helpers. No remote calls; data is stored only in the local app directory."""
from __future__ import annotations
import csv, io, json, os, sqlite3, uuid
from pathlib import Path
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from fastapi import HTTPException, UploadFile
from fastapi.responses import Response
from openpyxl import load_workbook, Workbook

MAX_UPLOAD = 8 * 1024 * 1024
MAX_ROWS = 10000
ROOT = Path(__file__).resolve().parent

def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
def val(x):
    if x is None: return ''
    if isinstance(x, (datetime,)): return x.isoformat()
    return str(x)
def money(x):
    try:
        n=Decimal(str(x).strip())
        return n if n.is_finite() else None
    except (InvalidOperation, ValueError, TypeError): return None
def safe_cell(v):
    if isinstance(v, str) and v.startswith(('=', '+', '-', '@', '\t', '\r', '\n')): return "'" + v
    return v
async def read_upload(f: UploadFile):
    b=await f.read(MAX_UPLOAD+1)
    if len(b)>MAX_UPLOAD: raise HTTPException(413,'Files must be 8 MB or smaller.')
    return b
def parse_table(b, name):
    try:
        if name.lower().endswith('.xlsx'):
            import zipfile
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                if sum(x.file_size for x in z.infolist())>70*1024*1024: raise ValueError('Expanded workbook exceeds limit.')
            wb=load_workbook(io.BytesIO(b),read_only=True,data_only=False,keep_links=False)
            ws=wb.active
            if ws.max_column and ws.max_column>150: raise ValueError('Maximum 150 columns.')
            it=ws.iter_rows(values_only=True)
            h=[val(c).strip() for c in next(it,())]
            lines=[]
            for i,r in enumerate(it):
                if i>=MAX_ROWS: raise ValueError('Maximum 10,000 rows.')
                lines.append([val(c) for c in r])
            wb.close()
        elif name.lower().endswith('.csv'):
            s=b.decode('utf-8-sig'); rd=csv.reader(io.StringIO(s)); h=[x.strip() for x in next(rd,[])]
            lines=[]
            for i,r in enumerate(rd):
                if i>=MAX_ROWS: raise ValueError('Maximum 10,000 rows.')
                if len(r)>len(h): raise ValueError('A row has more fields than the header.')
                lines.append(r)
        else: raise ValueError('Only CSV and XLSX files are supported.')
        if not h or any(not x for x in h) or len(h)!=len(set(h)) or len(h)>150: raise ValueError('Headers must be nonempty, unique and at most 150 columns.')
        rows=[{'_row':i+2,**{k:val(r[j]) if j<len(r) else '' for j,k in enumerate(h)}} for i,r in enumerate(lines) if any(str(v).strip() for v in r)]
        if '_row' in h: raise ValueError('The header _row is reserved.')
        return {'name':Path(name).name,'headers':h,'rows':rows}
    except (ValueError, UnicodeError, OSError, StopIteration) as e: raise HTTPException(400,str(e)) from e
    except Exception as e: raise HTTPException(400,'Could not parse the file. Check its format and contents.') from e

def db():
    data=Path(os.getenv('APP_DATA_DIR',str(ROOT/'data')))
    data.mkdir(parents=True,exist_ok=True)
    conn=sqlite3.connect(data/'history.db',timeout=10)
    conn.execute('CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, created TEXT NOT NULL, summary TEXT NOT NULL, result TEXT NOT NULL)')
    return conn
def save_run(summary, result):
    rid=uuid.uuid4().hex[:16]; created=now()
    with db() as c:
        c.execute('INSERT INTO runs VALUES(?,?,?,?)',(rid,created,json.dumps(summary),json.dumps(result,ensure_ascii=False)))
    return {'id':rid,'created':created}
def runs():
    with db() as c:
        return [{'id':r[0],'created':r[1],**json.loads(r[2])} for r in c.execute('SELECT id,created,summary FROM runs ORDER BY rowid DESC LIMIT 50')]
def get_run(rid):
    with db() as c: row=c.execute('SELECT result FROM runs WHERE id=?',(rid,)).fetchone()
    if not row: raise HTTPException(404,'Run not found.')
    return json.loads(row[0])
def csv_response(rows, headers, name):
    f=io.StringIO(); w=csv.writer(f); w.writerow(headers)
    for r in rows: w.writerow([safe_cell(r.get(k,'')) for k in headers])
    return Response(f.getvalue(),media_type='text/csv; charset=utf-8',headers={'Content-Disposition':f'attachment; filename="{name}"'})
def json_response(data,name):
    return Response(json.dumps(data,indent=2,ensure_ascii=False),media_type='application/json',headers={'Content-Disposition':f'attachment; filename="{name}"'})
def xlsx_response(sheets,name):
    wb=Workbook(); wb.remove(wb.active)
    from openpyxl.styles import Font, PatternFill
    for title,(headers,rows) in sheets.items():
        ws=wb.create_sheet(title[:31]); ws.append(headers)
        for c in ws[1]: c.font=Font(color='FFFFFF',bold=True); c.fill=PatternFill('solid',fgColor='223A57')
        for r in rows: ws.append([safe_cell(r.get(k,'')) for k in headers])
        ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
        for col in ws.columns: ws.column_dimensions[col[0].column_letter].width=min(55,max(13,len(str(col[0].value))+4))
    buf=io.BytesIO();wb.save(buf)
    return Response(buf.getvalue(),media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':f'attachment; filename="{name}"'})
