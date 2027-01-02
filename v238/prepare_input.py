"""Validate Base64 before producing an input file. Never execute it on host."""
import base64,os,sys
from pathlib import Path
def decode(encoded):
    if not encoded or len(encoded)>5464:raise ValueError("Base64 length")
    source=base64.b64decode(encoded,validate=True)
    if not 1<=len(source)<=4096 or b"\0" in source:raise ValueError("source length/NUL")
    source.decode("utf-8")
    return source
if __name__=="__main__":
    fixture=sys.argv[1]; out=Path(sys.argv[2])
    if fixture=="custom_valid":
        encoded=base64.b64encode(Path("v238/examples/custom_valid.py").read_bytes()).decode("ascii")
    elif fixture=="custom":
        encoded=os.environ["NQ32_CUSTOM_B64"]
    else:raise ValueError("invalid custom fixture")
    out.write_bytes(decode(encoded))
