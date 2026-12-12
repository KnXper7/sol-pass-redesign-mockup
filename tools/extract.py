import sys, json, re
from html.parser import HTMLParser
VOID={'img','br','hr','meta','link','input','area','col','source','wbr'}
class P(HTMLParser):
    def __init__(s):
        super().__init__(convert_charrefs=True)
        s.depth=0; s.inc=None; s.stack=[]; s.out=[]; s.a=None; s.hd=None; s.cell=None
    def handle_starttag(s,t,at):
        at=dict(at)
        if t in VOID:
            if t=='img' and s.a is not None and not s.a['icon']: s.a['icon']=at.get('src','')
            if t=='br':
                if s.a is not None: s.a['buf'].append(('br',''))
                if s.hd is not None: s.hd['t']+=' '
            return
        s.stack.append((t,at.get('class','')))
        if s.inc is None and at.get('id')=='content': s.inc=len(s.stack)
        if s.inc is None: return
        if t in('th','h1','h2','h3','h4','h5','strong','b') and s.a is None and s.hd is None:
            s.hd={'tag':t,'t':'','lvl':len(s.stack)}
        if t in('td','li') : s.cell={'t':''}
        if t=='a':
            s.a={'href':at.get('href') or '','icon':'','buf':[],'lvl':len(s.stack),'cell':(s.cell or {}).get('t','')}
    def handle_endtag(s,t):
        if t in VOID: return
        # pop to matching
        for i in range(len(s.stack)-1,-1,-1):
            if s.stack[i][0]==t:
                lvl=i+1
                if s.a is not None and t=='a':
                    s.finish_a()
                if s.hd is not None and s.hd['lvl']==lvl:
                    txt=re.sub(r'\s+',' ',s.hd['t']).strip()
                    if txt and len(txt)<140: s.out.append({'k':'h','tag':s.hd['tag'],'t':txt})
                    s.hd=None
                if s.inc is not None and lvl==s.inc: s.inc=-1
                del s.stack[i:]
                return
    def finish_a(s):
        a=s.a; s.a=None
        title=[];typ=[];note=[]
        for cls,txt in a['buf']:
            if cls=='br': title.append(' '); continue
            if 'update' in cls: note.append(txt)
            elif cls=='span': typ.append(txt)
            else: title.append(txt)
        f=lambda x: re.sub(r'\s+',' ',''.join(x)).strip()
        s.out.append({'k':'a','href':a['href'],'t':f(title),'type':f(typ),'note':f(note),'icon':a['icon'],'ctx':re.sub(r'\s+',' ',a['cell']).strip()[-80:]})
    def handle_data(s,d):
        if s.inc is None or s.inc==-1: return
        if s.cell is not None: s.cell['t']+=d
        if s.a is not None:
            # innermost span inside the a?
            cls=''
            for t,c in reversed(s.stack[s.a['lvl']:]):
                if t=='span': cls='update' if 'update' in c else 'span'; break
            s.a['buf'].append((cls,d))
        elif s.hd is not None: s.hd['t']+=d
    
res={}
for f in sys.argv[1:]:
    p=P(); p.feed(open(f,encoding='utf-8',errors='replace').read()); res[f.split('/')[-1]]=p.out
json.dump(res,sys.stdout,indent=0)
