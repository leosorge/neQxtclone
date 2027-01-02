"""Inject UTF-8 Python into the single reserved firmware-image slot; no host eval."""
import argparse, hashlib, json, struct
from pathlib import Path
MARK=b"NQ32SRC!"
SIZE=4096
RAM=262144
def load_image(base,source):
    if not 0<len(source)<=SIZE: raise ValueError("source size must be 1..4096 bytes")
    source.decode("utf-8")
    if b"\0" in source: raise ValueError("NUL in source")
    if len(base)>RAM or base.count(MARK)!=1: raise ValueError("invalid base firmware")
    offset=base.index(MARK)
    if base[offset+8:offset+12+SIZE]!=bytes(4+SIZE): raise ValueError("slot is not empty")
    img=bytearray(base)
    img[offset+8:offset+12+SIZE]=struct.pack("<I",len(source))+source.ljust(SIZE,b"\0")
    return bytes(img).ljust(RAM,b"\0"),offset
def sha(x): return hashlib.sha256(x).hexdigest()
def main():
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path);p.add_argument("--firmware",type=Path,default=Path("build/firmware232/firmware.bin"));p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    base=a.firmware.read_bytes();source=a.source.read_bytes()
    image,offset=load_image(base,source)
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/"firmware.hex").write_text("".join(f"{int.from_bytes(image[i:i+4],'little'):08x}\n" for i in range(0,RAM,4)))
    (a.out/"program.py").write_bytes(source)
    (a.out/"input.json").write_text(json.dumps(dict(source_sha256=sha(source),base_sha256=sha(base),image_sha256=sha(image),slot_offset=offset,source_bytes=len(source)),indent=2))
if __name__=="__main__":main()
