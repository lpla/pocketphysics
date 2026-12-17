"""Recompile full zlib translation units with local cache and loop variants."""
from pathlib import Path
import concurrent.futures, itertools, json, subprocess, tempfile
from verify_recovered_objects import object_identity, identity_hash
from compare_functions import functions
src=Path('/zlib/deflate.c').read_text()
obj=Path('/target.o')
ref=object_identity(obj)
goal=functions(obj)['longest_match'][2]
a=src.index('    unsigned chain_length =')
b=src.index('    /* The code is optimized',a)
c=src.index('        if (match[best_len]   != scan_end',b)
e=src.index('      continue;',c)+len('      continue;')
checked=src[c:e]
def probe(item):
 name,source,flags=item
 with tempfile.TemporaryDirectory() as work:
  path=Path(work)/'deflate.c'
  path.write_text(source)
  out=Path(work)/'deflate.o'
  proc=subprocess.run(['/sdk/devkitPro/devkitARM/bin/arm-eabi-gcc','-Os','-DNO_vsnprintf','-DZ_BUFSIZE=4096','-DMAXSEG_64K','-I/zlib',*flags,'-c',str(path),'-o',str(out)],capture_output=True)
  if proc.returncode:return dict(name=name,error=proc.stderr.decode()[-150:])
  data=functions(out)['longest_match'][2]
  identity=object_identity(out)
  if identity==ref:
   Path('/runout/exact.c').write_text(source)
  return dict(name=name,size=len(data),differences=sum(a!=b for a,b in zip(data,goal))+abs(len(data)-len(goal)),match=identity==ref,identity=identity_hash(identity))
def cases():
 yield ('unchanged',src,[])
 for widths in itertools.product(('Byte','int'),repeat=2):
  body=src[a:b].replace('register Byte scan_end1','register '+widths[0]+' scan_end1').replace('register Byte scan_end ','register '+widths[1]+' scan_end ')
  for opt in range(8):
   tail=src[e:]
   checks=checked
   if opt&1:checks=checks.replace('*++match','match[1]');tail=tail.replace('scan += 2, match++;','scan += 2, match += 2;',1)
   if opt&2:checks=checks.replace('match[best_len-1]','(match + best_len)[-1]')
   if opt&4:tail=tail.replace('scan_end1  = scan[best_len-1];\n            scan_end   = scan[best_len];','scan_end   = scan[best_len];\n            scan_end1  = scan[best_len-1];',1)
   for qualifier in ('','unsigned','signed','short','long'):
    block=body
    if qualifier: block=block.replace('unsigned chain_length',qualifier+' chain_length',1)
    variant=src[:a]+block+src[b:c]+checks+tail
    yield ('-'.join(widths)+f'-{opt}-'+qualifier,variant,[])
 for shift in range(3):
  for mask in range(64):
   body=src[a:b]
   for i,typ in enumerate(['int best_len','int nice_match','unsigned chain_length','IPos limit','register Byte scan_end1','register Byte scan_end ']):
    if mask & (1<<i): body=body.replace(typ,('unsigned' if i in (0,1,4,5) else 'int')+' '+typ.split()[-1]+(' ' if i==5 else ''))
   if shift==1:body=body.replace('    Posf *prev = s->prev;\n    uInt wmask = s->w_mask;', '    uInt wmask = s->w_mask;\n    Posf *prev = s->prev;')
   if shift==2:body=body.replace('register Bytef *strend = s->window + s->strstart + MAX_MATCH;', 'register Bytef *strend = scan + MAX_MATCH;')
   yield (f'types-{shift}-{mask}',src[:a]+body+src[b:],[])
with concurrent.futures.ThreadPoolExecutor(4) as pool, open('/runout/records.jsonl','w') as stream:
 for row in pool.map(probe,cases()):
  print(json.dumps(row),file=stream,flush=True)
