const $=id=>document.getElementById(id);
const esc=v=>String(v??'').replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
const num=v=>Number(v||0).toLocaleString('en-IN',{maximumFractionDigits:2});
const chip=(v,type='neutral')=>`<span class="chip ${type}">${esc(v)}</span>`;
const kpi=(label,value,foot='',cls='')=>`<div class="panel kpi"><span class="kpi-label">${esc(label)}</span><div class="kpi-num ${cls}">${esc(value)}</div><div class="kpi-foot">${esc(foot)}</div></div>`;
function table(headers,rows){return `<div class="table-scroll"><table><thead><tr>${headers.map(h=>'<th>'+esc(h)+'</th>').join('')}</tr></thead><tbody>${rows.length?rows.map(r=>'<tr>'+r.map(c=>'<td>'+c+'</td>').join('')+'</tr>').join(''):`<tr><td colspan="${headers.length}" class="empty">No matching records</td></tr>`}</tbody></table></div>`}
function showError(e){$('message').className='error'; $('message').textContent=e.message||String(e)}
function clearError(){$('message').className='hidden';$('message').textContent=''}
async function api(url,opts={}){let r=await fetch(url,opts);if(!r.ok){let d;try{d=await r.json()}catch{}throw Error(typeof d?.detail==='string'?d.detail:JSON.stringify(d?.detail||r.statusText))}return r.json()}
async function post(url,data){return api(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})}
function nav(page){document.querySelectorAll('.page').forEach(p=>p.classList.toggle('visible',p.id===page));document.querySelectorAll('[data-page]').forEach(p=>p.classList.toggle('active',p.dataset.page===page));$('crumb').textContent=document.querySelector('[data-page="'+page+'"]')?.textContent.trim()||page;window.scrollTo(0,0)}
document.querySelectorAll('[data-page]').forEach(b=>b.addEventListener('click',()=>{nav(b.dataset.page);if(b.dataset.page==='history')loadHistory()}));
async function loadHistory(){try{let h=await api('/api/history');$('historyTable').innerHTML=table(['When (UTC)','Run','Summary','Report'],h.map(r=>[esc(r.created),esc(r.id),esc(Object.entries(r).filter(([k])=>!['created','id'].includes(k)).map(([k,v])=>k+': '+v).join(' · ')), '<a href="/api/runs/'+encodeURIComponent(r.id)+'/json">JSON</a>']));}catch(e){showError(e)}}
async function busy(btn,fn){clearError();btn.disabled=true;try{await fn()}catch(e){showError(e)}finally{btn.disabled=false}}
function exportLinks(id,formats){$('exports').innerHTML=id?formats.map(([label,format])=>`<a class="btn mini" href="/api/runs/${encodeURIComponent(id)}/${format}">${esc(label)}</a>`).join(' '):''}
function installFileDrop(zone,input,handler){let z=$(zone),f=$(input);f.addEventListener('change',()=>f.files[0]&&handler(f.files[0]));z.addEventListener('dragover',e=>{e.preventDefault();z.classList.add('dragging')});z.addEventListener('dragleave',()=>z.classList.remove('dragging'));z.addEventListener('drop',e=>{e.preventDefault();z.classList.remove('dragging');if(e.dataTransfer.files[0])handler(e.dataTransfer.files[0])})}
