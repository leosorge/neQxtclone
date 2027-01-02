"""Audit ELF32/RISC-V segment permissions and allocation (no toolchain deps)."""
import struct,sys,json
from pathlib import Path
p=Path(sys.argv[1]);b=p.read_bytes()
assert b[:6]==b'\x7fELF\x01\x01', "ELF32 little-endian required"
e=struct.unpack_from('<16sHHIIIIIHHHHHH',b)
assert e[2]==243 and e[4]==0x100080, (e[2],hex(e[4]))
_,_,_,_,entry,phoff,shoff,_,_,phentsize,phnum,shentsize,shnum,shstrndx=e
segments=[]
for n in range(phnum):
    typ,off,va,pa,fs,ms,flags,align=struct.unpack_from('<IIIIIIII',b,phoff+n*phentsize)
    if typ==1:
        assert fs<=ms and va==pa and va>=0x100000 and va+ms<=0x140000
        segments.append(dict(start=va,end=va+ms,offset=off,file_bytes=fs,mem_bytes=ms,flags=flags,permissions=''.join(c if flags&m else '-' for c,m in [('R',4),('W',2),('X',1)])))
segments.sort(key=lambda x:x['start'])
assert [x['flags'] for x in segments]==[5,4,6],segments
assert segments[0]['start']==0x100000 and segments[0]['end']==segments[1]['start'] and segments[1]['end']==segments[2]['start'],segments
assert segments[1]['start']%16==0 and segments[2]['start']%16==0
assert segments[2]['end']<=0x140000-2048,segments
sh=[struct.unpack_from('<IIIIIIIIII',b,shoff+n*shentsize) for n in range(shnum)]
st=sh[shstrndx];names=b[st[4]:st[4]+st[5]]
alloc=[]
for n,typ,flags,addr,off,size,*_ in sh:
    if not flags&2 or not size:continue
    name=names[n:names.find(b'\0',n)].decode()
    hits=[s for s in segments if s['start']<=addr and addr+size<=s['end']]
    assert len(hits)==1,(name,hits)
    seg=hits[0]
    assert not(flags&1 and flags&4),name
    assert (not flags&1 or seg['flags']&2) and (not flags&4 or seg['flags']&1),(name,seg)
    alloc.append(dict(name=name,address=addr,bytes=size,flags=flags,segment=seg['permissions']))
report=dict(entry=entry,segments=segments,alloc_sections=alloc,ram_end=0x140000,gross_free=0x140000-segments[-1]['end'],status='PASS')
p.with_name('elf_permissions.json').write_text(json.dumps(report,indent=2))
for s in segments:print('LOAD',hex(s['start']),hex(s['end']),s['permissions'])
print('PASS ELF: three disjoint PT_LOAD segments; no RWX; all allocated sections checked')
