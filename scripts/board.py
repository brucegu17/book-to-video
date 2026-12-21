from html import escape
import json
from pathlib import Path

COLORS={"蓝":("#285ab0","#ecf3ff"),"绿":("#007659","#e4f5ef"),"橙":("#ac480c","#fff0df"),"墨":("#294852","#edf3f1")}

def make_board(timeline, dest):
    length=timeline['frames']/30
    items=[]; js=['gsap.registerPlugin(DrawSVGPlugin);const tl=gsap.timeline({paused:true});']
    def show(tag,t,draw=False):
        if t>=length: return
        key='b'+str(len(items))
        tag=tag.replace(' ',f' id="{key}" opacity="0" ',1)
        items.append(tag)
        args=("{opacity:0,drawSVG:'0%'},{opacity:1,drawSVG:'100%',duration:0.34,ease:'power1.inOut'}"
              if draw else "{opacity:0,y:9},{opacity:1,y:0,duration:0.27,ease:'power2.out'}")
        js.append(f"tl.fromTo('#{key}',{args},{t:.4f});")
    def path(d,col,w,t):
        show(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}"/>',t,True)
    def txt(x,y,string,color,size,t,hand=False):
        cls='hand' if hand else 'print'
        show(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" class="{cls}">{escape(string)}</text>',t)
    for k,s in enumerate(timeline['scenes']):
        items.append(f'<g id="p{k}" style="visibility:hidden">')
        js.append(f"tl.set('#p{k}',{{visibility:'visible'}},{s['start']/30});")
        if s['end']<timeline['frames']:
            js.append(f"tl.set('#p{k}',{{visibility:'hidden'}},{s['end']/30});")
        def at(n):
            i=int(n)-1
            cue=s['cues'][i]
            return (cue['in']+(n-int(n))*(cue['out']-cue['in']))/30
        for row,y in zip(s['rows'],[252] if len(s['rows'])==1 else [150,384]):
            xs=[481,1439] if len(row)==2 else [326,960,1594]
            w=426 if len(row)==2 else 374
            for j,(n,name,label,c) in enumerate(row):
                t=at(n); x=xs[j]; col,bg=COLORS[c]
                if j:
                    a=xs[j-1]+w//2+17; b=x-w//2-18
                    if label.startswith('?'):
                        label=label[1:]
                        show(f'<path d="M{a} {y} H{b}" fill="none" stroke="{col}" stroke-width="5" stroke-dasharray="11 15"/>',t)
                    else:
                        path(f'M{a} {y} H{b}',col,5,t)
                        path(f'M{b-19} {y-13} L{b} {y} l-19 13',col,5,t+.21)
                    if label: txt((a+b)//2,y-24,label,col,39,t+.05,True)
                    t+=.31
                show(f'<rect x="{x-w//2}" y="{y-61}" width="{w}" height="122" rx="16" fill="{bg}" stroke="{col}" stroke-width="4"/>',t)
                txt(x,y+18,name,col,52 if len(name)<=6 else 44,t+.09)
        if s.get('back'):
            n,label=s['back']; t=at(n)
            path('M1439 330 V410 Q1439 432 1417 432 H503 Q481 432 481 410 V330','#007659',5,t)
            path('M467 350 L481 330 L495 350','#007659',5,t+.29)
            txt(960,408,label,'#007659',42,t+.1,True)
        if s.get('note'):
            n,text=s['note']; t=at(n); w=len(text)*27+12
            path(f'M{960-w} 584 Q975 575 {960+w} 581','#f9e7a4',23,t+.09)
            txt(960,580,text,'#153541',54,t)
        items.append('</g>')
    js.append(f'tl.to({{}},{{duration:0.02}},{length-.02});window.__timelines={{board:tl}};')
    html="""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><script src="./gsap.min.js"></script>
<script src="./DrawSVGPlugin.min.js"></script><style>
@font-face{font-family:"PingFang SC";src:local("PingFangSC-Semibold"),local("PingFang SC");font-weight:600}
@font-face{font-family:"Noto Sans CJK SC";src:local("Noto Sans CJK SC");font-weight:600}
@font-face{font-family:"Microsoft YaHei";src:local("Microsoft YaHei");font-weight:600}
@font-face{font-family:"Kaiti SC";src:local("Kaiti SC");font-weight:700}
@font-face{font-family:Hand;src:local("HannotateSC-W7"),local("Hannotate SC Bold");font-weight:700}
*{margin:0;box-sizing:border-box}
body,html,#board{width:1920px;height:670px;overflow:hidden;background:#fbfbf3}
#board{position:relative}
#board:before{content:"";position:absolute;inset:14px 86px 18px;background:radial-gradient(circle,#d4ded8 1.5px,transparent 2px) 0 0/26px 26px}
svg{position:absolute;inset:0;stroke-linejoin:round;stroke-linecap:round;text-anchor:middle;font-family:"PingFang SC","Microsoft YaHei","Noto Sans CJK SC",sans-serif;font-weight:600}
.hand{font-family:Hand,"Kaiti SC","PingFang SC","Microsoft YaHei",sans-serif;font-weight:700}
</style></head><body>"""
    html+=f'<div id="board" data-composition-id="board" data-start="0" data-duration="{length}" data-width="1920" data-height="670" data-fps="30"><svg width="1920" height="670" viewBox="0 0 1920 670"><path d="M90 668 H1830" stroke="#c4d1ca" stroke-width="3"/>'
    (dest/'index.html').write_text(html+''.join(items)+'</svg></div><script>'+''.join(js)+'</script></body></html>',encoding='utf-8')
    (dest/'hyperframes.json').write_text(json.dumps({"paths":{"blocks":"compositions","components":"compositions/components","assets":"assets"}}),encoding='utf-8')
