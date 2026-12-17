import re,struct,sys,shutil,json,tempfile,subprocess,hashlib
import csv,io,collections
from pathlib import Path
from struct import pack,unpack_from,pack_into
base=Path(__file__).resolve().parent
if len(sys.argv)!=2:sys.exit('Usage: py build.py "path to Evil Genius"')
game=Path(sys.argv[1]).resolve()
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
lang='LResource_en_UK'
def main():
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
   updates[k]=''.join(row for row in rows if not row.startswith('#')).encode('latin1')
   continue
  if k.endswith('.xml'):
   parts=re.split(r'(<!--.*?-->|<[^>]*>)',src,flags=re.S)
   for key,t in todo.items():
    i=2 if key=='intro' else int(key)
    if i%2 or not parts[i].strip() or re.search('[<>]',t):raise ValueError((k,i))
    parts[i]=parts[i].replace(parts[i].strip(),t)
   updates[k]=re.sub(r'<!--.*?-->','',''.join(parts),flags=re.S).encode()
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

 # Keep string table identifiers and includes, discarding developer comments.
 for k in updates:
  if k.endswith('.txt'):
   updates[k]=re.sub(rb'(?m)^[ \t]*#(?!include)[^\n]*\n',b'',updates[k])
 latin=''.join(chr(i) for i in range(33,127))+''.join(chr(i) for i in range(161,256) if i!=173)
 allchars=latin+allchars
 specs={}
 for k,v in read('Resource',lambda key:key.startswith('Interface/fnt/') and key.endswith('.fnt.TFont.bin')).items():
  p=36+unpack_from('<I',v,32)[0]
  _,size,_,h,style,spacing,n=unpack_from('<7I',v,p)
  if n==172:specs[k]=(size,h,style,spacing)
 if len(specs)!=25:raise ValueError('Unexpected font set')
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp)
  (root/'chars').write_text(allchars,'utf8')
  sizes=sorted({v[1] for v in specs.values()})
  subprocess.run(['pwsh.exe','-NoProfile','-File',str(base/'font.ps1'),tmp,','.join(map(str,sizes))],check=True)
  for h in sizes:
   chars=allchars[:len(latin)+len(front)] if h==46 else allchars
   cell=h+2
   W=1<<(cell*32-1).bit_length()
   cols=W//cell
   H=1<<(cell*((len(chars)+cols-1)//cols)-1).bit_length()
   if max(W,H)>2048:raise ValueError(h)
   alpha=(root/str(h)).read_bytes()[3::4]
   # Uncompressed bottom-up 32-bit TGA. All glyphs are rendered from Noto Sans JP.
   img=bytearray(pack('<BBB9xHHBB',0,0,2,W,H,32,8)+b'\xff\xff\xff\0'*(W*H))
   rec={}
   for i,c in enumerate(chars):
    x=i%cols*cell+1
    y=i//cols*cell+1
    rows=[]
    for dy in range(h):
     start=(i//32*cell+dy+1)*cell*32+i%32*cell+1
     row=alpha[start:start+h]
     if c=='_' and dy==h-2:row=b'\xff'*(h//2)+bytes(h-h//2)
     rows.append(row)
     dst=21+4*((H-y-1-dy)*W+x)
     img[dst:dst+4*h:4]=row
    ink=[j for j,col in enumerate(zip(*rows)) if any(col)]
    if not ink:raise ValueError((h,c))
    l,r=(max(0,min(ink)-1),min(h,max(ink)+2)) if ord(c)<256 else (0,h)
    rec[ord(c)]=(0,(x+l)/W,(y+h)/H,(x+r)/W,y/H)
   rec[32]=(0,0,1,max(2,h//4)/W,1-1/H)
   for k,(size,height,style,spacing) in specs.items():
    if height!=h:continue
    glyph=dict(rec)
    if h<=25 and 'FrontEnd' not in k:
     for c,slot in alias.items():glyph[slot]=rec[ord(c)]
    records=sorted(glyph.items())
    name=b'EG Japanese Bitmap'
    header=pack('<4sIQI12sI',b'CRES',1,0,0,b'EVRH100003\r\n',len(name))+name+pack('<6I',1,size,W,h,style,spacing)
    count=pack('<I',len(records))
    updates[k]=header+count+b''.join(pack('<II',c,i) for i,(c,_) in enumerate(records))+count+b''.join(pack('<II4f',c,*uv) for c,uv in records)
    updates[k.split('.fnt.')[0]+'.tga']=bytes(img)
 import zipfile
 out=base/'docs'/'Evil-Genius-JP-3.zip'
 out.parent.mkdir(exist_ok=True)
 with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for k,v in sorted(updates.items()):
   if (game/'DynamicResources'/k).exists():raise ValueError('File collision: '+k)
   z.writestr('DynamicResources/'+k,v)
  z.write(base/'OFL.txt','EvilGeniusJP/OFL.txt')
  z.write(base/'README.txt','EvilGeniusJP/README.txt')
  z.writestr('EvilGeniusJP/files.txt','\r\n'.join('DynamicResources/'+k for k in sorted(updates)))
 with zipfile.ZipFile(out) as z:assert not z.testzip()
 (out.parent/'SHA256SUMS.txt').write_text(hashlib.sha256(out.read_bytes()).hexdigest()+'  '+out.name+'\n','ascii')
 print('Verified',len(updates),out.stat().st_size)
if __name__=='__main__':main()
