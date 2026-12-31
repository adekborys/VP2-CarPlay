"""Synthetic CE32 USB_FUNCS. No Windows or physical USB access."""
import struct
import p04_driver as pe
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import (UC_CPU_ARM_926, UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_PC, UC_ARM_REG_CPSR)

BEGIN, MUX, NCM, WRITE, READ, SEND, RECEIVE, END = range(1,9)
OK, INVALID, BUSY, IO, TIMEOUT, CANCEL, REMOVED, DRAINING, HOLD = range(9)
DEVICE, TABLE, LAB, ACTIVE, CMD = 0x11000,0x11100,0x11200,0x11300,0x11400
STATE, SIZE, DATA, STACK = 0x20000,19540,0x30000,0x5ff00
SLOTS = (52,56,60,64,68,92,104,116,128,132,140,144)
GUARD = b'\xa5'*32


def iface(i, alt, cls, sub, proto, *eps):
    return bytes([9,4,i,alt,len(eps),cls,sub,proto,0])+b''.join(eps)


def ep(addr, size=512, kind=2, interval=0):
    return struct.pack("<BBBBHB",7,5,addr,kind,size,interval)


def cfg(value, count, *rows):
    body=b''.join(rows)
    return struct.pack("<BBHBBBBB",9,2,len(body)+9,count,value,0,128,50)+body


def measured():
    # Class layout and measured endpoints only. PTP 3/4 and audio/HID sizes are synthetic.
    ptp=iface(0,0,6,1,1,ep(2),ep(129),ep(131,64,3,10))
    mux=iface(1,0,255,254,2,ep(4),ep(133))
    return [cfg(1,1,ptp),cfg(2,3,iface(0,0,1,1,0),iface(1,0,1,2,0),
            iface(1,1,1,2,0,ep(129,192,1,4)),iface(2,0,3,0,0,ep(131,64,3,1))),
            cfg(3,2,ptp,mux),cfg(4,3,ptp,mux,iface(2,0,255,253,1),
            *(iface(2,a,255,253,1,ep(5),ep(134)) for a in (1,2)))]


def candidate(value=9, packet=512, union=4, addr=10):
    return cfg(value,3,iface(2,0,255,254,2,ep(137,packet),ep(7,packet)),
               iface(3,0,2,13,0),bytes([5,36,6,3,union]),iface(4,0,10,0,0),
               iface(4,3,10,0,1,ep(addr,packet),ep(139,packet)))


class Lab:
    def __init__(self, base, image, export, thumb):
        self.cpu=c=Uc(UC_ARCH_ARM,UC_MODE_ARM)
        c.ctl_set_cpu_model(UC_CPU_ARM_926)
        self.dispatch=base+export
        self.thumb=thumb
        c.mem_map(base,len(image))
        c.mem_write(base,image)
        for addr,size in [(0x10000,0x2000),(STATE-4096,0x6000),(DATA,0x5000),(0x50000,0x10000)]:
            c.mem_map(addr,size)
        c.mem_write(STATE-32,GUARD)
        c.mem_write(STATE+SIZE,GUARD)
        self.put(TABLE,172)
        for slot in (0,*SLOTS):
            stub=0x10400+slot
            self.put(stub,0x4770 if thumb else 0xe12fff1e)
            if slot:
                self.put(TABLE+slot,stub|thumb)
        c.hook_add(UC_HOOK_CODE,self.hook,begin=0x10400,end=0x10490)
        self.clock=0xfffffffe
        self.pipes={}
        self.pending=None
        self.serial=0
        self.closed=self.aborts=0
        self.fault=''
        self.delay=0
        self.trace=[]
        self.loop={}
        self.arrive(measured(),4)

    def arrive(self, configs, value, owned=0x1e):
        self.configs=configs
        self.value=value
        self.alt=0
        self.put(LAB,DEVICE,TABLE,0x10400|self.thumb,owned)
        self.put(DEVICE,32)
        self.cpu.mem_write(DEVICE+4,bytes.fromhex('12 01 10 02 00 00 00 40 ac 05 a8 12 02 16 00 00 00')
                           +bytes([len(configs)]))
        self.put(DEVICE+28,ACTIVE)
        self.put(ACTIVE,32)
        self.cpu.mem_write(ACTIVE+4,next(b[:9] for b in configs if b[5]==value))

    def put(self, address, *values):
        self.cpu.mem_write(address,struct.pack('<'+'I'*len(values),*values))

    def words(self, address, n=1):
        return struct.unpack('<'+'I'*n,self.cpu.mem_read(address,4*n))

    def call(self, address, *args):
        c=self.cpu
        for i,x in enumerate(args):
            c.reg_write(UC_ARM_REG_R0+i,x)
        for i in range(4,12):
            c.reg_write(UC_ARM_REG_R0+i,0xcafe00+i)
        c.reg_write(UC_ARM_REG_SP,STACK)
        c.reg_write(UC_ARM_REG_LR,0x10000|self.thumb)
        c.emu_start(address,0x10000,count=4000000)
        assert c.reg_read(UC_ARM_REG_PC)==0x10000 and c.reg_read(UC_ARM_REG_SP)==STACK
        assert (c.reg_read(UC_ARM_REG_CPSR)>>5)&1==self.thumb
        assert all(c.reg_read(UC_ARM_REG_R0+i)==0xcafe00+i for i in range(4,12))
        assert c.mem_read(STATE-32,32)==c.mem_read(STATE+SIZE,32)==GUARD
        return c.reg_read(UC_ARM_REG_R0)

    def cmd(self, op, expect=OK, gen=1, n=32):
        self.put(CMD,op,gen,5,LAB,DATA,n,0xdead,0xdead)
        rc=self.call(self.dispatch,STATE,CMD)
        assert rc==expect,(op,gen,rc,expect,self.fault)
        actual,=self.words(CMD+24)
        if rc: assert actual==0
        if self.fault=='error' and op==WRITE: assert self.words(CMD+28)==(1,)
        return actual

    def issue(self, ptr, n, data=None):
        assert not self.pending and (not n or STATE+1108==ptr and n<=18432)
        if self.fault=='submit': return 0
        self.serial+=1
        if data is not None:
            assert len(data)<=n
            self.cpu.mem_write(ptr,data)
            n=len(data)
        self.pending=0x7000+self.serial
        self.length=n
        self.done=False
        return self.pending

    def hook(self,c,address,size,user):
        args=[c.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
        sp=c.reg_read(UC_ARM_REG_SP)
        assert sp%8==0
        result=self.service(address-0x10400,*args,*self.words(sp,5))
        c.reg_write(UC_ARM_REG_R0,result)

    def service(self,slot,a,b,c,d,x,y,z,w,v):
        if not slot:
            if b: self.clock=(self.clock+1)&0xffffffff
            self.put(a,self.clock)
            return {'remove':REMOVED,'cancel':CANCEL}.get(self.fault,0) if b else 0
        if slot in (52,56,60,64,68,92): assert a==DEVICE
        if slot in (56,60,64,68,116): assert b==c==0
        if slot==52: return DEVICE
        if slot==68:
            if x==1:
                assert d==0x180 and y==z==0 and w==18
                return self.issue(v,w,bytes(self.cpu.mem_read(DEVICE+4,18)))
            assert d==0x180 and x==2 and z==0 and w in (9,len(self.configs[y]))
            return self.issue(v,w,self.configs[y][:w])
        if slot==60:
            assert d==0x180 and x in (1,2,4)
            return self.issue(y,1,bytes([self.alt if x==4 else 0]))
        if slot==64:
            assert d==0x100 and (x,y)==(4,3) and not self.alt
            self.alt=0 if self.fault=='wrong-alt' else y
            if self.fault=='changed': self.configs[0]=candidate(addr=12)
            self.trace.append('alt')
            return self.issue(0,0)
        if slot==56:
            kind,req,val,index,n=struct.unpack('<BBHHH',self.cpu.mem_read(x,8))
            assert (val,index,z)==(0,3,0) and not self.alt
            self.trace.append(req)
            if req==128:
                assert (kind,n,d)==(161,28,0x180)
                formats=2 if self.fault=='ntb32' else 3
                return self.issue(y,n,struct.pack('<HHI4HI4H',28,formats,32768,4,0,4,0,8192,4,0,4,0))
            assert kind==33 and d==0x100 and (req,n) in ((132,0),(134,4))
            assert (not n and not y) or self.words(y)==(16384,)
            return self.issue(y,n)
        if slot==92:
            raw=bytes(self.cpu.mem_read(b,7))
            assert raw in next(k for k in self.configs if k[5]==self.value)
            addr=raw[2]
            assert addr not in (5,134) and (addr not in (10,139) or self.alt==3)
            if self.fault=='open' and self.pipes: return 0
            h=0x6000+addr
            assert h not in self.pipes
            self.pipes[h]=addr
            return h
        if slot==104:
            assert not self.pending and a in self.pipes
            if self.fault=='pipe-close': return 0
            del self.pipes[a]
            return 1
        if slot==116:
            addr=self.pipes[a]
            assert z==0 and d==(0x380 if addr&128 else 0x100)
            self.trace.append((addr,x))
            if addr&128:
                if addr in self.loop:
                    data=self.loop[addr][:137]
                    self.loop[addr]=self.loop[addr][137:]
                else: data=b'abc'
                return self.issue(y,x,data)
            if addr in (7,10):
                self.loop[{7:137,10:139}[addr]]=bytes(self.cpu.mem_read(y,x))
            return self.issue(y,x)
        assert a==self.pending and a
        if slot==128:
            if self.delay:
                self.delay-=1
                return 0
            self.done=self.fault not in ('timeout','cancel','remove')
            return int(self.done)
        if slot==140:
            assert b==0x100 and not self.done
            self.aborts+=1
            return int(self.fault!='remove')
        assert self.done
        if slot==132:
            self.put(b,self.length+{'overflow':1,'short':-1}.get(self.fault,0))
            self.put(c,int(self.fault=='error'))
            return int(self.fault!='status')
        assert slot==144
        if self.fault=='close': return 0
        self.pending=None
        self.closed+=1
        return 1

    def idle(self):
        assert not self.pipes and not self.pending and self.closed==self.serial
        assert not any(self.cpu.mem_read(STATE+4,SIZE-4))


def emulate(base,image,export,fixture):
    for thumb in (0,1):
        lab=Lab(base,image,export,thumb)
        cmd=lab.cmd
        cmd(BEGIN)
        assert lab.words(STATE,5)==(1,4,4,0,64)
        p=lab.cpu.mem_read(STATE+28+3*64,64)
        assert p[:3]==bytes([4,3,1]) and [p[i] for i in (10,17,38,45,52,59)]==[4,133,5,134,5,134]
        cmd(NCM,BUSY)
        cmd(MUX)
        cmd(MUX,BUSY)
        lab.delay=2
        assert cmd(WRITE)==32
        lab.cpu.mem_write(DATA,GUARD)
        assert cmd(READ)==3 and lab.cpu.mem_read(DATA,32)==b'abc'+GUARD[3:]
        cmd(READ,INVALID,n=18433)
        lab.fault='remove'
        cmd(READ,REMOVED)
        cmd(WRITE,INVALID)
        cmd(END,DRAINING)
        assert lab.aborts==1 and len(lab.pipes)==2
        cmd(BEGIN,BUSY,2)
        lab.fault=''
        cmd(END)
        lab.idle()
        cmd(BEGIN,BUSY)
        lab.arrive(measured()+[candidate(6),candidate()],9)
        cmd(BEGIN,gen=2)
        assert lab.words(STATE,5)==(2,6,6,9,64)
        cmd(END,INVALID)
        cmd(MUX,gen=2)
        cmd(NCM,gen=2)
        assert lab.trace[-4:]==[128,132,134,'alt']
        assert set(lab.pipes.values())=={7,137,10,139}
        entry,code=fixture
        lab.cpu.mem_map(0x800000,0x100000)
        lab.cpu.mem_write(0x800000,code)
        result=lab.call(entry,STATE,lab.dispatch)
        assert result==0,result
        assert (7,500) in lab.trace and (10,513) in lab.trace and not any(lab.loop.values())
        cmd(END,gen=2)
        lab.idle()
        print('PASS',hex(base),'Thumb' if thumb else 'ARM','USBD, P05A, reconnect, NBT mux + NTB16 loopback')

    def new():
        return Lab(base,image,export,1)
    lab=new()
    lab.fault='timeout'
    lab.cmd(BEGIN,TIMEOUT)
    lab.cmd(END,DRAINING)
    assert lab.aborts==1 and lab.pending and not lab.pipes
    lab.fault=''
    lab.cmd(END)
    lab.idle()
    lab=new()
    lab.cmd(BEGIN)
    lab.cmd(MUX)
    lab.fault='overflow'
    lab.cpu.mem_write(DATA,GUARD)
    lab.cmd(READ,IO,n=3)
    assert lab.cpu.mem_read(DATA,32)==GUARD
    lab.idle()
    for fault,rc in [('timeout',TIMEOUT),('cancel',CANCEL),('submit',IO),('short',IO),
                     ('error',IO),('overflow',IO),('status',IO),('close',HOLD),('pipe-close',HOLD)]:
        lab=new()
        lab.cmd(BEGIN)
        lab.cmd(MUX)
        lab.fault=fault
        lab.cmd(END if fault=='pipe-close' else WRITE,rc)
        if rc==HOLD:
            lab.cmd(END,HOLD)
            lab.cmd(BEGIN,BUSY,2)
            continue
        if rc in (TIMEOUT,CANCEL):
            lab.cmd(END,DRAINING)
            assert lab.aborts==1
            lab.fault=''
        lab.cmd(END)
        lab.idle()
    lab=new()
    lab.cmd(BEGIN)
    lab.fault='open'
    lab.cmd(MUX,IO)
    lab.idle()
    for fault,rc in [('ntb32',INVALID),('wrong-alt',IO),('changed',REMOVED)]:
        lab=new()
        lab.arrive([candidate()],9)
        lab.cmd(BEGIN)
        lab.fault=fault
        lab.cmd(NCM,rc)
        lab.cmd(END)
        lab.idle()
    for raw in [candidate(addr=7),candidate()[:-7]+b'\x08'+candidate()[-6:],
                candidate()[:9]+b'\x00'+candidate()[10:]]:
        lab=new()
        lab.arrive([raw],9)
        lab.cmd(BEGIN,INVALID)
        lab.idle()
    lab=new()
    lab.arrive([candidate(union=5)],9)
    lab.cmd(BEGIN)
    lab.cmd(NCM,BUSY)
    lab.cmd(END)
    lab.idle()
    lab=new()
    lab.arrive([candidate()],9,owned=1<<2)
    lab.cmd(BEGIN)
    lab.cmd(NCM,BUSY)
    assert not lab.trace and not lab.pipes
    lab.cmd(END)
    lab.idle()
    lab=new()
    lab.arrive(measured(),2)
    lab.cmd(BEGIN)
    lab.cmd(MUX,BUSY)
    lab.cmd(END)
    lab.arrive(measured(),4,owned=0)
    lab.cmd(BEGIN,gen=2)
    lab.cmd(MUX,BUSY,2)
    lab.cmd(END,gen=2)
    lab.idle()
    lab=new()
    lab.arrive([candidate(packet=64)],9)
    lab.cmd(BEGIN)
    lab.cmd(MUX)
    lab.cmd(READ,n=16384)
    assert lab.trace[-1]==(137,4096)
    lab.arrive(measured(),2)
    lab.cmd(WRITE,REMOVED)
    lab.idle()
    lab=new()
    lab.put(TABLE+140,0)
    lab.cmd(BEGIN,INVALID)
    lab=new()
    lab.put(DEVICE+12,0x1234)
    lab.cmd(BEGIN,INVALID)
    lab.idle()
    print('PASS errors, timeout across wrap, abort, quarantine, descriptor/owner/alt guards, 64 B cap')
