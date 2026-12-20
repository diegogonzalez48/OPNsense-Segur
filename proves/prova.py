#!/usr/bin/env python3
"""Prova tot el curs contra un OPNsense de debò. Ús: sudo python3 prova.py  (després de baixa.sh)"""
import base64
import hashlib
import hmac
import json
import os
import pathlib
import re
import struct
import subprocess
import sys
import time

from demos import ACTIU, Demo
from instal import EX, api, laboratori, matriu, tallafocs, titol
from lab import LAB, a, arriba, fallades, mira, sh
from lab_php import php
from opn import Opn

laboratori()
fw = tallafocs()
print("versió:", fw.ordre("opnsense-version -v")[1])
o = api(fw)


def captura(quan, equip=""):
    if ACTIU:
        print(sh(f"{equip} {sys.executable} {EX.parent}/proves/captures.py {quan}", ok=False, limit=600))


captura("abans")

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
r = o.get("diagnostics/firewall/log?limit=200")
prova = lambda ip, port: f"timeout 2 bash -c ': </dev/tcp/{ip}/{port}' 2>/dev/null && echo passa || echo NO passa"  # noqa: E731
d = Demo("l04-regles", "Què passa i què no, i on queda escrit")
d.nota("Des de la LAN: la web de la DMZ sí, l'SSH no")
d.a("pc01", "nc -zvw2 172.16.0.10 80", prova("172.16.0.10", 80))
d.a("pc01", "nc -zvw2 172.16.0.10 22", prova("172.16.0.10", 22))
d.nota("Des de la DMZ: ni la LAN ni el tallafocs")
d.a("web01", "nc -zvw2 192.168.10.20 445", prova("192.168.10.20", 445))
d.a("web01", "nc -zvw2 172.16.0.1 443", prova("172.16.0.1", 443))
d.nota("Des d'internet: només la web publicada")
d.a("kali", "nmap -Pn -n -p 22,80,443,3389 10.0.0.2")
d.nota("I tot el que no ha passat queda al registre")
d.a(None, "python3 mira.py blocats 8", f"python3 {EX}/mira.py blocats 8")
d.desa()
mira("el registre ensenya què s'ha blocat", any(x.get("action") == "block" and x.get("src") == "172.16.0.10" for x in r), str(r)[:400])

titol("DNS: noms interns, llista de bloqueig i DNS over TLS")
print(sh(f"python3 {EX}/dns.py", limit=300))
time.sleep(20)


def dig(nom, mes=""):
    return a("pc01", f"dig +short +time=4 +tries=2 {mes} {nom}")[1]


mira("nom intern", dig("intranet.empresa.lab") == "172.16.0.10", dig("intranet.empresa.lab"))
mira("internet es resol", dig("opnsense.org") not in ("", "0.0.0.0"), dig("opnsense.org"))
mira("domini bloquejat", dig("example.net") == "0.0.0.0", dig("example.net"))
mira("DNSSEC: rebutja una signatura falsa", "SERVFAIL" in a("pc01", "dig dnssec-failed.org")[1], a("pc01", "dig dnssec-failed.org")[1])
mira("ningú pot fer servir un altre DNS", not dig("opnsense.org", "@9.9.9.9").startswith(("1", "2", "8")), dig("opnsense.org", "@9.9.9.9"))
_, t = fw.ordre("(tcpdump -c 3 -ni vtnet1 port 853 & sleep 1; drill @127.0.0.1 docs.opnsense.org >/dev/null; sleep 5; pkill tcpdump)")
mira("les consultes surten xifrades: TCP al port 853", ".853: Flags" in t and "UDP" not in t, t)

print(fw.ordre("wc -l /var/unbound/data/dnsbl.* 2>/dev/null; ls -la /var/unbound/data; cat /var/unbound/data/dnsbl.size")[1])
d = Demo("l06-dns", "Un DNS que filtra i que surt xifrat")
d.a("pc01", "dig +short intranet.empresa.lab")
d.a("pc01", "dig +short opnsense.org")
d.nota("Un domini de la llista de bloqueig")
d.a("pc01", "dig +short example.net")
d.nota("Una signatura DNSSEC falsa")
d.a("pc01", "dig dnssec-failed.org | grep status")
d.nota("Un altre servidor DNS: el tallafocs no ho deixa passar")
d.a("pc01", "dig +short +time=2 +tries=1 @9.9.9.9 opnsense.org")
d.nota("Què es veu des de fora: només TCP al port 853, xifrat")
d.mostra("root@fw01", "tcpdump -c 3 -ni vtnet1 port 853", "\n".join(l for l in t.split("\n") if "853" in l)[:600])
d.desa()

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
captura("portal", "ip netns exec convidat")
d = Demo("l07-portal", "Un convidat que arriba a la xarxa")
d.a("convidat", "ip -br -4 addr show eth0.20")
d.nota("Encara no ha entrat: qualsevol web l'envia al portal")
d.a("convidat", "curl -si http://203.0.113.10/ | head -5")
entra = lambda clau: a("convidat", f"curl -skm 10 {portal}/api/captiveportal/access/logon/0/ --data-urlencode user={vals[0]['usuari']} --data-urlencode password={clau}")[1]  # noqa: E731
mira("un val inventat no entra", "NOT_AUTHORIZED" in entra("inventada"), entra("inventada"))
t = entra(vals[0]["clau"])
mira("amb el val, sí", '"AUTHORIZED"' in t, t)
time.sleep(3)
t = a("convidat", "curl -sm 8 http://203.0.113.10/")[1]
mira("i ja navega", t == "internet", t)
d.nota("Posa el val a la pàgina del portal, i ja navega")
d.a("convidat", "curl -s http://203.0.113.10/")
d.nota("Però la xarxa de l'empresa no hi és")
d.a("convidat", "nc -zvw2 172.16.0.10 80", prova("172.16.0.10", 80))
d.a("convidat", "nc -zvw2 192.168.10.1 443", prova("192.168.10.1", 443))
d.nota("I va limitat a 5 Mbit/s: 4 MB en uns 7 segons")
d.a("convidat", "time curl -so /dev/null http://203.0.113.10/gran")
d.desa()
mira("però no arriba a la DMZ ni a la LAN", not arriba("convidat", "172.16.0.10", 80) and not arriba("convidat", "192.168.10.20", 445))
mira("ni a l'administració", not arriba("convidat", "192.168.20.1", 443) and not arriba("convidat", "192.168.10.1", 443))
v = lambda equip: float(a(equip, "curl -sm 60 -o /dev/null -w '%{speed_download}' http://203.0.113.10/gran")[1]) * 8 / 1e6  # noqa: E731
vc, vp = v("convidat"), v("pc01")
print(f"velocitat: convidat {vc:.1f} Mbit/s, pc01 {vp:.1f} Mbit/s")
mira("el convidat va limitat a 5 Mbit/s i pc01 no", 3 < vc < 6 and vp > 20)
print(sh(f"python3 {EX}/convidats.py"))
matriu("La matriu del lab 1 es manté", MATRIU)

titol("WireGuard")
sh("umask 077; mkdir -p /etc/wireguard; cd /etc/wireguard; wg genkey > remot.key; wg pubkey < remot.key > remot.pub")
conf = sh(f"python3 {EX}/vpn.py wireguard portatil $(cat /etc/wireguard/remot.pub)")
print(re.sub(r"(PresharedKey = ).*", r"\1…", conf))
psk = re.search(r"PresharedKey = (\S+)", conf)[1]
pub = re.search(r"PublicKey = (\S+)", conf)[1]
pathlib.Path("/etc/wireguard/psk").write_text(psk)
pathlib.Path("/etc/wireguard/psk").chmod(0o600)
t = a("remot", f"ip link add wg0 type wireguard && wg set wg0 private-key /etc/wireguard/remot.key peer {pub} preshared-key /etc/wireguard/psk endpoint 10.0.0.2:51820 allowed-ips 10.99.0.1/32,172.16.0.0/24 persistent-keepalive 5 && ip addr add 10.99.0.2/32 dev wg0 && ip link set wg0 mtu 1420 up && ip route add 10.99.0.1 dev wg0 && ip route add 172.16.0.0/24 dev wg0; sleep 6; wg show wg0 latest-handshakes")[1]
mira("connexió feta", re.search(r"\t[1-9]\d+$", t), t)
print(re.sub(r"[A-Za-z0-9+/]{43}=", "(clau)", t), re.sub(r"[A-Za-z0-9+/]{43}=", "(clau)", fw.ordre("wg show")[1]))
matriu("què passa per WireGuard", [("remot", "10.99.0.1", 443, True), ("remot", "172.16.0.10", 22, True), ("remot", "172.16.0.10", 443, False), ("remot", "10.0.0.2", 443, False)])
t = a("kali", "nmap -sU -p 51820,1194 -n -Pn 10.0.0.2 | grep udp")[1]
mira("des de fora no es nota que hi és", "open " not in t, t)

d = Demo("l09-wireguard", "WireGuard: qui no té la clau no veu res")
d.nota("Des d'internet, sense clau: el port no contesta")
d.a("kali", "nmap -sU -Pn -n -p 51820 10.0.0.2 | grep udp")
d.nota("Amb la clau")
d.a("remot", "wg show wg0", "wg show wg0 | sed -E 's#[A-Za-z0-9+/]{43}=#(clau pública)#'")
d.a("remot", "nc -zvw2 172.16.0.10 22", prova("172.16.0.10", 22))
d.nota("Només el que diuen les regles de la interfície WireGuard")
d.a("remot", "nc -zvw2 172.16.0.10 443", prova("172.16.0.10", 443))
d.desa()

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
d = Demo("l10-openvpn", "OpenVPN: tres coses alhora")
print(re.sub(r"(?s)<.*", "", pathlib.Path("/tmp/anna.ovpn").read_text()))
be, t = tunel(CLAU_ANNA)
resum = lambda t: "\n".join(re.sub(r"^\S+ ", "", l)[:108] for l in t.split("\n") if re.search(r"AUTH_FAILED|Initialization Seq|Control Channel:|Data Channel: ", l))  # noqa: E731
ordre = "openvpn --config anna.ovpn"
d.nota("Té el certificat i escriu només la contrasenya")
d.mostra("remot", ordre, resum(t))
mira("només amb la contrasenya no s'entra", not be and "AUTH_FAILED" in t, t[-600:])
be, t = tunel(totp(llavor) + "dolenta")
mira("només amb el codi, tampoc", not be and "AUTH_FAILED" in t, t[-600:])
be, t = tunel(totp(llavor, -600) + CLAU_ANNA)
mira("amb un codi de fa deu minuts, tampoc", not be and "AUTH_FAILED" in t, t[-600:])
be, t = tunel(totp(llavor) + CLAU_ANNA)
d.nota("Certificat, codi del mòbil i contrasenya")
d.mostra("remot", ordre, resum(t))
d.a("remot", "curl -sk http://172.16.0.10/")
d.a("remot", "nc -zvw2 172.16.0.10 22", prova("172.16.0.10", 22))
d.desa()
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


d = Demo("l08-suricata", "Suricata: primer mira, després atura")
d.nota("Suricata només mira (IDS). Kali escaneja la web publicada")
d.a("kali", nse.replace(",http-title", ""), limit=250)
time.sleep(8)
d.a(None, "python3 mira.py alertes 4", f"python3 {EX}/mira.py alertes 4")
t = alertes()
print(len(t), sorted({str(x) for x in t})[:12])
mira("detecta l'escaneig de kali", any("Nmap" in str(x[0]) for x in t), str(t)[:500])
print(sh(f"python3 {EX}/ids.py atura", limit=400))
time.sleep(30)
d.nota("Ara pot aturar (IPS). Un navegador normal entra; l'escàner, no")
d.a("kali", "curl -s http://10.0.0.2/")
d.a("kali", "curl -sm 8 -A 'Nmap Scripting Engine' http://10.0.0.2/", "curl -sSm 8 -A 'Mozilla/5.0 (compatible; Nmap Scripting Engine; https://nmap.org/book/nse.html)' http://10.0.0.2/")
time.sleep(5)
d.a(None, "python3 mira.py alertes 4", f"python3 {EX}/mira.py alertes 4")
d.desa()
mira("la web continua oberta", a("kali", "curl -sm 8 http://10.0.0.2/")[1] == "intranet")
t = a("kali", "curl -sm 8 -A 'Mozilla/5.0 (compatible; Nmap Scripting Engine; https://nmap.org/book/nse.html)' http://10.0.0.2/")
mira("però l'escàner es queda sense resposta", t[0] != 0, str(t))
time.sleep(5)
t = alertes()
print(len(t), sorted({str(x) for x in t})[:12])
mira("i consta com a blocat", any(x[1] == "blocked" for x in t), str(t)[:500])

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

captura("despres")
fw.q.close(force=True)
print(f"\n{len(fallades)} fallades")
sys.exit(len(fallades) > 0)
