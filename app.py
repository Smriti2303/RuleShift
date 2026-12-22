"""Explicit, reviewable business-rule simulation. Never modifies external workflows."""
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
from collections import Counter
from difflib import SequenceMatcher
from common import ROOT, read_upload, parse_table, money, save_run, runs, get_run, json_response, csv_response, MAX_ROWS
app=FastAPI(title='RuleShift',version='1.0.0')
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
app.add_middleware(TrustedHostMiddleware, allowed_hosts=['127.0.0.1','localhost','testserver'])
@app.middleware('http')
async def local_safety(request:Request,call_next):
    origin=request.headers.get('origin')
    if request.method not in {'GET','HEAD','OPTIONS'} and origin and origin != str(request.base_url).rstrip('/'):
        return JSONResponse({'detail':'Cross-origin requests are not permitted.'},status_code=403)
    content_length=request.headers.get('content-length','0')
    try:
        if int(content_length)>45*1024*1024:return JSONResponse({'detail':'Request exceeds 45 MB.'},status_code=413)
    except ValueError:return JSONResponse({'detail':'Invalid request size.'},status_code=400)
    response=await call_next(request)
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['X-Frame-Options']='DENY'
    response.headers['Referrer-Policy']='no-referrer'
    response.headers['Cache-Control']='no-store'
    return response
app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
@app.get('/')
def home():return FileResponse(ROOT/'static/index.html')
@app.get('/api/health')
def health():return {'status':'ok'}
@app.get('/api/demo')
def demo():
    return {'old_text':(ROOT/'examples/policy_v1.txt').read_text(),'new_text':(ROOT/'examples/policy_v2.txt').read_text(),'dataset':parse_table((ROOT/'examples/requests.csv').read_bytes(),'requests.csv'),'rule':{'field':'Amount','operator':'>=','old_threshold':'25000','new_threshold':'50000','true_label':'Manager approval','false_label':'Standard approval','source_old':3,'source_new':3},'dependencies':[{'name':'Purchase request form','owner':'Procurement','state':'Mapped'},{'name':'ERP approval routing','owner':'IT','state':'Mapped'},{'name':'Approval FAQ','owner':'Operations','state':'Proposed'}]}
@app.post('/api/upload')
async def upload(file:UploadFile=File(...)):return parse_table(await read_upload(file),file.filename or '')
@app.post('/api/document')
async def doc(file:UploadFile=File(...)):
    b=await read_upload(file); suffix=Path(file.filename or '').suffix.lower()
    try:
        if suffix=='.txt':text=b.decode('utf-8-sig')
        elif suffix=='.pdf':
            import pymupdf
            with pymupdf.open(stream=b,filetype='pdf') as d:
                if len(d)>100:raise ValueError('Maximum 100 pages.')
                text='\n'.join(f'--- Page {i+1} ---\n'+p.get_text() for i,p in enumerate(d))
        elif suffix=='.docx':
            import io,zipfile
            from docx import Document
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                if sum(x.file_size for x in z.infolist())>50*1024*1024:raise ValueError('Document expands beyond limit.')
            d=Document(io.BytesIO(b));text='\n'.join(p.text for p in d.paragraphs)
        else:raise ValueError('Use TXT, PDF or DOCX.')
        if not text.strip() or len(text)>150000:raise ValueError('No extractable text or document too long (150,000 characters).')
        return {'text':text,'name':Path(file.filename).name}
    except Exception as e:raise HTTPException(400,'Unable to extract supported document text: '+str(e)[:150]) from e
def difference(old,new):
    a=old.splitlines();b=new.splitlines(); Changes=[]
    for tag,i,j,k,l in SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
        if tag=='equal':continue
        Changes.append({'type':tag,'old':[{'line':x+1,'text':a[x]} for x in range(i,j)],'new':[{'line':x+1,'text':b[x]} for x in range(k,l)]})
    return Changes
def simulate(p):
    old,new=p.get('old_text',''),p.get('new_text','')
    if len(old)>150000 or len(new)>150000 or len(old.splitlines())>5000 or len(new.splitlines())>5000:raise HTTPException(400,'Document exceeds text or line limits.')
    data=p.get('dataset',{});r=p.get('rule',{});rows=data.get('rows',[])
    if len(rows)>MAX_ROWS:raise HTTPException(400,'Maximum 10,000 requests.')
    field,op=r.get('field'),r.get('operator');a,b=money(r.get('old_threshold')),money(r.get('new_threshold'))
    if field not in data.get('headers',[]) or op not in {'>=','>','<=','<','==','!='} or a is None or b is None:raise HTTPException(400,'Choose an existing numeric field, comparison and valid thresholds.')
    labels=[str(r.get('true_label','')).strip(),str(r.get('false_label','')).strip()]
    if not all(labels) or labels[0]==labels[1]:raise HTTPException(400,'Provide two distinct outcome labels.')
    import operator
    f={'>=':operator.ge,'>':operator.gt,'<=':operator.le,'<':operator.lt,'==':operator.eq,'!=':operator.ne}[op]
    outcomes=[];counts=Counter()
    for i,row in enumerate(rows):
        n=money(row.get(field)); before=after='Unverified'
        if n is not None:before=labels[0] if f(n,a) else labels[1];after=labels[0] if f(n,b) else labels[1]
        state='Unverified' if n is None else ('Changed' if before!=after else 'Unchanged');counts[state]+=1
        outcomes.append({'row':row.get('_row',i+2),'request':row.get('Request ID',row.get(data['headers'][0],i+1)),'value':str(row.get(field,'')),'before':before,'after':after,'status':state})
    def source(text,n):
        ls=text.splitlines()
        try:i=int(n)
        except (ValueError,TypeError):return None
        return {'line':i,'text':ls[i-1]} if 1<=i<=len(ls) else None
    deps=p.get('dependencies',[])
    if len(deps)>50:raise HTTPException(400,'Maximum 50 dependencies.')
    deps=[{'name':str(x.get('name',''))[:150],'owner':str(x.get('owner',''))[:150],'state':'Mapped' if x.get('state')=='Mapped' else 'Proposed','review':'Review required' if a!=b else 'No threshold change'} for x in deps if str(x.get('name','')).strip()]
    return {'name':data.get('name','Requests'),'total':len(rows),'changed':counts['Changed'],'unchanged':counts['Unchanged'],'unverified':counts['Unverified'],'diff':difference(old,new),'rule':r,'evidence':{'old':source(old,r.get('source_old')),'new':source(new,r.get('source_new'))},'outcomes':outcomes,'dependencies':deps,'threshold_changed':a!=b,'before_counts':dict(Counter(x['before'] for x in outcomes)),'after_counts':dict(Counter(x['after'] for x in outcomes))}
@app.post('/api/simulate')
def run(payload:dict):
    r=simulate(payload);info=save_run({'file':r['name'],'changed':r['changed'],'unverified':r['unverified']},r)
    return {**r,**info}
@app.get('/api/history')
def history():return runs()
@app.get('/api/runs/{rid}/json')
def report(rid:str):return json_response(get_run(rid),'ruleshift_impact.json')
@app.get('/api/runs/{rid}/csv')
def export(rid:str):return csv_response(get_run(rid)['outcomes'],['row','request','value','before','after','status'],'decision_replay.csv')
