"""Read the Windows USB hub state; optionally cycle one verified Q10 port.

IOCTL layouts/codes from the installed Windows SDK usbioctl.h/usbiodef.h.
No host-controller reset, driver-package removal or other-device mutation.
"""
import ctypes as C,ctypes.wintypes as W,uuid,struct,json,sys,winreg
k=C.WinDLL('kernel32',use_last_error=True);s=C.WinDLL('setupapi',use_last_error=True)
class GUID(C.Structure):_fields_=[('raw',C.c_ubyte*16)]
class INTERFACE(C.Structure):_fields_=[('size',W.DWORD),('guid',GUID),('flags',W.DWORD),('reserved',C.c_size_t)]
class OVERLAPPED(C.Structure):_fields_=[('internal',C.c_size_t),('high',C.c_size_t),('offset',W.DWORD),('offset_high',W.DWORD),('event',W.HANDLE)]
g=GUID();C.memmove(C.byref(g),uuid.UUID('f18a0e88-c30c-11d0-8815-00a0c906bed8').bytes_le,16)
s.SetupDiGetClassDevsW.argtypes=[C.POINTER(GUID),W.LPCWSTR,W.HWND,W.DWORD];s.SetupDiGetClassDevsW.restype=W.HANDLE
s.SetupDiEnumDeviceInterfaces.argtypes=[W.HANDLE,C.c_void_p,C.POINTER(GUID),W.DWORD,C.POINTER(INTERFACE)]
s.SetupDiGetDeviceInterfaceDetailW.argtypes=[W.HANDLE,C.POINTER(INTERFACE),C.c_void_p,W.DWORD,C.POINTER(W.DWORD),C.c_void_p]
s.SetupDiDestroyDeviceInfoList.argtypes=[W.HANDLE]
k.CreateFileW.argtypes=[W.LPCWSTR,W.DWORD,W.DWORD,C.c_void_p,W.DWORD,W.DWORD,W.HANDLE];k.CreateFileW.restype=W.HANDLE
k.DeviceIoControl.argtypes=[W.HANDLE,W.DWORD,C.c_void_p,W.DWORD,C.c_void_p,W.DWORD,C.POINTER(W.DWORD),C.POINTER(OVERLAPPED)]
k.CreateEventW.argtypes=[C.c_void_p,W.BOOL,W.BOOL,W.LPCWSTR];k.CreateEventW.restype=W.HANDLE
k.WaitForSingleObject.argtypes=[W.HANDLE,W.DWORD]
k.GetOverlappedResult.argtypes=[W.HANDLE,C.POINTER(OVERLAPPED),C.POINTER(W.DWORD),W.BOOL]
k.CancelIoEx.argtypes=[W.HANDLE,C.POINTER(OVERLAPPED)];k.CloseHandle.argtypes=[W.HANDLE]
pending=[]
def ioctl(h,number,data,size=1024):
 b=C.create_string_buffer(max(size,len(data)));C.memmove(b,data,len(data));n=W.DWORD();ov=OVERLAPPED();ov.event=k.CreateEventW(None,True,False,None)
 ok=k.DeviceIoControl(h,(0x22<<16)|(number<<2),b,len(data),b,len(b),C.byref(n),C.byref(ov))
 if not ok:
  err=C.get_last_error()
  if err!=997:k.CloseHandle(ov.event);return None,err
  if k.WaitForSingleObject(ov.event,2000)!=0:
   k.CancelIoEx(h,C.byref(ov))
   if k.WaitForSingleObject(ov.event,2000)!=0:pending.append((b,ov));return None,1460
  ok=k.GetOverlappedResult(h,C.byref(ov),C.byref(n),False)
 k.CloseHandle(ov.event)
 return (b.raw[:n.value],0) if ok else (None,C.get_last_error())
ds=s.SetupDiGetClassDevsW(C.byref(g),None,None,0x12);rows=[]
try:
 for index in range(20):
  it=INTERFACE();it.size=C.sizeof(it)
  if not s.SetupDiEnumDeviceInterfaces(ds,None,C.byref(g),index,C.byref(it)):break
  size=W.DWORD();s.SetupDiGetDeviceInterfaceDetailW(ds,C.byref(it),None,0,C.byref(size),None)
  b=C.create_string_buffer(size.value);struct.pack_into('<I',b,0,8)
  if not s.SetupDiGetDeviceInterfaceDetailW(ds,C.byref(it),b,len(b),None,None):continue
  path=C.wstring_at(C.addressof(b)+4)
  h=k.CreateFileW(path,0x40000000,3,None,3,0x40000000,None)
  if h==C.c_void_p(-1).value:continue
  try:
   node,err=ioctl(h,258,bytes(76));ports=node[6] if node and len(node)>6 else 0
   for port in [4,17]:
    if port>ports:continue
    raw,err=ioctl(h,274,struct.pack('<I',port)+bytes(1020))
    if not raw:rows.append(dict(hub=index,port=port,error=err));continue
    row=dict(hub=index,hub_path=path,port=port,vid='%04x'%struct.unpack_from('<H',raw,12)[0],pid='%04x'%struct.unpack_from('<H',raw,14)[0],config=raw[22],speed=raw[23],status=struct.unpack_from('<I',raw,31)[0])
    v2,_=ioctl(h,279,struct.pack('<IIII',port,16,7,0),16)
    if v2:row.update(protocols=struct.unpack_from('<I',v2,8)[0],flags=struct.unpack_from('<I',v2,12)[0])
    key,_=ioctl(h,264,struct.pack('<I',port)+bytes(1020))
    if key:row['driver_key']=key[8:].decode('utf-16-le',errors='replace').split('\0')[0]
    companion,_=ioctl(h,278,struct.pack('<I',port)+bytes(1020))
    if companion and len(companion)>=16:row.update(companion_port=struct.unpack_from('<H',companion,14)[0])
    print(json.dumps(row),flush=True);rows.append(row)
    if len(sys.argv)==4 and sys.argv[1]=='--cycle' and (index,port)==(int(sys.argv[2]),int(sys.argv[3])):
     proxy=False
     if row['vid']=='0000' and port==4 and 'root_hub30#4&163cf0f&0&0#' in path.lower():
      with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'SYSTEM\CurrentControlSet\Enum\USB\VID_0E0F&PID_0001\5&47b74ae&0&4') as reg:
       proxy=winreg.QueryValueEx(reg,'Service')[0]=='vmusb' and winreg.QueryValueEx(reg,'LocationInformation')[0]=='Port_#0004.Hub_#0001'
     assert port==4 and (proxy or (row['vid'],row['pid']) in [('1d6b','0104'),('0e8d','2000'),('0e0f','0001')]),row
     assert proxy or row.get('driver_key','').lower().endswith('\\0059') or row['vid'] in ['1d6b','0e8d'],row
     answer,error=ioctl(h,273,struct.pack('<II',port,0),8)
     print(json.dumps(dict(cycle_port=port,error=error,result=answer.hex() if answer else None)),flush=True)
  finally:k.CloseHandle(h)
finally:s.SetupDiDestroyDeviceInfoList(ds)
