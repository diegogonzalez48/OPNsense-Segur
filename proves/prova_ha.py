#!/usr/bin/env python3
"""Alta disponibilitat amb dos OPNsense de debò: s'apaga el principal de cop i es mira què en queda."""
import subprocess
import sys
import time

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
time.sleep(15)


def paper(fw):
    return fw.ordre("ifconfig | grep 'carp:'; pfctl -si | grep -i 'current entries'")[1]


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

titol("Es talla la corrent de fw01 enmig d'una baixada")
baixada = subprocess.Popen(["ip", "netns", "exec", "pc01", "curl", "-s", "-m", "75", "--limit-rate", "200k", "-o", "/tmp/rebut", "-w", "%{http_code} %{size_download} %{local_port}", "http://203.0.113.10/gran"],
                           stdout=subprocess.PIPE, text=True)
ping = subprocess.Popen(["ip", "netns", "exec", "pc01", "ping", "-i", "0.2", "-w", "25", "192.168.10.1"], stdout=subprocess.PIPE, text=True)
time.sleep(6)
s1, s2 = fw1.ordre("pfctl -ss | grep 203.0.113.10")[1], fw2.ordre("pfctl -ss | grep 203.0.113.10")[1]
print(s1, "\n---\n", s2)
mira("fw02 ja coneix la connexió", "203.0.113.10:80" in s2, s2)
fw1.q.kill(9)
time.sleep(8)
print(paper(fw2), fw2.ordre("pfctl -ss -vv | grep -A3 203.0.113.10; timeout 3 tcpdump -c 12 -ni vtnet1 host 203.0.113.10; timeout 3 tcpdump -c 12 -ni vtnet0 host 203.0.113.10")[1], sh("bridge fdb show | grep 00:00:5e; ip neigh"))
t = baixada.communicate(timeout=90)[0]
mira("la baixada acaba sencera", t.startswith("200 6000000"), t)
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
fw1.q.close(force=True)
fw2.q.close(force=True)
print(f"\n{len(fallades)} fallades")
sys.exit(len(fallades) > 0)
