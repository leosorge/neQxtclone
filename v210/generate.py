"""Generate genuine upstream ARTIQ SED + TSC + InputCollector, same-clock prototype."""
from migen import *
from migen.fhdl import verilog
# Avoid importing unrelated host analyzer/DMA Python dependencies. The
# pinned RTIO source modules themselves are imported unchanged.
import artiq.gateware, sys, types
from pathlib import Path
rtio_pkg=types.ModuleType("artiq.gateware.rtio")
rtio_pkg.__path__=[str(Path(artiq.gateware.__file__).parent/"rtio")]
sys.modules[rtio_pkg.__name__]=rtio_pkg
artiq.gateware.rtio=rtio_pkg
from artiq.gateware.rtio import rtlink, cri
from artiq.gateware.rtio.channel import Channel
from artiq.gateware.rtio.tsc import TSC
from artiq.gateware.rtio.sed.core import SED
from artiq.gateware.rtio.input_collector import InputCollector
from pathlib import Path

class RTIO(Module):
    def __init__(self):
        self.clock_domains.cd_sys=ClockDomain("sys")
        self.cmd=Signal(2,name="cmd")
        self.timestamp=Signal(64,name="timestamp")
        self.payload=Signal(64,name="payload")
        self.timeout=Signal(64,name="timeout_ts")
        self.now=Signal(64,name="now")
        self.o_status=Signal(3,name="o_status")
        self.i_status=Signal(4,name="i_status")
        self.i_data=Signal(32,name="i_data")
        self.i_timestamp=Signal(64,name="i_timestamp")
        self.event_stb=Signal(name="event_stb")
        self.event_data=Signal(64,name="event_data")
        self.input_stb=Signal(name="input_stb")
        self.input_data=Signal(4,name="input_data")
        self.async_error=Signal(3,name="async_error")
        o=rtlink.OInterface(64,enable_replace=False)
        i=rtlink.IInterface(4,timestamped=True)
        dummy=rtlink.OInterface(64,enable_replace=False)
        channels=[Channel(rtlink.Interface(o,i),ififo_depth=16),Channel(rtlink.Interface(dummy))]
        cr=cri.Interface()
        self.submodules.tsc=TSC()
        self.submodules.sed=SED(channels,0,lane_count=2,fifo_depth=16,interface=cr)
        self.submodules.ic=InputCollector(self.tsc,channels,interface=cr)
        self.sync += self.sed.minimum_coarse_timestamp.eq(self.tsc.coarse_ts+12)
        self.comb += [
            self.tsc.load.eq(0),self.tsc.load_value.eq(0),
            self.now.eq(self.tsc.full_ts),
            self.sed.coarse_timestamp.eq(self.tsc.coarse_ts),
            self.sed.enable_spread.eq(0),
            cr.cmd.eq(self.cmd),cr.chan_sel.eq(0),cr.o_timestamp.eq(self.timestamp),
            cr.o_data.eq(self.payload),cr.o_address.eq(0),cr.i_timeout.eq(self.timeout),
            self.o_status.eq(cr.o_status),self.i_status.eq(cr.i_status),
            self.i_data.eq(cr.i_data),self.i_timestamp.eq(cr.i_timestamp),
            self.event_stb.eq(o.stb),self.event_data.eq(o.data),o.busy.eq(0),
            i.stb.eq(self.input_stb),i.data.eq(self.input_data),dummy.busy.eq(0),
            self.async_error.eq(Cat(self.sed.sequence_error,self.sed.collision,self.sed.busy))
        ]

d=RTIO()
ios={d.cd_sys.clk,d.cd_sys.rst,d.cmd,d.timestamp,d.payload,d.timeout,d.now,d.o_status,d.i_status,d.i_data,d.i_timestamp,d.event_stb,d.event_data,d.input_stb,d.input_data,d.async_error}
p=Path("build/v210/rtio_sched.v")
p.parent.mkdir(parents=True,exist_ok=True)
# Migen's string representation also appends non-Verilog init files.
# Inline exact generated memory initializers to make sim/synth portable.
import re
conv=verilog.convert(d,ios=ios,name="rtio_sched")
rtl=conv.main_source
for filename, data in conv.data_files.items():
    pattern=r'\$readmemh\("'+re.escape(filename)+r'",\s*(\w+)\);'
    def init(m):
        return "\n".join(f"{m.group(1)}[{i}] = 'h{word};" for i,word in enumerate(data.splitlines()) if word.strip())
    rtl,n=re.subn(pattern,init,rtl)
    assert n==1,filename
p.write_text(rtl)
