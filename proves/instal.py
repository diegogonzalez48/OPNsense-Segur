"""Instal·la OPNsense per la consola, com una persona, i l'actualitza. Només una vegada: després es fa servir la còpia."""
import os
import pathlib
import shutil
import subprocess
import sys
import time

import pexpect

from demos import Cinta, Demo
from lab import CLAU_ROOT, LAB, Maquina, a, arriba, mira, serveix, sh, xarxa

EX = pathlib.Path(__file__).resolve().parent.parent / "exemples"
PREPARAT = LAB / "preparat.qcow2"


def titol(t):
    print(f"\n########## {t}", flush=True)


def prepara():
    shutil.copy(LAB / "base.qcow2", LAB / "fw01.qcow2")
    fw = Maquina("fw01", LAB / "fw01.qcow2")
    t = time.time()
    titol("Primera engegada")
    fw.engega()
    print(f"engega en {time.time() - t:.0f} s")
    cinta = fw.q.logfile_read = Cinta(fw.q.logfile_read)
    cinta.grava = True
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
    cinta.grava = False
    d = Demo("l01-consola", "Primera configuració per la consola", files=40, columnes=120)
    cinta.a_demo(d)
    d.desa()
    print(fw.ordre("ifconfig | grep -E '^vt|inet '; netstat -rn4 | head; host -t A pkg.opnsense.org")[1])

    titol("Actualitzar fins a l'última 26.7")
    t = time.time()
    surt(fw)
    print(fw.ordre("opnsense-version; opnsense-update -bkp 2>&1 | tail -n 5", 900)[1])
    if "26.7 " in fw.ordre("opnsense-version")[1] + " ":
        sys.exit("No s'ha pogut actualitzar")
    fw.q.sendline("6")
    fw.respon([(r"\[y/N\]: ", "y")])
    fw.q.expect("login:", timeout=600)
    fw.entra(CLAU_ROOT)
    print(fw.ordre("opnsense-version; opnsense-version kernel; uname -r; openssl version")[1], f"({time.time() - t:.0f} s)")
    fw.q.sendline("5")
    fw.respon([(r"\[y/N\]: ", "y")])
    fw.q.expect(pexpect.EOF, timeout=180)
    shutil.copy(LAB / "fw01.qcow2", PREPARAT)


def laboratori():
    """Munta la xarxa, deixa llesta la còpia preparada i posa serveis als equips."""
    xarxa()
    serveix()
    if not arriba("kali", "1.1.1.1", 443):      # sense internet no hi ha ni actualitzacions ni llistes
        print("El laboratori no surt a internet:", sh("ip -br addr; ip route; sysctl net.ipv4.ip_forward; iptables -S FORWARD; iptables -t nat -S POSTROUTING; nft list ruleset | head -80", ok=False))
    if not PREPARAT.exists():
        prepara()
    a("web01", "mkdir -p /tmp/www; echo intranet > /tmp/www/index.html; cd /tmp/www; for p in 80 443 22; do (python3 -m http.server $p >/dev/null 2>&1 &) ; done")
    a("pc01", "for p in 22 445 3389; do (python3 -m http.server $p --directory /tmp/www >/dev/null 2>&1 &) ; done")


def tallafocs(nom="fw01", zones=("lan", "wan", "dmz")):
    """Engega una màquina nova a partir de la còpia preparada."""
    shutil.copy(PREPARAT, LAB / f"{nom}.qcow2")
    fw = Maquina(nom, LAB / f"{nom}.qcow2", zones)
    fw.engega()
    fw.entra(CLAU_ROOT)
    surt(fw)
    return fw


def surt(fw):
    """Si el tallafocs no arriba a internet, ensenya per què: les proves que en depenen fallaran."""
    for intent in range(6):
        if fw.ordre("nc -zw4 1.1.1.1 443")[0] == 0:
            return
        print(f"{fw.nom} encara no surt a internet ({intent + 1})")
        time.sleep(5)
    eco = subprocess.Popen("timeout 12 tcpdump -nli any -c 30 host 1.1.1.1 2>&1", shell=True, stdout=subprocess.PIPE, text=True)
    time.sleep(1)
    print(fw.ordre("netstat -rn4; ping -c2 10.0.0.1; nc -zvw4 1.1.1.1 443")[1], eco.communicate()[0], sh("ip -br addr; ip route; ip neigh; iptables -S FORWARD; iptables -t nat -S; conntrack -L 2>/dev/null | grep 1.1.1.1", ok=False), sep="\n")


def api(fw, ip="192.168.10.1"):
    o = fw.api(ip)
    os.environ.update(OPN_URL=f"https://{ip}", OPN_CLAU=str(LAB / f"{fw.nom}.clau"), OPN_CERT=str(LAB / f"{fw.nom}.pem"))
    return o


def matriu(nom, files):
    titol(nom)
    for origen, ip, port, ha in files:
        mira(f"{origen:6} → {ip}:{port} {'passa' if ha else 'no passa'}", arriba(origen, ip, port) == ha)
