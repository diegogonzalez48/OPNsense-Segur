#!/usr/bin/env python3
"""Prova tot el curs contra un OPNsense de debò. Ús: sudo python3 prova.py  (després de baixa.sh)"""
import base64
import hashlib
import hmac
import json
import os
import pathlib
import re
import shutil
import struct
import subprocess
import sys
import time

import pexpect

from lab import CLAU_ROOT, LAB, Maquina, a, arriba, fallades, mira, serveix, sh, xarxa
from lab_php import php
from opn import Opn

EX = pathlib.Path(__file__).resolve().parent.parent / "exemples"


def titol(t):
    print(f"\n########## {t}", flush=True)


titol("Xarxa i primera engegada")
xarxa()
serveix()
PREPARAT = LAB / "preparat.qcow2"          # per no repetir la instal·lació cada vegada mentre es desenvolupa
if PREPARAT.exists():
    shutil.copy(PREPARAT, LAB / "fw01.qcow2")
    fw = Maquina("fw01", LAB / "fw01.qcow2")
    fw.engega()
    fw.entra(CLAU_ROOT)
else:
    shutil.copy(LAB / "base.qcow2", LAB / "fw01.qcow2")
    fw = Maquina("fw01", LAB / "fw01.qcow2")
    t = time.time()
    fw.engega()
    print(f"engega en {time.time() - t:.0f} s")
    fw.entra()

    titol("Consola: contrasenya, interfícies i adreces")
    fw.q.sendline("3")
    fw.respon([(r"\[y/N\]: ", "y"), ("password: ", CLAU_ROOT), ("password: ", CLAU_ROOT)])
    fw.q.expect("Enter an option: ", timeout=60)
    fw.q.sendline("1")
    for _ in range(14):
        i = fw.q.expect([r"LAGGs now\? \[y/N\]: ", r"VLANs now\? \[y/N\]: ", r"WAN interface name[^:]*: ", r"LAN interface name[^:]*: ",
                         r"Optional interface 1 name[^:]*: ", r"Optional interface 2 name[^:]*: ", r"proceed\? \[y/N\]: ", "Enter an option: "])
        if i == 7:
            break
        fw.q.sendline(["n", "n", "vtnet1", "vtnet0", "vtnet2", "", "y"][i])
    fw.q.sendline("2")
    fw.q.expect("number of the interface to configure: ")
    print(fw.q.before[-400:])
    fw.q.sendline("")
    fw.q.expect("Enter an option: ")
    ordre = {"LAN": 1, "OPT1": 2, "WAN": 3}
    fw.adreca(ordre["LAN"], "192.168.10.1", 24, dhcp=("192.168.10.100", "192.168.10.199"))
    fw.adreca(ordre["OPT1"], "172.16.0.1", 24)
    fw.adreca(ordre["WAN"], "10.0.0.2", 24, passarella="10.0.0.1")
    print(fw.ordre("ifconfig | grep -E '^vt|inet '; netstat -rn4 | head; host -t A pkg.opnsense.org")[1])

    titol("Actualitzar fins a l'última 26.7")
    t = time.time()
    print(fw.ordre("opnsense-version; opnsense-update -bkp 2>&1 | tail -n 5", 900)[1])
    fw.q.sendline("6")
    fw.respon([(r"\[y/N\]: ", "y")])
    fw.q.expect("login:", timeout=600)
    fw.entra(CLAU_ROOT)
    print(fw.ordre("opnsense-version; opnsense-version kernel; uname -r; openssl version")[1], f"({time.time() - t:.0f} s)")
    fw.q.sendline("5")
    fw.respon([(r"\[y/N\]: ", "y")])
    fw.q.expect(pexpect.EOF, timeout=180)
    shutil.copy(LAB / "fw01.qcow2", PREPARAT)
    fw.engega()
    fw.entra(CLAU_ROOT)
version = fw.ordre("opnsense-version -v")[1]
print("versió:", version)

titol("API i interfícies")
o = fw.api("192.168.10.1")
os.environ.update(OPN_URL="https://192.168.10.1", OPN_CLAU=str(LAB / "fw01.clau"), OPN_CERT=str(LAB / "fw01.pem"))
a("web01", "mkdir -p /tmp/www; echo intranet > /tmp/www/index.html; cd /tmp/www; for p in 80 443 22; do (python3 -m http.server $p >/dev/null 2>&1 &) ; done")
a("pc01", "for p in 22 445; do (python3 -m http.server $p --directory /tmp/www >/dev/null 2>&1 &) ; done")
time.sleep(1)


def matriu(nom, files):
    titol(nom)
    for origen, ip, port, ha in files:
        mira(f"{origen:6} → {ip}:{port} {'passa' if ha else 'no passa'}", arriba(origen, ip, port) == ha, fw.ordre("pfctl -sr | grep -v ipv6-icmp | tail -n +22; ifconfig | grep -A6 '^wg\\|^ovpn'; wg show")[1] if ha else "")


matriu("Què passa de sèrie", [("pc01", "172.16.0.10", 80, True), ("pc01", "172.16.0.10", 22, True), ("pc01", "1.1.1.1", 443, True), ("pc01", "192.168.10.1", 443, True),
       ("web01", "1.1.1.1", 443, False), ("web01", "192.168.10.20", 445, False), ("web01", "172.16.0.1", 443, False), ("kali", "10.0.0.2", 443, False)])

titol("Interfícies: nom de la DMZ i xarxes privades a la WAN")
php(fw, """$config['interfaces']['opt1']['descr'] = 'DMZ'; unset($config['interfaces']['wan']['blockpriv'], $config['interfaces']['wan']['blockbogons']);
$config['system']['hostname'] = 'fw01'; $config['system']['domain'] = 'empresa.lab';""", "configctl filter reload")
print(sh(f"python3 {EX}/zones.py"))
MATRIU = [("pc01", "172.16.0.10", 80, True), ("pc01", "172.16.0.10", 443, True), ("pc01", "172.16.0.10", 22, False), ("pc01", "1.1.1.1", 443, True),
          ("pc01", "1.1.1.1", 853, False), ("pc01", "192.168.10.1", 53, True), ("pc01", "10.0.0.1", 22, False),
          ("web01", "1.1.1.1", 443, True), ("web01", "192.168.10.20", 445, False), ("web01", "172.16.0.1", 443, False), ("web01", "10.0.0.50", 22, False),
          ("kali", "10.0.0.2", 80, True), ("kali", "10.0.0.2", 443, False), ("kali", "10.0.0.2", 22, False)]
matriu("Lab 1 · tres zones", MATRIU)
print(sh(f"python3 {EX}/zones.py"))
n = len([r for r in o.post("firewall/filter/search_rule", {"current": 1, "rowCount": -1})["rows"] if r["description"].startswith("ZONES")])
mira("executar-ho dues vegades no repeteix regles", n == 10, str(n))
mira("pc01 encara veu l'administració: hi ha la regla contra bloquejos", arriba("pc01", "192.168.10.1", 443))
php(fw, "$config['system']['webgui']['noantilockout'] = true;", "configctl filter reload")
mira("sense aquella regla, pc01 ja no la veu", not arriba("pc01", "192.168.10.1", 443))
mira("i l'equip d'administració, sí", "system" in str(o.get("core/system/status")))
r = o.post("diagnostics/firewall/log", {}) if False else o.get("diagnostics/firewall/log?limit=200")
mira("el registre ensenya què s'ha blocat", any(x.get("action") == "block" and x.get("src") == "172.16.0.10" for x in r), str(r)[:400])

titol("DNS: noms interns, llista de bloqueig i DNS over TLS")
print(sh(f"python3 {EX}/dns.py", limit=300))
time.sleep(20)


def dig(nom, mes=""):
    return a("pc01", f"dig +short +time=4 +tries=2 {mes} {nom}")[1]


mira("nom intern", dig("intranet.empresa.lab") == "172.16.0.10", dig("intranet.empresa.lab"))
mira("internet es resol", dig("opnsense.org") not in ("", "0.0.0.0"), dig("opnsense.org"))
mira("domini bloquejat", dig("dolent.example") == "0.0.0.0", dig("dolent.example"))
mira("DNSSEC: rebutja una signatura falsa", "SERVFAIL" in a("pc01", "dig dnssec-failed.org")[1], a("pc01", "dig dnssec-failed.org")[1])
mira("ningú pot fer servir un altre DNS", not dig("opnsense.org", "@9.9.9.9").startswith(("1", "2", "8")), dig("opnsense.org", "@9.9.9.9"))
_, t = fw.ordre("(tcpdump -c 3 -ni vtnet1 port 853 & sleep 1; drill @127.0.0.1 docs.opnsense.org >/dev/null; sleep 5; pkill tcpdump)")
mira("les consultes surten xifrades: TCP al port 853", ".853: Flags" in t and "UDP" not in t, t)

titol("Convidats: VLAN, DHCP, portal captiu i límit de velocitat")
php(fw, "$config['system']['authserver'][] = ['refid' => uniqid(), 'type' => 'voucher', 'name' => 'Vals', 'usernameLength' => '6', 'passwordLength' => '8', 'simplePasswords' => '1'];")
print(sh(f"python3 {EX}/convidats.py"))
sh("ip addr add 203.0.113.10/32 dev lo; mkdir -p /tmp/internet; echo internet > /tmp/internet/index.html; head -c 4000000 /dev/zero > /tmp/internet/gran; "
   "cd /tmp/internet; (python3 -m http.server 80 --bind 203.0.113.10 >/dev/null 2>&1 &)")
sh("ip netns add convidat; ip link add v-convidat type veth peer name eth0 netns convidat; ip link set v-convidat master br-lan up; ethtool -K v-convidat tx off >/dev/null; "
   "ip netns exec convidat ethtool -K eth0 tx off; ip -n convidat link set lo up; ip -n convidat link set eth0 up; ip -n convidat link add link eth0 name eth0.20 type vlan id 20; ip -n convidat link set eth0.20 up")
pathlib.Path("/tmp/udhcpc.sh").write_text("#!/bin/sh\n[ \"$1\" = bound ] && { ip addr add $ip/24 dev $interface; ip route add default via $router; echo \"$ip $router $dns\"; }\nexit 0\n")
t = a("convidat", "chmod +x /tmp/udhcpc.sh; busybox udhcpc -i eth0.20 -n -q -t 8 -s /tmp/udhcpc.sh")[1]
mira("el convidat rep adreça per DHCP", "192.168.20.1" in t, t)
t = a("convidat", "curl -sm 8 -i http://203.0.113.10/")[1]
mira("sense val, se l'envia al portal", "302" in t.split("\n")[0] and "192.168.20.1" in t, t[:400])
vals = json.loads(sh(f"python3 {EX}/convidats.py vals 1"))
adreca = re.search(r"https?://[^/\s]+", t)
portal = adreca[0] if adreca else "http://192.168.20.1:8000"
entra = lambda clau: a("convidat", f"curl -skm 10 {portal}/api/captiveportal/access/logon/0/ --data-urlencode user={vals[0]['usuari']} --data-urlencode password={clau}")[1]  # noqa: E731
mira("un val inventat no entra", "NOT_AUTHORIZED" in entra("inventada"), entra("inventada"))
t = entra(vals[0]["clau"])
mira("amb el val, sí", '"AUTHORIZED"' in t, t)
time.sleep(3)
t = a("convidat", "curl -sm 8 http://203.0.113.10/")[1]
mira("i ja navega", t == "internet", t)
mira("però no arriba a la DMZ ni a la LAN", not arriba("convidat", "172.16.0.10", 80) and not arriba("convidat", "192.168.10.20", 445))
mira("ni a l'administració", not arriba("convidat", "192.168.20.1", 443) and not arriba("convidat", "192.168.10.1", 443))
v = lambda equip: float(a(equip, "curl -sm 60 -o /dev/null -w '%{speed_download}' http://203.0.113.10/gran")[1]) * 8 / 1e6  # noqa: E731
vc, vp = v("convidat"), v("pc01")
print(f"velocitat: convidat {vc:.1f} Mbit/s, pc01 {vp:.1f} Mbit/s")
mira("el convidat va limitat a 5 Mbit/s i pc01 no", 3 < vc < 6 and vp > 20)
print(sh(f"python3 {EX}/convidats.py"))
matriu("La matriu del lab 1 es manté", MATRIU)

titol("WireGuard")
sh("umask 077; cd /tmp; wg genkey > remot.key; wg pubkey < remot.key > remot.pub")
conf = sh(f"python3 {EX}/vpn.py wireguard portatil $(cat /tmp/remot.pub)")
print(re.sub(r"(PresharedKey = ).*", r"\1…", conf))
psk = re.search(r"PresharedKey = (\S+)", conf)[1]
pub = re.search(r"PublicKey = (\S+)", conf)[1]
pathlib.Path("/tmp/psk").write_text(psk)
pathlib.Path("/tmp/psk").chmod(0o600)
t = a("remot", f"ip link add wg0 type wireguard && wg set wg0 private-key /tmp/remot.key peer {pub} preshared-key /tmp/psk endpoint 10.0.0.2:51820 allowed-ips 10.99.0.1/32,172.16.0.0/24 persistent-keepalive 5 && ip addr add 10.99.0.2/32 dev wg0 && ip link set wg0 mtu 1420 up && ip route add 10.99.0.1 dev wg0 && ip route add 172.16.0.0/24 dev wg0; sleep 6; wg show wg0 latest-handshakes")[1]
mira("connexió feta", t.split()[-1:] not in ([], ["0"]), t)
matriu("què passa per WireGuard", [("remot", "10.99.0.1", 443, True), ("remot", "172.16.0.10", 22, True), ("remot", "172.16.0.10", 443, False), ("remot", "10.0.0.2", 443, False)])
t = a("kali", "nmap -sU -p 51820,1194 -n -Pn 10.0.0.2 | grep udp")[1]
mira("des de fora no es nota que hi és", "open " not in t, t)

titol("OpenVPN amb certificat i doble factor")
php(fw, "$config['system']['authserver'][] = ['refid' => uniqid(), 'type' => 'totp', 'name' => 'Local TOTP', 'otpLength' => '6'];")
llavor = o.get("auth/user/new_otp_seed")["seed"]
CLAU_ANNA = "Sense-Valor-Anna-2026"
o.afegeix("auth/user/add", "user", name="anna", password=CLAU_ANNA, otp_seed=llavor, descr="Anna (teletreball)", scope="user")
os.chdir("/tmp")
print(sh(f"python3 {EX}/vpn.py openvpn anna"))


def totp(llavor, desfas=0):
    k = base64.b32decode(llavor + "=" * (-len(llavor) % 8))
    h = hmac.new(k, struct.pack(">Q", int(time.time() + desfas) // 30), hashlib.sha1).digest()
    n = h[-1] & 15
    return f"{(struct.unpack('>I', h[n:n + 4])[0] & 0x7FFFFFFF) % 10**6:06d}"


def tunel(clau, usuari="anna", fitxer="/tmp/anna.ovpn"):
    """Prova d'entrar. Torna (connectat, registre)."""
    a("remot", "pkill -x openvpn; sleep 1; rm -f /tmp/ov.log")
    c = pathlib.Path("/tmp/cred")
    c.touch(mode=0o600)
    c.write_text(f"{usuari}\n{clau}\n")
    subprocess.Popen(["ip", "netns", "exec", "remot", "openvpn", "--config", fitxer, "--auth-user-pass", "/tmp/cred", "--log", "/tmp/ov.log", "--connect-retry-max", "1"])
    for _ in range(25):
        time.sleep(1)
        t = pathlib.Path("/tmp/ov.log").read_text() if pathlib.Path("/tmp/ov.log").exists() else ""
        if "Initialization Sequence Completed" in t:
            return True, t
        if "AUTH_FAILED" in t or "Exiting" in t:
            return False, t
    return False, t


a("remot", "ip link del wg0")
print(re.sub(r"(?s)<.*", "", pathlib.Path("/tmp/anna.ovpn").read_text()))
be, t = tunel(CLAU_ANNA)
mira("només amb la contrasenya no s'entra", not be and "AUTH_FAILED" in t, t[-600:])
be, t = tunel(totp(llavor) + "dolenta")
mira("només amb el codi, tampoc", not be and "AUTH_FAILED" in t, t[-600:])
be, t = tunel(totp(llavor, -600) + CLAU_ANNA)
mira("amb un codi de fa deu minuts, tampoc", not be and "AUTH_FAILED" in t, t[-600:])
be, t = tunel(totp(llavor) + CLAU_ANNA)
mira("codi i contrasenya: connectat", be, t[-1500:])
print("\n".join(l for l in t.split("\n") if "Data Channel" in l or "Control Channel" in l))
matriu("què passa per OpenVPN", [("remot", "172.16.0.10", 443, True), ("remot", "172.16.0.10", 22, False), ("remot", "192.168.10.20", 445, False), ("remot", "10.98.0.1", 443, False)])
a("remot", "pkill -x openvpn")

titol("Suricata")
nse = "nmap -n -Pn -p 80 --script http-enum,http-title 10.0.0.2"
print(sh(f"python3 {EX}/ids.py detecta", limit=400))
time.sleep(25)


def alertes(text=""):
    return [(x.get("alert"), x.get("alert_action"), x.get("src_ip")) for x in o.post("ids/service/query_alerts", {"current": 1, "rowCount": 500, "searchPhrase": text}).get("rows", [])]


a("kali", nse, limit=200)
time.sleep(8)
t = alertes()
print(len(t), sorted({str(x) for x in t})[:12])
mira("detecta l'escaneig de kali", any("Nmap" in str(x[0]) for x in t), str(t)[:500])
print(sh(f"python3 {EX}/ids.py atura", limit=400))
time.sleep(30)
mira("la web continua oberta", a("kali", "curl -sm 8 http://10.0.0.2/")[1] == "intranet")
t = a("kali", "curl -sm 8 -A 'Mozilla/5.0 (compatible; Nmap Scripting Engine; https://nmap.org/book/nse.html)' http://10.0.0.2/")
mira("però l'escàner es queda sense resposta", t[0] != 0, str(t))
time.sleep(5)
t = alertes()
print(len(t), sorted({str(x) for x in t})[:12])
mira("i consta com a blocat", any(x[1] == "blocked" for x in t), str(t)[:500])
print(fw.ordre("ps ax | grep -c '[s]uricata'; tail -5 /var/log/suricata/latest.log; ls -la /var/log/suricata; top -b -o res | head -14")[1])

titol("Usuaris amb els permisos justos")
o.afegeix("auth/user/add", "user", name="suport", password="Sense-Valor-Suport-2026", scope="user", priv="page-diagnostics-logs-firewall-dynamic", descr="Suport: només mira el registre")
k = o.post("auth/user/add_api_key/suport")
f = LAB / "suport.clau"
f.touch(mode=0o600)
f.write_text(f"key={k['key']}\nsecret={k['secret']}\n")
s = Opn("https://192.168.10.1", f, LAB / "fw01.pem")
mira("suport veu el registre", isinstance(s.get("diagnostics/firewall/log?limit=5"), list))
for cami in ("firewall/filter/search_rule", "core/backup/providers", "auth/user/search"):
    try:
        s.post(cami)
        be = False
    except RuntimeError as e:
        be = " 403 " in str(e)
    mira(f"suport no pot fer servir {cami}", be)

sh("pkill qemu-system", ok=False)
print(f"\n{len(fallades)} fallades")
sys.exit(len(fallades) > 0)
