import React,{useState} from 'react'
export function Bench(){
 const [seed,change]=useState(42),[result,set]=useState(''),[busy,wait]=useState(false)
 async function compare(){wait(true);try{const r=await fetch('/api/comparison',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({seed})});if(!r.ok)throw Error(String(r.status));set(await r.text())}catch(e){set(String(e))}finally{wait(false)}}
 return <details open><summary>Benchmark comparison</summary><p>Compare adaptive, Sobol and random designs on the pendulum using the same seed, 1% noise and an eight-trial budget.</p><label>Seed<input type="number" min="0" max="1000000" value={seed} onChange={e=>change(+e.target.value)}/></label><button disabled={busy} onClick={compare}>{busy?'Comparing…':'Compare designs'}</button>{result&&<><pre style={{overflow:'auto'}}>{result}</pre><a download='comparison.csv' href={'data:text/csv;charset=utf-8,'+encodeURIComponent(result)}>Export CSV</a></>}</details>
}
export function External(){
 const [message,set]=useState(''),[kind,choose]=useState(''),[busy,wait]=useState(false)
 const [strategy,design]=useState('bayesian'),[budget,limit]=useState(4),[seed,reseed]=useState(42),[series,store]=useState<{history:{trial:number,observations:Record<string,number>}[],objective:string}|null>(null)
 async function runSeries(){wait(true);try{const r=await fetch('/api/benchmark-series',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({kind,strategy,budget,seed})});if(!r.ok)throw Error(String(r.status));store(await r.json());set('Completed')}catch(e){set(String(e))}finally{wait(false)}}
 const [domain,bounds]=useState<Record<string,number[]>>({}),[point,change]=useState<Record<string,number>>({})
 async function request(k:string,measure=false){
   store(null);wait(true)
   try{
     const r=await fetch('/api/external/'+k,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(measure?{point}:{})})
     const result=await r.json()
     if(!r.ok)throw Error(result.detail||String(r.status))
     choose(k);bounds(result.domain)
     if(!measure)change(Object.fromEntries(Object.entries(result.domain as Record<string,number[]>).map(([key,[lo,hi]])=>[key,(lo+hi)/2])))
     set(measure?Object.entries(result.observations).map(([key,v])=>key+' = '+v).join(' · '):k+' '+result.version)
   }catch(e){choose('');bounds({});set(String(e))}finally{wait(false)}
 }
 return <details open><summary>External benchmarks</summary><button disabled={busy} onClick={()=>request('summit')}>Inspect Summit</button> <button disabled={busy} onClick={()=>request('olympus')}>Inspect Olympus</button>{kind&&<form onSubmit={e=>{e.preventDefault();request(kind,true)}}>{Object.entries(domain).map(([key,[lo,hi]])=><label key={key}>{key}<input required type="number" step="any" value={point[key]} min={lo} max={hi} onChange={e=>change({...point,[key]:+e.target.value})}/></label>)}<button disabled={busy}>Evaluate benchmark</button></form>}{kind&&<form onSubmit={e=>{e.preventDefault();runSeries()}}><label>Sequential design<select value={strategy} onChange={e=>design(e.target.value)}>{['bayesian','sobol','random'].map(k=><option key={k}>{k}</option>)}</select></label><label>Trial budget<input type="number" required min="1" max="24" value={budget} onChange={e=>limit(+e.target.value)}/></label><label>Seed<input type="number" required min="0" max="1000000" value={seed} onChange={e=>reseed(+e.target.value)}/></label><button disabled={busy}>Run design</button></form>}{series&&<><table><thead><tr><th>Trial</th><th>{series.objective}</th></tr></thead><tbody>{series.history.map(r=><tr key={r.trial}><td>{r.trial}</td><td>{r.observations[series.objective].toPrecision(5)}</td></tr>)}</tbody></table><a href={'data:application/json;charset=utf-8,'+encodeURIComponent(JSON.stringify(series,null,2))} download="benchmark.json">Export benchmark</a></>}<p aria-live="polite">{busy?'Running benchmark worker…':message}</p></details>
}


