#!/usr/bin/env python3
"""Prova tot el curs contra un OPNsense de debò. Ús: sudo python3 prova.py  (després de baixa.sh)"""
import os
import pathlib
import shutil
import sys
import time

import pexpect

from lab import CLAU_ROOT, LAB, Maquina, a, arriba, fallades, mira, serveix, sh, xarxa
from lab_php import php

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
        mira(f"{origen:6} → {ip}:{port} {'passa' if ha else 'no passa'}", arriba(origen, ip, port) == ha, fw.ordre("pfctl -sr | head -60")[1] if ha else "")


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

sh("pkill qemu-system", ok=False)
print(f"\n{len(fallades)} fallades")
sys.exit(len(fallades) > 0)
