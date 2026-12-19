import {pages,route,RunList,History,Reports,Trace} from './workspace'
import {Reference} from './reference'
import {Playback} from './playback'
import {Bench,External} from './tools'
import React,{useEffect,useState} from 'react'
import {createRoot} from 'react-dom/client'
import './style.css'
type Config={objective:string,simulator:string,budget:number,seed:number,noise:number,strategy:string,mode:string}
type Row={x:number,y:number,trajectory:number[][]}
type Run={id:string,created:string,config:Config,status:string,state?:{rows?:Row[],hypothesis?:string,metrics?:{relative_rmse:number|null,status:string,scale:number,gravity_estimate_m_s2?:number,cooling_rate_estimate_per_s?:number,best_input?:number,best_observed?:number},events?:{role:string,summary:string}[]}}
type Spec=[string,string,number,number,string,string,number]
async function api<T,>(url:string,init?:RequestInit):Promise<T>{
 const r=await fetch(url,init);if(!r.ok)throw Error('Request failed ('+r.status+')');return r.json()
}
function Chart({points,label}:{points:number[][],label:string}){
 if(!points.length)return null
 const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]),low=Math.min(...ys),high=Math.max(...ys),left=Math.min(...xs),right=Math.max(...xs)
 const coords=points.map(([x,y])=>[40+520*(x-left)/(right-left||1),135-110*(y-low)/(high-low||1)])
 return <figure><figcaption>{label}</figcaption><svg viewBox="0 0 600 160" role="img" aria-label={label}>{[25,80,135].map(y=><path key={y} d={`M40 ${y}H560`} stroke="#cbd8d6"/>)}<polyline points={coords.join(' ')} fill="none" stroke="#167b68" strokeWidth="3"/><text x="40" y="155">{left.toFixed(2)}</text><text x="525" y="155">{right.toFixed(2)}</text><text x="1" y="29">{high.toPrecision(2)}</text><text x="1" y="137">{low.toPrecision(2)}</text></svg></figure>
}
function App(){
 const [page,setPage]=useState(route),[dark,theme]=useState(localStorage.getItem('theme')==='dark')
 const navigate=(p:string)=>{location.hash=encodeURI(p);setPage(p);window.scrollTo(0,0)}
 useEffect(()=>{const sync=()=>setPage(route());window.addEventListener('hashchange',sync);return()=>window.removeEventListener('hashchange',sync)},[])
 useEffect(()=>{document.documentElement.dataset.theme=dark?'dark':'light';localStorage.setItem('theme',dark?'dark':'light')},[dark])
 const [catalog,setCatalog]=useState<Record<string,Spec>>({}),[runs,setRuns]=useState<Run[]>([]),[id,select]=useState(''),[r,setRun]=useState<Run>(),[err,error]=useState(''),[busy,setBusy]=useState(false)
 const defaults:Config={objective:'scaling',simulator:'pendulum',budget:8,seed:42,noise:.01,strategy:'adaptive',mode:'offline'}
 const [c,set]=useState<Config>(()=>{try{return {...defaults,...JSON.parse(localStorage.getItem('design')||'{}'),mode:'offline'}}catch{return defaults}})
 useEffect(()=>{localStorage.setItem('design',JSON.stringify({...c,mode:'offline'}))},[c])
 useEffect(()=>{api<Record<string,Spec>>('/api/simulators').then(setCatalog).catch(e=>error(e.message))},[])
 useEffect(()=>{let alive=true;async function refresh(){try{const list=await api<Run[]>('/api/runs');const key=id||list[0]?.id;const current=key?await api<Run>('/api/runs/'+key):undefined;if(alive){setRuns(list);setRun(current)}}catch(e){if(alive)error(String(e))}}refresh();const timer=setInterval(refresh,1600);return()=>{alive=false;clearInterval(timer)}},[id])
 async function launch(e:React.FormEvent){e.preventDefault();setBusy(true);try{const result=await api<{id:string}>('/api/runs',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(c)});select(result.id);navigate("Laboratory");error('')}catch(e){error(String(e))}finally{setBusy(false)}}
 const s=r?.state,rows=s?.rows||[],spec=r&&catalog[r.config.simulator]
 const openRun=(key:string)=>{select(key);navigate('Laboratory')}
 return <div className="shell"><aside className="rail"><div className="brand"><span>∿</span>AutoPhysLab</div><nav aria-label="Main navigation">{pages.map((n,i)=><a href={'#'+encodeURI(n)} aria-current={n===page?'page':undefined} key={n}><span aria-hidden="true">{['◫','＋','∿','◷','▤','≋','◇','⬡','⚙'][i]}</span>{n}</a>)}</nav><button className="theme" onClick={()=>theme(!dark)}>{dark?'☀ Light theme':'◐ Dark theme'}</button></aside><div className="content"><header className="bar"><span>Research workspace  /  <b>{page}</b></span><a className="primary" href="#New%20experiment">＋ New experiment</a></header><main>{err&&<p role="alert">{err}</p>}{page==='Overview'?<article><h1>Laboratory overview</h1><section className="hero"><div><small>SELECTED EXPERIMENT</small><h2>{r?r.config.simulator+' study':'No experiments yet'}</h2><p>{r?r.config.strategy+' design · '+r.config.mode+' execution':'Configure your first numerical experiment.'}</p><button onClick={()=>navigate(r?'Laboratory':'New experiment')}>{r?'Open laboratory':'Create experiment'} →</button></div><div className="instrument"><Trace samples={rows.at(-1)?.trajectory||[]}/>{rows.length>0&&<small>Trajectory · trial {rows.length} · time (s)</small>}</div></section><section className="metrics">{[['Total experiments',runs.length],['Completed',runs.filter(v=>v.status==='Completed').length],['Live AI experiments',runs.filter(v=>v.config.mode==='live').length],['Physics simulators',Object.keys(catalog).length]].map(([k,v])=><div key={k}><small>{k}</small><strong>{v}</strong></div>)}</section><div className="sectionhead"><h2>Recent experiments</h2><a href="#History">View history →</a></div><RunList items={runs.slice(0,5)} onOpen={openRun}/></article>:page==='History'?<History items={runs} onOpen={openRun}/>:page==='Reports'?<Reports items={runs}/>:page==='Benchmarks'?<article><h1>Benchmark studio</h1><Bench/><External/></article>:page==='New experiment'?<article><h1>New experiment</h1><section className="design"><h2>Experimental design</h2><form onSubmit={launch}>{(['simulator','objective','strategy','mode'] as const).map(k=><label key={k}>{k}<select value={c[k]} onChange={e=>set({...c,[k]:e.target.value})}>{(k==='simulator'?Object.keys(catalog):k==='objective'?['scaling','minimize','maximize']:k==='strategy'?['adaptive','sobol','random','uncertainty']:['offline','live']).map(v=><option key={v}>{v}</option>)}</select></label>)}{(['budget','noise','seed'] as const).map(k=><label key={k}>{k==='noise'?'Relative noise':k}<input type="number" required min={k==='budget'?3:0} max={k==='noise'?.15:k==='budget'?40:1000000} step={k==='noise'?.001:1} value={c[k]} onChange={e=>set({...c,[k]:Number(e.target.value)})}/></label>)}<button disabled={busy||!Object.keys(catalog).length}>Start experiment →</button></form></section></article>:page!=="Laboratory"?<Reference page={page} catalog={catalog}/>:<article><h1>{r?r.config.simulator+' laboratory':'Physics laboratory'}</h1>{err&&<p role="alert">{err}</p>}{!r?<p>Select a simulator and start an experiment to collect your first measurements.</p>:<><p>{s?.hypothesis||'Preparing experiment…'}</p><section className="metrics">{[['Run status',r.status],['Trials',rows.length+' / '+r.config.budget],['Execution',r.config.mode]].map(([a,b])=><div key={a}><small>{a}</small><strong>{b}</strong></div>)}</section><h2>Scientific evidence</h2><p>{s?.metrics?.status.replaceAll('_',' ')} · Relative prediction RMSE {s?.metrics?.relative_rmse==null?'pending':(100*s.metrics.relative_rmse).toFixed(2)+'%'}</p>{s?.metrics?.gravity_estimate_m_s2!=null&&<p>Estimated gravity <b>{s.metrics.gravity_estimate_m_s2.toFixed(3)} m/s²</b></p>}{s?.metrics?.cooling_rate_estimate_per_s!=null&&<p>Estimated cooling rate <b>{s.metrics.cooling_rate_estimate_per_s.toFixed(4)} s⁻¹</b></p>}{s?.metrics?.best_observed!=null&&<p>Best observed response <b>{s.metrics.best_observed.toPrecision(5)} {spec?.[5]}</b> at {s.metrics.best_input?.toPrecision(4)} {spec?.[1]}.</p>}{spec&&<Chart points={[...rows].sort((a,b)=>a.x-b.x).map(v=>[v.x,v.y])} label={spec[4]+' ('+spec[5]+') by '+spec[0]+' ('+spec[1]+')'}/>}
 {rows.length>0&&<Chart points={rows[rows.length-1].trajectory} label={'Latest trajectory · '+({pendulum:'angle (rad)',spring:'displacement (m)',cooling:'excess temperature (K)',projectile:'height (m)'}[r.config.simulator])+' versus time (s)'}/>}
 {rows.length>0&&<Playback key={r.id+rows.length} samples={rows[rows.length-1].trajectory} kind={r.config.simulator}/>}<details open><summary>Experimental observations</summary><table><thead><tr><th>Trial</th><th>{spec?.[0]} ({spec?.[1]})</th><th>{spec?.[4]} ({spec?.[5]})</th></tr></thead><tbody>{rows.map((v,i)=><tr key={i}><td>EXP{String(i+1).padStart(3,'0')}</td><td>{v.x.toFixed(4)}</td><td>{v.y.toFixed(4)}</td></tr>)}</tbody></table></details><details><summary>Agent activity</summary>{s?.events?.map((e,i)=><p key={i}><b>{e.role}</b> {e.summary}</p>)}</details><footer>{["Queued","Running"].includes(r.status)&&<button onClick={()=>api("/api/runs/"+r.id+"/cancel",{method:"POST"}).catch(e=>error(e.message))}>Cancel run</button>}<a href={'/api/runs/'+r.id+'/report'} download="report.md">Download report</a><a href={'/api/runs/'+r.id} download="run.json">Export JSON</a><button onClick={()=>window.print()}>Print</button></footer></>}</article>}</main></div></div>
}
createRoot(document.getElementById('root')!).render(<App/>)







