#!/usr/bin/env python3
"""Prova tot el curs contra un OPNsense de debò. Ús: sudo python3 prova.py  (després de baixa.sh)"""
import shutil
import sys
import time

from lab import CLAU_ROOT, LAB, Maquina, a, arriba, fallades, mira, serveix, sh, xarxa


def titol(t):
    print(f"\n########## {t}", flush=True)


titol("Xarxa i primera engegada")
xarxa()
serveix()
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

titol("API")
o = fw.api("192.168.10.1")
print(o.get("core/system/status"))
print(str(o.get("interfaces/overview/interfaces_info"))[:600])
print(str(o.post("firewall/filter/search_rule", {"show_all": "1"}))[:2500])
titol("Què passa de sèrie")
for origen, ip, port in (("pc01", "172.16.0.10", 80), ("pc01", "1.1.1.1", 443), ("web01", "1.1.1.1", 443), ("web01", "192.168.10.20", 22), ("kali", "10.0.0.2", 443), ("pc01", "192.168.10.1", 443), ("web01", "172.16.0.1", 443)):
    print(origen, ip, port, arriba(origen, ip, port))
shutil.copy(LAB / "fw01.clau", "/tmp/clau.txt")
sh("pkill qemu-system", ok=False)
sys.exit(len(fallades) > 0)
