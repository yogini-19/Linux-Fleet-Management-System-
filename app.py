from http.server import HTTPServer,BaseHTTPRequestHandler
from urllib.parse import parse_qs
import json,os,urllib.request,urllib.parse

def load():
 return json.load(open('nodes.json')) if os.path.exists('nodes.json') else []

def save(n):
 json.dump(n,open('nodes.json','w'))

def metric(ip,q):
 try:
  url="http://localhost:9090/api/v1/query?query="+urllib.parse.quote(q)
  r=urllib.request.urlopen(url,timeout=3)
  d=json.loads(r.read())['data']['result']
  return round(float(d[0]['value'][1]),1) if d else None
 except:return None

def get_stats(ip):
 cpu=metric(ip,'100-(avg(rate(node_cpu_seconds_total{mode="idle",instance="'+ip+':9100"}[5m]))*100)')
 mt=metric(ip,'node_memory_MemTotal_bytes{instance="'+ip+':9100"}')
 mf=metric(ip,'node_memory_MemAvailable_bytes{instance="'+ip+':9100"}')
 dk=metric(ip,'100-(node_filesystem_avail_bytes{instance="'+ip+':9100",mountpoint="/"}/node_filesystem_size_bytes{instance="'+ip+':9100",mountpoint="/"}*100)')
 mem=round((1-mf/mt)*100,1) if mt and mf else None
 return {'cpu':cpu,'mem':mem,'disk':dk,'online':cpu is not None}

def bar(val,warn=60,crit=80):
 if val is None:return '<span style="color:#666">N/A</span>'
 c='#00ff88' if val<warn else '#ffb800' if val<crit else '#ff4d6d'
 return '<div style="background:#1a1a2e;border-radius:4px;overflow:hidden;width:100px;display:inline-block"><div style="width:'+str(min(val,100))+'%;background:'+c+';height:16px;border-radius:4px"></div></div> <span style="color:'+c+';font-weight:bold">'+str(val)+'%</span>'

def get_alerts(nd):
 a=[]
 for n in nd:
  s=n['stats']
  if not s['online']:a.append(n['name']+" ("+n['ip']+") is OFFLINE")
  elif s['cpu'] and s['cpu']>80:a.append(n['name']+" HIGH CPU: "+str(s['cpu'])+"%")
  elif s['mem'] and s['mem']>85:a.append(n['name']+" HIGH MEMORY: "+str(s['mem'])+"%")
  elif s['disk'] and s['disk']>90:a.append(n['name']+" HIGH DISK: "+str(s['disk'])+"%")
 return a

class H(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def do_GET(self):
  if '?rm=' in self.path:
   ip=self.path.split('=')[1]
   save([x for x in load() if x['ip']!=ip])
   self.send_response(302);self.send_header('Location','/');self.end_headers();return
  ns=load()
  nd=[{'name':n['name'],'ip':n['ip'],'stats':get_stats(n['ip'])} for n in ns]
  al=get_alerts(nd)
  online=sum(1 for n in nd if n['stats']['online'])
  rows=''
  for n in nd:
   s=n['stats']
   dot='<span style="color:#00ff88">&#9679;</span>' if s['online'] else '<span style="color:#ff4d6d">&#9679;</span>'
   status='<span style="color:#00ff88">ONLINE</span>' if s['online'] else '<span style="color:#ff4d6d">OFFLINE</span>'
   rows+='<tr><td>'+dot+' '+n['name']+'</td><td style="color:#888">'+n['ip']+'</td><td>'+status+'</td><td>'+bar(s['cpu'])+'</td><td>'+bar(s['mem'])+'</td><td>'+bar(s['disk'],70,85)+'</td><td><a href="/?rm='+n['ip']+'" style="color:#ff4d6d;text-decoration:none;padding:4px 10px;border:1px solid #ff4d6d;border-radius:4px">Remove</a></td></tr>'
  alert_html=''
  if al:
   items=''.join('<div style="padding:8px 12px;border-left:3px solid #ff4d6d;margin-bottom:6px">&#9888; '+a+'</div>' for a in al)
   alert_html='<div style="background:#110a0a;border:1px solid #ff4d6d;border-radius:8px;padding:16px;margin-bottom:20px"><div style="color:#ff4d6d;font-weight:bold;margin-bottom:10px">&#9888; ACTIVE ALERTS ('+str(len(al))+')</div>'+items+'</div>'
  page='<!DOCTYPE html><html><head><title>Linux Fleet Manager</title><meta http-equiv="refresh" content="30"><style>*{box-sizing:border-box;margin:0;padding:0}body{background:#080810;color:#ccc;font-family:monospace}.header{background:#0d0d1a;border-bottom:1px solid #1a1a3a;padding:16px 28px;display:flex;justify-content:space-between;align-items:center}.header h1{color:#00d4ff;font-size:20px;letter-spacing:2px}.live{color:#00ff88;font-size:11px}.stats{display:flex;border-bottom:1px solid #1a1a3a}.stat{padding:16px 28px;border-right:1px solid #1a1a3a}.val{font-size:24px;font-weight:bold;color:#00d4ff}.lbl{font-size:10px;color:#555;letter-spacing:1px;margin-top:2px}.body{padding:20px 28px}.form-box{background:#0d0d1a;border:1px solid #1a1a3a;border-radius:8px;padding:18px;margin-bottom:20px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}.form-box h3{color:#00d4ff;margin-right:10px;font-size:13px}input{background:#080810;border:1px solid #2a2a4a;color:#ccc;padding:8px 12px;border-radius:5px;font-family:monospace;font-size:13px;width:180px}button{background:rgba(0,212,255,0.15);border:1px solid #00d4ff;color:#00d4ff;padding:8px 18px;border-radius:5px;cursor:pointer;font-family:monospace;font-size:13px;font-weight:bold}table{width:100%;border-collapse:collapse;background:#0d0d1a;border-radius:8px;overflow:hidden;border:1px solid #1a1a3a}th{background:#0a0a18;color:#00d4ff;padding:12px 16px;text-align:left;font-size:11px;letter-spacing:1px;border-bottom:1px solid #1a1a3a}td{padding:12px 16px;border-bottom:1px solid #111120;font-size:13px;vertical-align:middle}tr:hover{background:rgba(0,212,255,0.03)}.links{margin-top:16px;padding:14px 16px;background:#0d0d1a;border:1px solid #1a1a3a;border-radius:8px;display:flex;gap:20px;align-items:center}.links span{font-size:10px;color:#555}.links a{color:#00ff88;text-decoration:none;padding:6px 14px;border:1px solid #00ff88;border-radius:4px;font-size:12px}.links a:last-child{color:#ffb800;border-color:#ffb800}.footer{text-align:center;padding:12px;color:#333;font-size:10px;border-top:1px solid #1a1a3a;margin-top:20px}</style></head><body>'
  page+='<div class="header"><div><h1>LINUX FLEET MANAGER</h1><div style="color:#555;font-size:10px;margin-top:3px">DISTRIBUTED NODE ORCHESTRATION &middot; PROMETHEUS + GRAFANA</div></div><div class="live">&#9679; LIVE &middot; AUTO REFRESH 30s</div></div>'
  page+='<div class="stats"><div class="stat"><div class="val">'+str(len(nd))+'</div><div class="lbl">TOTAL NODES</div></div><div class="stat"><div class="val" style="color:#00ff88">'+str(online)+'</div><div class="lbl">ONLINE</div></div><div class="stat"><div class="val" style="color:#ff4d6d">'+str(len(nd)-online)+'</div><div class="lbl">OFFLINE</div></div><div class="stat"><div class="val" style="color:'+('#ff4d6d' if al else '#00ff88')+'">'+str(len(al))+'</div><div class="lbl">ALERTS</div></div></div>'
  page+='<div class="body">'+alert_html+'<div class="form-box"><h3>+ ADD NODE</h3><form method="POST" style="display:flex;gap:10px;flex-wrap:wrap"><input name="name" placeholder="Node Name e.g. node1" required><input name="ip" placeholder="IP Address e.g. 10.0.2.5" required><button type="submit">Register Node</button></form></div>'
  page+='<table><tr><th>NODE</th><th>IP ADDRESS</th><th>STATUS</th><th>CPU</th><th>MEMORY</th><th>DISK</th><th>ACTION</th></tr>'
  page+=rows if rows else '<tr><td colspan="7" style="text-align:center;padding:30px;color:#444">No nodes registered. Add one above!</td></tr>'
  page+='</table><div class="links"><span>QUICK LINKS</span><a href="http://127.0.0.1:9090" target="_blank">Prometheus</a><a href="http://127.0.0.1:3000" target="_blank">Grafana</a></div></div>'
  page+='<div class="footer">LINUX FLEET MANAGER &middot; PROMETHEUS + GRAFANA &middot; ZOHO NAGPUR INTERNSHIP</div></body></html>'
  self.send_response(200);self.send_header('Content-type','text/html');self.end_headers();self.wfile.write(page.encode())

 def do_POST(self):
  d=parse_qs(self.rfile.read(int(self.headers['Content-Length'])).decode())
  n=load();n.append({'name':d['name'][0],'ip':d['ip'][0]});save(n)
  self.send_response(302);self.send_header('Location','/');self.end_headers()

print("Fleet Manager running!")
HTTPServer(('0.0.0.0',5000),H).serve_forever()