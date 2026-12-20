#!/usr/bin/env python3
"""Lab 2: carrega heretat.xml en un OPNsense de debò, comprova que els errors hi són i que la solució els treu."""
import subprocess
import sys
import time

from demos import Demo
from instal import EX, api, laboratori, matriu, tallafocs, titol
from lab import CLAU_ROOT, LAB, fallades, mira, sh
from lab_php import php

L2 = EX / "lab2-heretat"


def audita(fitxer):
    r = subprocess.run([sys.executable, EX / "auditor" / "audita.py", fitxer], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


d = Demo("lab2-auditor", "L'auditor llegeix la còpia heretada")
d.a(None, "python3 audita.py heretat.xml", f"python3 {EX}/auditor/audita.py {L2}/heretat.xml")
d.desa()
laboratori()
fw = tallafocs()
titol("Es restaura la còpia heretada")
(LAB / "www" / "h.xml").write_text(   # la consola d'aquestes proves va pel port sèrie
    (L2 / "heretat.xml").read_text().replace("<system>", "<system><primaryconsole>serial</primaryconsole><serialspeed>115200</serialspeed>", 1))
print(fw.ordre("fetch -qo /conf/config.xml http://192.168.10.50:8000/h.xml && ls -l /conf/config.xml")[1])
fw.q.sendline("6")
fw.respon([(r"\[y/N\]: ", "y")])
fw.q.expect("login:", timeout=600)
fw.entra("opnsense")
mira("engega i root entra amb la contrasenya de fàbrica", True)
time.sleep(5)
matriu("Els errors, des de fora", [("kali", "10.0.0.2", 22, True), ("kali", "10.0.0.2", 80, True), ("kali", "10.0.0.2", 3389, True), ("web01", "192.168.10.20", 445, True),
                                   ("web01", "172.16.0.1", 22, True), ("pc01", "172.16.0.10", 22, True), ("pc01", "192.168.10.1", 80, True)])
print(fw.ordre("cp /conf/config.xml /tmp/c.xml; grep -c '<rule ' /tmp/c.xml; pfctl -sr | grep -E 'label \"[0-9a-f]{8}-'")[1])
php(fw, "$config['system']['webgui']['protocol'] = 'https';", "configctl webgui restart")
time.sleep(15)
o = api(fw)
(LAB / "copia.xml").write_text(o.get("core/backup/download/this"))
codi, t = audita(LAB / "copia.xml")
print(t)
mira("l'auditor troba els altres nou en una còpia de debò", codi == 1 and "\n9 avisos" in t)
titol("La solució")
print(sh(f"python3 {L2}/soluciona.py"))
php(fw, "unset($config['syslog']['nologdefaultblock'], $config['system']['ssh']['passwordauth'], $config['system']['ssh']['permitrootlogin'], $config['system']['ssh']['enabled']);",
    "configctl openssh restart; configctl filter reload")
fw.q.sendline("3")
fw.respon([(r"\[y/N\]: ", "y"), ("password: ", CLAU_ROOT), ("password: ", CLAU_ROOT)])
fw.q.expect("Enter an option: ", timeout=60)
(LAB / "copia.xml").write_text(o.get("core/backup/download/this"))
codi, t = audita(LAB / "copia.xml")
print(t)
mira("l'auditor ja no troba res", codi == 0)
matriu("I es nota", [("kali", "10.0.0.2", 22, False), ("kali", "10.0.0.2", 443, False), ("kali", "10.0.0.2", 3389, False), ("kali", "10.0.0.2", 80, True), ("web01", "192.168.10.20", 445, False),
                     ("web01", "172.16.0.1", 443, False), ("web01", "1.1.1.1", 443, True), ("pc01", "172.16.0.10", 22, False), ("pc01", "172.16.0.10", 80, True), ("pc01", "1.1.1.1", 443, True)])
fw.q.close(force=True)
print(f"\n{len(fallades)} fallades")
sys.exit(len(fallades) > 0)
