import React,{useEffect,useState} from 'react'
export const pages=['Overview','New experiment','Laboratory','History','Reports','Benchmarks','Agents','Simulators','System']
export function route(){const p=decodeURI(location.hash.slice(1));return pages.includes(p)?p:'Overview'}
type Item={id:string,created:string,status:string,config:{simulator:string,mode:string,strategy:string}}
export function RunList({items,onOpen}:{items:Item[],onOpen:(id:string)=>void}){
 return <div className="list">{items.length===0&&<p>No matching experiments.</p>}{items.map(r=><button key={r.id} onClick={()=>onOpen(r.id)}><span className="stamp">{r.config.simulator.slice(0,2)}</span><span><b>{r.config.simulator}</b><small>{r.created} UTC</small></span><span className="mode">{r.config.mode}</span><span className="status">{r.status}</span><span aria-hidden="true">↗</span></button>)}</div>
}
export function History({items,onOpen}:{items:Item[],onOpen:(id:string)=>void}){
 const [search,filter]=useState('')
 return <article><h1>Experiment history</h1><label>Search experiments<input type="search" placeholder="Simulator, date, mode or run ID" value={search} onChange={e=>filter(e.target.value)}/></label><RunList items={items.filter(r=>[r.config.simulator,r.config.mode,r.created,r.id,r.status].some(s=>s.toLowerCase().includes(search.toLowerCase())))} onOpen={onOpen}/></article>
}
export function Reports({items}:{items:Item[]}){
 const complete=items.filter(r=>r.status==='Completed'),[selected,choose]=useState(''),key=selected||complete[0]?.id,[doc,set]=useState('')
 useEffect(()=>{let active=true;set('');if(key)fetch('/api/runs/'+key+'/report').then(r=>{if(!r.ok)throw Error();return r.text()}).then(s=>{if(active)set(s)}).catch(()=>{if(active)set('Report unavailable.')});return()=>{active=false}},[key])
 return <article><h1>Scientific reports</h1>{key?<><label>Completed experiment<select value={key} onChange={e=>choose(e.target.value)}>{complete.map(r=><option key={r.id} value={r.id}>{r.created} UTC · {r.config.simulator} · {r.config.mode} · {r.id.slice(0,6)}</option>)}</select></label><div className="actions"><a href={'/api/runs/'+key+'/report'} download="report.md">Export Markdown ↓</a><button onClick={()=>window.print()}>Print report</button></div><section className="paper">{doc.split('\n').filter(Boolean).map((l,i)=>l.startsWith('## ')?<h2 key={i}>{l.slice(3)}</h2>:l.startsWith('# ')?<h3 key={i}>{l.slice(2)}</h3>:l.startsWith('|')?<code key={i}>{l}</code>:<p key={i}>{l}</p>)}</section></>:<p>Complete an experiment to generate a scientific report.</p>}</article>
}
export function Trace({samples}:{samples:number[][]}){
 if(!samples.length)return null
 const ys=samples.map(p=>p[1]),min=Math.min(...ys),span=Math.max(...ys)-min||1
 const path=samples.map((p,i)=>(i?'L':'M')+(14+372*i/(samples.length-1)).toFixed(2)+' '+(94-72*(p[1]-min)/span).toFixed(2)).join(' ')
 return <svg className="trace" viewBox="0 0 400 110" role="img" aria-label="Latest simulated trajectory over time"><defs><pattern id="grid" width="20" height="20" patternUnits="userSpaceOnUse"><path d="M20 0H0V20" fill="none" stroke="#385a59" strokeWidth=".7"/></pattern></defs><rect width="400" height="110" fill="url(#grid)"/><path d={path} stroke="#97e9cb" strokeWidth="2.5" fill="none"/></svg>
}
