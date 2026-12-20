#!/usr/bin/env python3
"""Alta disponibilitat amb dos OPNsense de debò: s'apaga el principal de cop i es mira què en queda."""
import pathlib
import subprocess
import sys
import threading
import time

from demos import Demo
from instal import EX, api, laboratori, matriu, tallafocs, titol
from lab import CLAU_ROOT, LAB, a, fallades, mira, sh
from lab_php import php
from opn import Opn

ZONES = ("lan", "wan", "dmz", "sync")


def adreces(fw, n):
    php(fw, f"""$config['system']['hostname'] = 'fw0{n}'; $config['system']['domain'] = 'empresa.lab';
$config['interfaces']['lan']['ipaddr'] = '192.168.10.{n + 1}'; $config['interfaces']['wan']['ipaddr'] = '10.0.0.{n + 10}';
$config['interfaces']['opt1']['ipaddr'] = '172.16.0.{n + 1}'; $config['interfaces']['opt1']['descr'] = 'DMZ';
$config['interfaces']['opt2'] = ['if' => 'vtnet3', 'descr' => 'SYNC', 'enable' => '1', 'ipaddr' => '10.255.255.{n}', 'subnet' => '30'];
unset($config['interfaces']['wan']['blockpriv'], $config['interfaces']['wan']['blockbogons']);""")
    fw.q.sendline("6")
    fw.respon([(r"\[y/N\]: ", "y")])
    fw.q.expect("login:", timeout=600)
    fw.entra(CLAU_ROOT)


laboratori()
sh("ip addr add 203.0.113.10/32 dev lo; mkdir -p /tmp/internet; head -c 6000000 /dev/zero > /tmp/internet/gran; cd /tmp/internet; (python3 -m http.server 80 --bind 203.0.113.10 >/dev/null 2>&1 &)")
fw2 = tallafocs("fw02", ZONES)
adreces(fw2, 2)
o2 = api(fw2, "192.168.10.3")
titol("Reserva")
print(sh(f"python3 {EX}/ha.py reserva"))
fw1 = tallafocs("fw01", ZONES)
adreces(fw1, 1)
o1 = api(fw1, "192.168.10.2")
titol("Principal")
f = LAB / "sync.clau"
f.touch(mode=0o600)
f.write_text(f"{CLAU_ROOT}\nUna-clau-per-a-carp\n")
print(sh(f"OPN_SYNC={f} python3 {EX}/ha.py principal", limit=300))


def paper(fw):
    return fw.ordre("ifconfig | grep 'carp:'; pfctl -si | grep -i 'current entries'")[1]


# Mentre copia les connexions, cada node es considera pitjor (demotion) i els papers poden sortir canviats.
inici = time.time()
while time.time() - inici < 240 and not (paper(fw1).count("MASTER") == 3 and paper(fw2).count("BACKUP") == 3):
    time.sleep(10)
print(f"papers estables en {time.time() - inici:.0f} s")
time.sleep(10)
p1, p2 = paper(fw1), paper(fw2)
print(p1, "\n---\n", p2)
mira("fw01 fa de principal a les tres xarxes", p1.count("MASTER") == 3, p1)
mira("fw02 espera a les tres", p2.count("BACKUP") == 3, p2)
titol("La configuració es fa en un sol lloc")
sh(f"python3 {EX}/zones.py")
sh(f"OPN_SYNC={f} python3 {EX}/ha.py principal", limit=300)
time.sleep(8)
# També s'han passat els usuaris: ara la clau d'API de fw01 val a fw02, i la que tenia fw02 ja no.
o2 = Opn("https://192.168.10.3", LAB / "fw01.clau", LAB / "fw02.pem")
n = [r["description"] for r in o2.post("firewall/filter/search_rule", {"current": 1, "rowCount": -1})["rows"] if r["description"].startswith("ZONES")]
mira("les regles han arribat a fw02", len(n) == 10, str(n))
matriu("Amb els dos en marxa", [("pc01", "172.16.0.10", 80, True), ("pc01", "172.16.0.10", 22, False), ("web01", "192.168.10.20", 445, False), ("kali", "10.0.0.2", 80, True)])

titol("Es talla la corrent de fw01 enmig d'una sessió")
ECO = """import socket,time
s=socket.create_connection(("203.0.113.10",443),10); s.settimeout(20)
for n in range(1,41):
    t=time.time(); s.sendall(b"hola"); s.recv(99); d=time.time()-t
    if n%4==0 or d>1: print(f"missatge {n:2}: resposta en {d*1000:6.0f} ms", flush=True)
    time.sleep(0.5)
print("la sessió no s'ha tallat")"""
subprocess.Popen([sys.executable, "-c", "import socketserver as s\nclass H(s.BaseRequestHandler):\n def handle(self):\n  while (b:=self.request.recv(99)): self.request.sendall(b)\ns.ThreadingTCPServer(('203.0.113.10',443),H).serve_forever()"])
pathlib.Path("/tmp/eco.py").write_text(ECO)
time.sleep(2)
ping = subprocess.Popen(["ip", "netns", "exec", "pc01", "ping", "-i", "0.2", "-w", "25", "192.168.10.1"], stdout=subprocess.PIPE, text=True)
baixada = subprocess.Popen(["ip", "netns", "exec", "pc01", "curl", "-s", "-m", "60", "--limit-rate", "200k", "-o", "/tmp/rebut", "-w", "%{http_code} %{size_download}", "http://203.0.113.10/gran"],
                           stdout=subprocess.PIPE, text=True)
d = Demo("a1-ha", "fw01 es queda sense corrent i la sessió continua")
d.mostra("root@fw01", "ifconfig | grep carp:", "\n".join(l.strip() for l in p1.split("\n") if "carp" in l))
d.mostra("root@fw02", "ifconfig | grep carp:", "\n".join(l.strip() for l in p2.split("\n") if "carp" in l))
d.nota("pc01 té una sessió oberta amb un servidor d'internet. Al cap de 6 segons, fw01 s'apaga de cop")
threading.Timer(6, lambda: fw1.q.kill(9)).start()
t = d.a("pc01", "python3 eco.py", "python3 /tmp/eco.py")
mira("la sessió continua després del relleu", "no s'ha tallat" in t, t)
d.mostra("root@fw02", "ifconfig | grep carp:", "\n".join(l.strip() for l in paper(fw2).split("\n") if "carp" in l))
d.desa()
print("una baixada de 6 MB en marxa:", baixada.communicate(timeout=90)[0])
t = ping.communicate(timeout=60)[0]
print("\n".join(t.split("\n")[-4:]))
p2 = paper(fw2)
mira("fw02 ha pres el relleu", p2.count("MASTER") == 3, p2)
matriu("Només amb fw02", [("pc01", "172.16.0.10", 80, True), ("pc01", "172.16.0.10", 22, False), ("pc01", "1.1.1.1", 443, True), ("kali", "10.0.0.2", 80, True), ("kali", "10.0.0.2", 443, False)])
fw1.engega()
fw1.entra(CLAU_ROOT)
time.sleep(20)
p1, p2 = paper(fw1), paper(fw2)
mira("quan torna fw01, recupera el lloc", p1.count("MASTER") == 3 and p2.count("BACKUP") == 3, p1 + p2)
fw1.atura()
fw2.atura()
print(f"\n{len(fallades)} fallades")
sys.exit(len(fallades) > 0)
