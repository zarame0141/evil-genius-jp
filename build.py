import re,struct,sys,shutil,json,tempfile,subprocess,hashlib
import csv,io,collections
from pathlib import Path
from struct import pack,unpack_from,pack_into
base=Path(__file__).resolve().parent
if __name__=='__main__' and len(sys.argv)!=2:
 sys.exit('Usage: py build.py "path to Evil Genius"')
game=Path(sys.argv[1] if len(sys.argv)>1 else '.').resolve()
target=base.parent/'Evil Genius JP 2'
def table(b):
 if b[:4]!=b'KCAP': raise ValueError('Not KCAP')
 i=unpack_from('<I',b,8)[0]
 count=unpack_from('<I',b,i)[0]
 i+=4
 for _ in range(count):
  j=b.index(0,i)
  n,o=unpack_from('<II',b,j+1)
  yield b[i+2:j].decode(),j+1,o,n
  i=j+21
 if i!=len(b):raise ValueError('Index')
def read(name,select):
 b=(game/'ResourcePAK'/(name+'.erb')).read_bytes()
 return {k:b[o:o+n] for k,j,o,n in table(b) if select(k)}
def write(name,changes):
 path=target/'ResourcePAK'/(name+'.erb')
 b=path.read_bytes()
 pos=unpack_from('<I',b,8)[0]
 idx=bytearray(b[pos:])
 with path.open('r+b') as f:
  f.seek(pos)
  for k,j,o,n in table(b):
   if k in changes:
    data=changes[k]
    pack_into('<II',idx,j-pos,len(data),f.tell())
    f.write(data)
  end=f.tell()
  f.write(idx)
  f.seek(8)
  f.write(pack('<I',end))
 del b
 b=path.read_bytes()
 found={k:b[o:o+n] for k,j,o,n in table(b) if k in changes}
 if found!=changes:raise ValueError('Verification failed')
lang='LResource_en_UK'
def main():
 if target.exists():sys.exit('Output already exists: '+str(target))
 if game==target or game in target.parents or game in base.parents:sys.exit('Extract the patch outside the game directory.')
 if not (game/'EvilGeniusLauncher.exe').is_file():sys.exit('Game not found: '+str(game))
 tr=json.loads((base/'ja.json').read_text('utf8'))
 # The glossary index is drawn by a legacy single-byte list widget.
 glyphs=sorted(set(c for t in tr['Glossary.csv']['text'].values() for c in t if ord(c)>127))
 slots=[x for x in range(161,256) if x not in (173,199,209,223,231,233,241)]
 if len(glyphs)>len(slots):raise ValueError('Glossary alphabet too large')
 alias=dict(zip(glyphs,slots))
 texts=read(lang,lambda k:k in tr)
 updates={}
 letters=set()
 for k,entries in tr.items():
  src=texts[k].decode('utf8')
  if hashlib.sha256(texts[k]).hexdigest()!=entries['hash']:raise ValueError(k)
  todo=entries['text'].copy()
  letters.update(c for t in todo.values() for c in t if ord(c)>255)
  if k.endswith('.csv'):
   rows=src.splitlines(keepends=True)
   for i,row in enumerate(rows):
    if not any(f'{i}.{j}' in todo for j in (1,2)):continue
    cells=next(csv.reader([row]))
    for j in (1,2):
     if f'{i}.{j}' in todo:
      cells[j]=''.join(chr(alias.get(c,ord(c))) for c in todo.pop(f'{i}.{j}'))
    buf=io.StringIO()
    csv.writer(buf).writerow(cells)
    rows[i]=buf.getvalue()
   if todo:raise ValueError(k)
   updates[k]=''.join(rows).encode('latin1')
   continue
  if k.endswith('.xml'):
   parts=re.split(r'(<!--.*?-->|<[^>]*>)',src,flags=re.S)
   for key,t in todo.items():
    i=2 if key=='intro' else int(key)
    if i%2 or not parts[i].strip() or re.search('[<>]',t):raise ValueError((k,i))
    parts[i]=parts[i].replace(parts[i].strip(),t)
   updates[k]=''.join(parts).encode()
   continue
  seen=collections.Counter()
  def sub(m):
   key=m[1].strip()
   seen[key]+=1
   if seen[key]>1:key+='@'+str(seen[key])
   if key not in todo:return m[0]
   t=todo.pop(key)
   tokens=r'%[-.0-9]*[a-zA-Z]|\{[^}]+\}|<[^>]+>'
   if re.findall(tokens,t)!=re.findall(tokens,m[3]):raise ValueError(key)
   letters.update(c for c in t if ord(c)>255)
   return m[1]+m[2]+t.replace('\n','\r\n')+m[4]
  updates[k]=re.sub(r'([^\r\n]+)(\r\n<BEGIN>\r\n)(.*?)(\r\n<END>)',sub,src,flags=re.S).encode()
  if todo:raise ValueError(todo.keys())
 front=set(c for k in ('Strings_GUI.txt','Strings.txt','credits.xml') for t in tr[k]['text'].values() for c in t if ord(c)>255)
 allchars=''.join(sorted(front))+''.join(sorted(letters-front))
 fonts=read('Resource',lambda k:k.startswith('Interface/fnt/'))
 changes={}
 specs={}
 for k,v in fonts.items():
  if not k.endswith('.fnt.TFont.bin'):continue
  p=36+unpack_from('<I',v,32)[0]
  h=unpack_from('<I',v,p+12)[0]
  n=unpack_from('<I',v,p+24)[0]
  if n==172:specs[k]=(p,h,n)
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp)
  (root/'chars').write_text(allchars,'utf8')
  subprocess.run(['pwsh.exe','-NoProfile','-File',str(base/'font.ps1'),tmp,','.join(sorted({str(h) for p,h,n in specs.values()}))],check=True)
  for k,(p,h,n) in specs.items():
   chars=allchars[:len(front)] if h==46 else allchars
   t=k.split('.fnt.')[0]+'.tga'
   img=fonts[t]
   w,y=unpack_from('<HH',img,12)
   cell=h+2
   W=max(w,1<<(cell*32-1).bit_length())
   cols=W//cell
   H=1<<(y+cell*((len(chars)+cols-1)//cols)-1).bit_length()
   if max(W,H)>2048:raise ValueError(k)
   a=bytearray(img[:18])
   pack_into('<HH',a,12,W,H)
   raw=(root/str(h)).read_bytes()
   alpha=raw[3::4]
   for i in range(len(chars)):
    x=i%32*cell
    z=i//32*cell
    if not any(any(alpha[r*cell*32+x:r*cell*32+x+cell]) for r in range(z,z+cell)):raise ValueError((chars[i],h))
   blank=b'\xff\xff\xff\0'
   a+=blank*(W*(H-y))
   for i in range(len(chars)):
    for dy in range(cell):
     src=(i//32*cell+dy)*cell*32+i%32*cell
     dst=21+4*((H-y-1-i//cols*cell-dy)*W+i%cols*cell)
     a[dst:dst+cell*4:4]=alpha[src:src+cell]
   for i in range(18,len(img),4*w):a+=img[i:i+4*w]+blank*(W-w)
   if len(a)!=18+4*W*H:raise ValueError(k)
   changes[t]=a
   v=fonts[k]
   header=bytearray(v[:p+24])
   pack_into('<I',header,p+8,W)
   records=[]
   for i in range(n):
    c,b,l,d,r,u=unpack_from('<II4f',v,len(v)-24*(n-i))
    records.append((c,b,l*w/W,d*y/H,r*w/W,u*y/H))
   for i,c in enumerate(chars):
    x=i%cols*cell+1
    z=y+i//cols*cell+1
    records.append((ord(c),0,x/W,(z+h)/H,(x+h)/W,z/H))
   if h<=25 and 'FrontEnd' not in k:
    atlas={r[0]:r for r in records}
    for c,slot in alias.items():atlas[slot]=(slot,)+atlas[ord(c)][1:]
    records=list(atlas.values())
   records.sort()
   count=pack('<I',len(records))
   changes[k]=header+count+b''.join(pack('<II',r[0],i) for i,r in enumerate(records))+count+b''.join(pack('<II4f',*r) for r in records)
 print(len(allchars),'glyphs',len(specs),'fonts',len(updates),'tables')
 target.mkdir()
 for d in ['DynamicResources','ReleaseExe','ResourcePAK','lresource']:shutil.copytree(game/d,target/d)
 shutil.copy2(game/'EvilGeniusLauncher.exe',target)
 for name in ('Current.opt','PresentParameters.ini'):
  cfg=target/'DynamicResources'/'Config'/name
  if cfg.exists():
   cfg.write_bytes(cfg.read_bytes().replace(b'Fullscreen=true',b'Fullscreen=false').replace(b'Windowed=0',b'Windowed=1'))
 write('Resource',changes)
 write(lang,updates)
 print('Verified:',target)
if __name__=='__main__':main()

