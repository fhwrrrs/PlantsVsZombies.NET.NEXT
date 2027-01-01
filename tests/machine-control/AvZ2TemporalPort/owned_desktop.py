import ctypes as C, ctypes.wintypes as W
import subprocess,os,io,sys,msvcrt
if C.windll.shell32.IsUserAnAdmin():raise RuntimeError("non-elevated ordinary token only")
def record(data):print(data,flush=True)
def fn(lib,name,result,args):
 f=getattr(lib,name);f.restype=result;f.argtypes=args;return f
def check(ok):
 if not ok:raise C.WinError(C.get_last_error())
 return ok
u=C.WinDLL('user32',use_last_error=True);k=C.WinDLL('kernel32',use_last_error=True);H=W.HANDLE;P=C.c_void_p;SZ=C.c_size_t
cd=fn(u,'CreateDesktopW',H,[W.LPCWSTR,W.LPCWSTR,P,W.DWORD,W.DWORD,P])
close_desktop=fn(u,'CloseDesktop',W.BOOL,[H])
station=fn(u,'GetProcessWindowStation',H,[])()
station_name=C.create_unicode_buffer(256);n=W.DWORD()
check(fn(u,'GetUserObjectInformationW',W.BOOL,[H,C.c_int,P,W.DWORD,C.POINTER(W.DWORD)])(station,2,station_name,C.sizeof(station_name),C.byref(n)))
desk_name='PvzFirstPartyQA_'+str(os.getpid())
# New temporary desktop within same station; never switch desktops or access other windows/input.
desktop=check(cd(desk_name,None,None,0,0x0003,None))
record(dict(kind='isolation',station=station_name.value,desktop=desk_name,ordinary=True,switched=False))
class SI(C.Structure):
 _fields_=[('cb',W.DWORD),('lpReserved',W.LPWSTR),('lpDesktop',W.LPWSTR),('lpTitle',W.LPWSTR),('dwX',W.DWORD),('dwY',W.DWORD),('dwXSize',W.DWORD),('dwYSize',W.DWORD),('dwXCountChars',W.DWORD),('dwYCountChars',W.DWORD),('dwFillAttribute',W.DWORD),('dwFlags',W.DWORD),('wShowWindow',W.WORD),('cbReserved2',W.WORD),('lpReserved2',P),('hStdInput',H),('hStdOutput',H),('hStdError',H)]
class SIX(C.Structure):_fields_=[('si',SI),('lpAttributeList',P)]
class PI(C.Structure):_fields_=[('hProcess',H),('hThread',H),('dwProcessId',W.DWORD),('dwThreadId',W.DWORD)]
ip=fn(k,'InitializeProcThreadAttributeList',W.BOOL,[P,W.DWORD,W.DWORD,C.POINTER(SZ)])
up=fn(k,'UpdateProcThreadAttribute',W.BOOL,[P,W.DWORD,SZ,P,SZ,P,C.POINTER(SZ)])
dp=fn(k,'DeleteProcThreadAttributeList',None,[P])
cp=fn(k,'CreateProcessW',W.BOOL,[W.LPCWSTR,W.LPWSTR,P,P,W.BOOL,W.DWORD,P,W.LPCWSTR,P,C.POINTER(PI)])
ch=fn(k,'CloseHandle',W.BOOL,[H]); ec=fn(k,'GetExitCodeProcess',W.BOOL,[H,C.POINTER(W.DWORD)])
wait_handle=fn(k,'WaitForSingleObject',W.DWORD,[H,W.DWORD]);term=fn(k,'TerminateProcess',W.BOOL,[H,W.UINT])
class Child:
 def __init__(self,argv,cwd):
  i_r,i_w=os.pipe();o_r,o_w=os.pipe()
  fd=(i_r,o_w)
  for f in fd:os.set_inheritable(f,True)
  h_in,h_out=[msvcrt.get_osfhandle(x) for x in fd]
  handles=(H*2)(h_in,h_out)
  size=SZ();ip(None,1,0,C.byref(size));al=C.create_string_buffer(size.value);check(ip(al,1,0,C.byref(size)))
  try:
   check(up(al,0,0x00020002,handles,C.sizeof(handles),None,None))
   si=SIX();si.si.cb=C.sizeof(si);si.si.lpDesktop=station_name.value+'\\'+desk_name
   si.si.dwFlags=0x100;si.si.hStdInput=h_in;si.si.hStdOutput=h_out;si.si.hStdError=h_out;si.lpAttributeList=C.cast(al,P)
   pi=PI();cmd=C.create_unicode_buffer(subprocess.list2cmdline(list(map(str,argv))))
   check(cp(str(argv[0]),cmd,None,None,True,0x08080000,None,str(cwd),C.byref(si),C.byref(pi)))
   self.handle=pi.hProcess;self.pid=pi.dwProcessId;check(ch(pi.hThread))
  finally:
   dp(al);os.close(i_r);os.close(o_w)
  self.stdin=os.fdopen(i_w,'wb',buffering=0);self.stdout=io.BufferedReader(os.fdopen(o_r,'rb',buffering=0),65536)
  record(dict(kind='child',pid=self.pid,argv=list(map(str,argv))))
 def poll(self):
  if wait_handle(self.handle,0)==0x102:return None
  value=W.DWORD();check(ec(self.handle,C.byref(value)));return value.value
 @property
 def returncode(self):return self.poll()
 def wait(self,s=10):
  if wait_handle(self.handle,int(s*1000))==0x102:raise TimeoutError('process did not exit')
  return self.poll()
 def terminate(self):check(term(self.handle,2))
