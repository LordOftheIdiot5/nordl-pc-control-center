"""Windows DXGI adapter identity (read only; no device creation)."""
import ctypes as c
import uuid

def adapters():
    if not hasattr(c,"WinDLL"):
        return {}
    class GUID(c.Structure):
        _fields_=[("bytes",c.c_ubyte*16)]
    class LUID(c.Structure):
        _fields_=[("low",c.c_uint32),("high",c.c_int32)]
    class Desc(c.Structure):
        _fields_=[("name",c.c_wchar*128),("vendor",c.c_uint32),("device",c.c_uint32),
                  ("subsys",c.c_uint32),("revision",c.c_uint32),("dedicated",c.c_size_t),
                  ("system",c.c_size_t),("shared",c.c_size_t),("luid",LUID),("flags",c.c_uint32)]
    def method(ptr,index,result,*args):
        vtable=c.cast(ptr,c.POINTER(c.POINTER(c.c_void_p))).contents
        return c.WINFUNCTYPE(result,c.c_void_p,*args)(vtable[index])
    out={}
    factory=c.c_void_p()
    try:
        lib=c.WinDLL("dxgi.dll",winmode=0x800)
        create=lib.CreateDXGIFactory1
        create.argtypes=[c.POINTER(GUID),c.POINTER(c.c_void_p)]
        create.restype=c.c_long
        iid=GUID((c.c_ubyte*16).from_buffer_copy(uuid.UUID("770aae78-f26f-4dba-a829-253c83d1b387").bytes_le))
        if create(c.byref(iid),c.byref(factory))<0 or not factory: return out
        try:
            enum=method(factory,12,c.c_long,c.c_uint,c.POINTER(c.c_void_p))
            for i in range(16):
                adapter=c.c_void_p()
                if enum(factory,i,c.byref(adapter))<0 or not adapter: break
                try:
                    d=Desc()
                    if method(adapter,10,c.c_long,c.POINTER(Desc))(adapter,c.byref(d))<0 or d.flags&2:continue
                    key=(d.luid.high & 0xffffffff,d.luid.low)
                    out[key]={"name":d.name[:120],"vramTotal":int(d.dedicated),"vendor":int(d.vendor)}
                finally:
                    method(adapter,2,c.c_ulong)(adapter)
        finally:
            method(factory,2,c.c_ulong)(factory)
    except (OSError,AttributeError,ValueError):
        return out
    return out
