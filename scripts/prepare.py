import json,re,unicodedata
from pathlib import Path
def require(x,msg):
    if not x: raise ValueError(msg)
def units(s): return sum(2 if unicodedata.east_asian_width(c) in 'FW' else 1 for c in s)
def cn(s): return len(re.findall(r'[\u3400-\u4dbf\u4e00-\u9fff]',s))
def short(s,n):
    require(isinstance(s,str) and s.strip() and units(s)<=2*n and not re.search(r'[\r\n\t*<>]',s),f'文本为空、格式有误或过长 (限{n}个全角) {s!r}')
def stamp(f):
    t=round(f*1000/30)
    return f'00:{t//60000:02}:{t//1000%60:02},{t%1000:03}'
def dump(p,obj): p.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
def moments_text(d):
    lines=d.get('moments',d['promotion'])
    tags=d.get('moments_tags',d['tags'])
    require(isinstance(lines,list) and len(lines)==2 and all(isinstance(x,str) and x.strip() for x in lines),'朋友圈正文需要两句')
    require(isinstance(tags,list) and tags and all(isinstance(x,str) and x.strip().lstrip('#') for x in tags),'请检查朋友圈关键词')
    if 'moments_tags' in d:
        require(3<=len(tags)<=5,'朋友圈关键词请选 3 至 5 个')
    return '\n\n'.join(x.strip() for x in lines)+'\n\n'+' '.join('#'+x.strip().lstrip('#') for x in tags)+'\n'

def plan(d,preview=False):
    short(d['book'],18)
    require(d['coverage'].strip() and d['author'].strip() and d['outline'],'缺来源或提纲')
    require(len(d['promotion'])==2 and d['tags'],'写两句推荐和标签')
    moments_text(d)
    pages=d['scenes']; require(2<=len(pages)<=24,'检查页数')
    targets=[]; weights=[]; gaps=[]
    for s in pages:
        short(s['question'],25); short(s['label'],10)
        require(s['basis'].strip() and s['lines'],'缺依据或讲解词')
        s['cues']=[]
        for j,text in enumerate(s['lines']):
            short(text,20)
            require('-->' not in text and not re.search(r'[\[\]{}#]',text),'SRT 只写朗读文字')
            q={'text':text}; targets.append(q); s['cues'].append(q)
            weights.append(max(5.5,cn(text)+sum(max(1,len(a)*.53) for a in re.findall('[0-9a-zA-Z]+',text))+.6*len(re.findall('[，。、？！：]',text))))
            gaps.append(7 if j==len(s['lines'])-1 else (4 if text[-1] in '。！？' else 1))
        require(1<=len(s['rows'])<=2,'每屏一至两行')
        def check_at(x):
            require(isinstance(x,(float,int)) and 1<=x<len(s['lines'])+1,f"检查 {s['label']} 序号 {x}")
        for row in s['rows']:
            require(len(row) in (2,3),'每行两到三个节点')
            prev=0
            for n,name,arrow,color in row:
                check_at(n); short(name,7);require(len(name)<=9 and n>prev and color in ('蓝','绿','橙','墨'),f'检查 {name} 的顺序、长度或颜色')
                require(prev or not arrow,'起点不需要箭头')
                if arrow.lstrip('?'): short(arrow.lstrip('?'),5 if len(row)==3 else 10)
                prev=n
        if s.get('back'):
            n,label=s['back'];check_at(n);short(label,14)
            require(len(s['rows'])==1 and len(s['rows'][0])==2 and n>s['rows'][0][1][0],'回流只用于一行两个框，且晚于第二个框')
        if s.get('note'):
            n,name=s['note']; check_at(n); short(name,18)
    count=cn(''.join(q['text'] for q in targets))
    require(660<=count<=700,f'共{count}汉字，需660至700')
    gaps[-1]=16
    scale=(5400-sum(gaps)-5)/sum(weights); pos=5.
    for q,w,g in zip(targets,weights,gaps):
        q['in']=round(pos);pos+=w*scale;q['out']=round(pos);pos+=g
        require(q['out']-q['in']>=24,'字幕切得太碎')
    for i,s in enumerate(pages):
        s['start']=s['cues'][0]['in'] if i else 0
        s['end']=pages[i+1]['cues'][0]['in'] if i+1<len(pages) else 5400
        for row in s['rows']:
            last=-100
            for n,*_ in row:
                q=s['cues'][int(n)-1]; f=q['in']+(n-int(n))*(q['out']-q['in'])
                require(f-last>=11 and s['end']-f>=22,'出场太密或太晚 '+s['question'])
                last=f
    frames=900 if preview else 5400
    return dict(book=d['book'],hanzi=count,total=len(pages),frames=frames,scenes=[s for s in pages if s['start']<frames])
def subtitles(t):
    qs=[(q['in'],min(q['out'],t['frames']),q['text']) for s in t['scenes'] for q in s['cues'] if q['in']<t['frames']]
    if t['frames']==900 and qs[-1][1]-qs[-1][0]<15: qs.pop()
    return '\n\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{x}' for i,(a,b,x) in enumerate(qs))+'\n'
def export(d,t,out):
    dump(out/'工程/timeline.json',t)
    (out/'字幕.srt').write_text(subtitles(t),encoding='utf-8')
    (out/'讲解词.txt').write_text('\n\n'.join(''.join(s['lines']) for s in d['scenes'])+'\n',encoding='utf-8')
    notes=['# 《'+d['book']+'》　'+d['author'],d['coverage'],'## 讲书大纲',*d['outline'],'## 板书与字幕','按 180 秒估时。配音后需按实际朗读复核时长。样片仅截取前 30 秒。']
    for i,s in enumerate(d['scenes']):
        notes.extend([f"### {i+1:02}　{s['question']}",s['basis']])
        events=[]
        for row in s['rows']:
            for j,(n,name,arrow,c) in enumerate(row):
                mark='⋯' if arrow.startswith('?') else '→'
                events.append((n,((row[j-1][1]+' '+arrow.lstrip('?')+mark) if j else '')+name))
        if s.get('back'):
            n,label=s['back'];row=s['rows'][0]
            events.append((n,row[1][1]+' '+label+' → '+row[0][1]))
        if s.get('note'): events.append(tuple(s['note']))
        notes.append('| 起点 | 讲解词 | 依次板书 |\n|---|---|---|\n'+'\n'.join(f"| {stamp(q['in'])} | {q['text']} | "+'、'.join(x for n,x in sorted(events) if int(n)==j+1)+' |' for j,q in enumerate(s['cues'])))
    (out/'分镜与依据.md').write_text('\n\n'.join(notes)+'\n',encoding='utf-8')
    (out/'视频号文案.txt').write_text('\n'.join(d['promotion'])+'\n\n'+' '.join('#'+x.lstrip('#') for x in d['tags'])+'\n',encoding='utf-8')
    (out/'朋友圈文案.txt').write_text(moments_text(d),encoding='utf-8')
