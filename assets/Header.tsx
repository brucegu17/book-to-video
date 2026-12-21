import React from "react";
import {AbsoluteFill,Composition,registerRoot,useCurrentFrame} from "remotion";
import data from "./timeline.json";

function Page(){
 const i=useCurrentFrame(), s=data.scenes[i], blue="#255bb3";
 const num=(v:number)=>String(v).padStart(2,"0");
 return <AbsoluteFill style={{background:"#fbfbf3",color:"#133441",padding:"25px 90px 0",fontFamily:'"PingFang SC","Microsoft YaHei","Noto Sans CJK SC",sans-serif',fontWeight:600}}>
  <div style={{display:"flex",alignItems:"center",height:46,fontSize:32}}>
   <svg width="50" height="44" viewBox="0 0 50 44" fill="none" stroke={blue} strokeWidth={2.5} strokeLinejoin="round">
    <path d="M25 11 Q15 4 4 7 V35 Q15 32 25 39 Q35 32 46 35 V7 Q35 4 25 11 V39 M10 15 l9 2 M10 22 l9 2 M31 17 l9 -2 M31 24 l9 -2"/>
   </svg><span style={{marginLeft:16}}>{data.book}</span>
   <span style={{borderLeft:"2px solid #b5cfc6",paddingLeft:34,marginLeft:34,color:blue,fontSize:30}}>{s.label}</span>
   <span style={{marginLeft:"auto",fontSize:27,color:"#47626a"}}>三分钟讲书　<b style={{color:blue}}>{num(i+1)}</b> / {num(data.total)}</span>
  </div>
  <div style={{display:"flex",gap:7,marginTop:21}}>{Array.from({length:data.total},(_,j)=><div key={j} style={{height:5,flex:1,background:j<i?"#7e9fc7":j===i?blue:"#d3ded7"}}/>)}</div>
  <div style={{fontSize:62,fontWeight:700,marginTop:20,lineHeight:"82px"}}>{s.question}</div>
 </AbsoluteFill>
}
const Project=()=> <Composition id="Header" component={Page} durationInFrames={data.scenes.length} width={1920} height={218} fps={30}/>;
registerRoot(Project);
