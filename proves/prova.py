#!/usr/bin/env python3
"""Prova tot el curs contra un OPNsense de debò. Ús: sudo python3 prova.py  (després de baixa.sh)"""
import shutil
import sys
import time

from lab import CLAU_ROOT, LAB, Maquina, a, arriba, fallades, mira, sh, xarxa


def titol(t):
    print(f"\n########## {t}", flush=True)


titol("Xarxa i primera engegada")
xarxa()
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
print(fw.ordre("ifconfig | grep -E '^vt|inet '")[1])
fw.q.sendline("2")
time.sleep(2)
fw.q.expect("number: ")
print(fw.q.before)
sh("pkill qemu-system", ok=False)
sys.exit(len(fallades) > 0)
