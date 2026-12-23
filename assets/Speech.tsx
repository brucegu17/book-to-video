import React from 'react';
import {AbsoluteFill, Composition, registerRoot, useCurrentFrame, interpolate} from 'remotion';
import plan from './plan.json';

const Caption=()=>{
 const f=useCurrentFrame();
 const cue=plan.cues.find(c=>c.start<=f && f<c.end);
 if(!cue)return <AbsoluteFill style={{background:'#FBFBF3'}}/>;
 const {text,key,offset,mark}=cue;
 const clamp={extrapolateLeft:'clamp',extrapolateRight:'clamp'} as const;
 const pen=interpolate(f-mark,[-2,3],[0,1],clamp);
 const pop=interpolate(f-mark,[-2,1,8],[0,1,0],clamp);
 const accent=cue.color;
 return <AbsoluteFill style={{background:'#FBFBF3',display:'flex',alignItems:'center',justifyContent:'center',fontFamily:'"PingFang SC","Noto Sans CJK SC",sans-serif',fontWeight:550,fontSize:54,lineHeight:1.36,color:'#162F3D',whiteSpace:'pre'}}>
 <div>{text.slice(0,offset)}<span style={{display:'inline-block',position:'relative',transform:'translateY('+(-2.4*pop)+'px)'}}><span style={{position:'absolute',bottom:4,left:0,width:(100*pen)+'%',height:25+pop*5,background:'#FFDF82',borderRadius:'5px 2px 6px 4px',transform:'rotate(-1deg)'}}/><span style={{position:'relative',fontWeight:700,color:pen>.1?accent:'#162F3D'}}>{key}</span></span>{text.slice(offset+key.length)}</div>
 </AbsoluteFill>
}
registerRoot(()=> <Composition id="Speech" component={Caption} width={1920} height={192} fps={30} durationInFrames={plan.frames}/>);
