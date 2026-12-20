#!/usr/bin/env python3
"""El playbook de l'ampliació A2: crea la política, i la segona vegada no canvia res."""
import re
import sys

from instal import EX, api, laboratori, matriu, tallafocs, titol
from lab import LAB, fallades, mira, sh
from lab_php import php

laboratori()
fw = tallafocs()
o = api(fw)
php(fw, "unset($config['interfaces']['wan']['blockpriv'], $config['interfaces']['wan']['blockbogons']);", "configctl filter reload")
sh("echo '192.168.10.1 OPNsense.internal' >> /etc/hosts")
print(sh("pip install -q --break-system-packages --ignore-installed ansible-core httpx[http2] 2>&1 | tail -2; ansible --version | head -1", limit=300))
print(sh(f"cd {EX}/ansible && ansible-galaxy collection install -r requirements.yml 2>&1 | tail -2", limit=300))
for volta in (1, 2):
    titol(f"Execució {volta}")
    t = sh(f"cd {EX}/ansible && ansible-playbook dmz.yml -e clau_api={LAB}/fw01.clau -e cert={LAB}/fw01.pem", ok=False, limit=300)
    print(t)
    canvis = re.search(r"changed=(\d+).*failed=(\d+)", t)
    mira(f"execució {volta}", bool(canvis) and canvis[2] == "0" and (canvis[1] != "0") == (volta == 1), t[-300:])
matriu("El resultat", [("web01", "1.1.1.1", 443, True), ("web01", "1.1.1.1", 80, False), ("web01", "192.168.10.20", 445, False), ("web01", "172.16.0.1", 443, False)])
if fallades:
    print(sh(f"python3 {EX}/mira.py blocats 8"), fw.ordre("pfctl -t SERVIDORS_WEB -T show; pfctl -sr | grep vtnet2; pfctl -sn; nc -zvw4 1.1.1.1 443; netstat -rn4")[1])
fw.q.close(force=True)
print(f"\n{len(fallades)} fallades")
sys.exit(len(fallades) > 0)
