import React,{useEffect,useState} from 'react'
export function Playback({samples,kind}:{samples:number[][],kind:string}){
 const [index,seek]=useState(0),[playing,play]=useState(false),[speed,rate]=useState(1)
 useEffect(()=>{if(!playing)return;const tick=setInterval(()=>seek(i=>(i+1)%samples.length),Math.max(16,(samples[1][0]-samples[0][0])*1000/speed));return()=>clearInterval(tick)},[playing,speed,samples.length,samples[1][0]])
 const [t,y,v]=samples[index%samples.length]
 const x=120+80*Math.sin(y),h=18+80*Math.cos(y)
 const relative=y/Math.max(...samples.map(p=>Math.abs(p[1])),1e-9)
 return <details><summary>Trajectory playback</summary><svg viewBox="0 0 240 125" aria-label={kind+' simulation frame'}>{kind==='pendulum'?<><line x1="120" y1="18" x2={x} y2={h} stroke="currentColor"/><circle cx="120" cy="18" r="3"/><circle cx={x} cy={h} r="8" fill="#167b68"/></>:kind==='spring'?<><polyline fill="none" stroke="currentColor" points={Array.from({length:14},(_,i)=>[10+i*(110+relative*40)/13,60+(i%2?6:-6)].join(',')).join(' ')}/><rect x={120+relative*40} y="51" width="18" height="18" fill="#167b68"/></>:kind==='projectile'?<><line x1="40" x2="200" y1="108" y2="108" stroke="currentColor"/><circle cx="120" cy={100-80*relative} r="8" fill="#167b68"/></>:<rect x="96" y={110-90*relative} width="48" height={90*relative} fill="#b76140"/>}</svg>
 <p>Time {t.toFixed(3)} s · {({pendulum:'Angle (rad)',spring:'Displacement (m)',cooling:'Excess temperature (K)',projectile:'Height (m)'}[kind])} {y.toPrecision(4)} {v!==undefined&&' · '+(kind==='pendulum'?'Angular velocity (rad/s)':'Velocity (m/s)')+' '+v.toPrecision(3)}</p>
 <input type="range" aria-label="Playback position" min="0" max={samples.length-1} value={index} onChange={e=>seek(+e.target.value)}/><button onClick={()=>play(!playing)}>{playing?'Pause':'Play'}</button> <button onClick={()=>{play(false);seek(0)}}>Reset</button><label>Playback speed<select value={speed} onChange={e=>rate(+e.target.value)}>{[.5,1,2,4].map(n=><option value={n} key={n}>{n}×</option>)}</select></label></details>
}
