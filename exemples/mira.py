#!/usr/bin/env python3
"""Mira què està passant, en una línia per cosa.

  python3 mira.py blocats [10]     les últimes connexions que el tallafocs ha blocat
  python3 mira.py alertes [10]     les últimes alertes de Suricata, agrupades
"""
import collections
import sys

from opn import Opn


def blocats(o, quants):
    files = [f for f in o.get("diagnostics/firewall/log?limit=2000") if f.get("action") == "block"][:quants]
    for f in files:
        print(f"{f.get('__timestamp__', '')[11:19]}  {f.get('interface', ''):7} {f.get('protoname', ''):5}{f.get('src', '')} → {f.get('dst', '')}:{f.get('dstport', '-')}  "
              f"«{f.get('label', '')}»")


def alertes(o, quants):
    files = o.post("ids/service/query_alerts", {"current": 1, "rowCount": 2000, "searchPhrase": ""}).get("rows", [])
    grups = collections.Counter((f.get("alert_action", ""), f.get("src_ip", ""), f.get("alert", "")) for f in files)
    for (accio, origen, alerta), n in grups.most_common(quants):
        print(f"{n:5}  {accio:8} {origen:15} {alerta}")


if __name__ == "__main__":
    accions = {"blocats": blocats, "alertes": alertes}
    if len(sys.argv) not in (2, 3) or sys.argv[1] not in accions:
        sys.exit(__doc__)
    accions[sys.argv[1]](Opn(), int(sys.argv[2]) if len(sys.argv) == 3 else 10)
