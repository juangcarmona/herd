#!/usr/bin/env python3
"""Fixed read-only remote metadata projection. Never read credentials or arbitrary files."""

import json
from pathlib import Path
import socket
import subprocess
import sys


def ip_json(*args):
    result = subprocess.run(["ip", "-j", *args], capture_output=True, text=True, timeout=5, check=True)
    if len(result.stdout) > 262144:
        raise ValueError("Oversized network observation")
    return json.loads(result.stdout)


def home_assistant():
    # Projection happens inside the container; unrelated .storage files never leave it.
    script = '''import json,pathlib
root=pathlib.Path('/config/.storage')
fields={
 'devices':('id','name','name_by_user','manufacturer','model','area_id','connections','identifiers'),
 'entities':('entity_id','device_id','name','original_name','platform','device_class','original_device_class','disabled_by'),
 'areas':('id','name')}
files={'devices':'core.device_registry','entities':'core.entity_registry','areas':'core.area_registry'}
out={}
for kind,filename in files.items():
 p=root/filename
 if p.stat().st_size>8*1024*1024: raise ValueError('Oversized registry')
 data=json.loads(p.read_text())['data'][kind]
 if not isinstance(data,list) or len(data)>4096: raise ValueError('Invalid registry')
 out[kind]=[{key:item[key] for key in fields[kind] if key in item} for item in data]
print(json.dumps(out))
'''
    result = subprocess.run(["docker", "exec", "-i", "homeassistant", "python3", "-"],
                            input=script, capture_output=True, text=True, timeout=12, check=True)
    if len(result.stdout) > 1048576:
        raise ValueError("Oversized registry projection")
    return json.loads(result.stdout)


def zigbee_cache():
    path = Path("/srv/data/zigbee2mqtt/state.json")
    if path.stat().st_size > 1048576:
        raise ValueError("Oversized Zigbee cache")
    fields = {"temperature", "humidity", "battery", "last_seen", "linkquality", "local_temperature",
              "occupied_heating_setpoint", "system_mode", "running_state"}
    return {"file_modified_unix": path.stat().st_mtime,
            "devices": {key: {k: v for k, v in value.items() if k in fields}
                        for key, value in json.loads(path.read_text()).items() if isinstance(value, dict)}}


def mdns(interface_address):
    # Reuse HA's installed zeroconf on its host network, restricted to the configured LAN address.
    script = '''import json,time,threading
from zeroconf import Zeroconf,ZeroconfServiceTypes,ServiceBrowser
address=json.loads(input())
items=[];lock=threading.Lock()
class Listener:
 def add_service(self,zc,kind,name):
  with lock:
   if len(items)>=64:return
  info=zc.get_service_info(kind,name,timeout=200)
  if info:
   props={}
   for k,v in info.properties.items():
    if k in (b'model',b'md',b'fn',b'manufacturer') and isinstance(v,bytes):props[k.decode()]=v.decode(errors='replace')[:128]
   item={'name':name[:256],'type':kind[:128],'server':info.server,'addresses':info.parsed_addresses(),'port':info.port,'identity_hints':props}
   with lock:
    if len(items)<64:items.append(item)
 def update_service(self,*args):pass
 def remove_service(self,*args):pass
zc=Zeroconf(interfaces=[address])
browsers=[]
try:
 types=sorted(ZeroconfServiceTypes.find(zc=zc,timeout=2))[:16]
 browsers=[ServiceBrowser(zc,kind,Listener()) for kind in types]
 time.sleep(3)
finally:
 for browser in browsers:browser.cancel()
 zc.close()
print(json.dumps({'services':items,'type_limit':16,'service_limit':64,'complete':False}))
'''
    # python -c consumes the fixed program, stdin carries only the validated address.
    result = subprocess.run(["docker", "exec", "-i", "homeassistant", "python3", "-c", script],
                            input=json.dumps(interface_address), capture_output=True, text=True, timeout=12, check=True)
    if len(result.stdout) > 131072:
        raise ValueError("Oversized mDNS observation")
    return json.loads(result.stdout)


def collect(home_services=False, interface_address=None):
    result = {"hostname": socket.gethostname(), "sources": {}, "errors": {}}
    probes = {
        "interfaces": lambda: [{key: item[key] for key in ("ifname", "address", "operstate", "addr_info") if key in item}
                               for item in ip_json("address", "show")[:128]],
        "routes": lambda: [{key: item[key] for key in ("dst", "gateway", "dev", "scope", "prefsrc") if key in item}
                           for item in ip_json("route", "show")[:128]],
        "neighbors": lambda: ip_json("neigh", "show")[:128],
    }
    if home_services:
        probes.update(home_assistant=home_assistant, zigbee_cache=zigbee_cache)
        if interface_address:
            probes["mdns"] = lambda: mdns(interface_address)
    for name, probe in probes.items():
        try:
            result["sources"][name] = probe()
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
            result["errors"][name] = type(error).__name__
    return result


if __name__ == "__main__":
    options = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
    print(json.dumps(collect(**options)))
