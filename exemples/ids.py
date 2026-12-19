#!/usr/bin/env python3
"""Suricata a la WAN.

  python3 ids.py detecta    només avisa (IDS)
  python3 ids.py atura      talla les connexions amb un atac (IPS)
"""
import sys

from convidats import busca
from opn import Opn

CONJUNTS = ["emerging-scan.rules", "emerging-web_server.rules", "emerging-attack_response.rules", "emerging-exploit.rules"]
CASA = "192.168.0.0/16,172.16.0.0/12,10.0.0.2/32"     # el que es protegeix: la WAN és 10.0.0.0/24 i no n'ha de formar part


def main(mode):
    o = Opn()
    for c in CONJUNTS:
        o.post(f"ids/settings/toggle_ruleset/{c}/1")
    o.post("ids/settings/set", {"ids": {"general": {"enabled": "1", "mode": {"detecta": "pcap", "atura": "netmap"}[mode],
                                                    "interfaces": "wan", "homenet": CASA, "LogPayload": "1"}}})
    vella = busca(o, "ids/settings/search_policy", "description", "atura els escanejos i els atacs")
    if vella:
        o.post(f"ids/settings/del_policy/{vella['uuid']}")
    if mode == "atura":
        o.afegeix("ids/settings/add_policy", "policy", enabled="1", prio="0", action="alert", new_action="drop",
                  description="atura els escanejos i els atacs")
    print("regles:   ", o.post("ids/service/update_rules"))
    print("servei:   ", o.post("ids/service/reconfigure"))


if __name__ == "__main__":
    if sys.argv[1:] not in (["detecta"], ["atura"]):
        sys.exit(__doc__)
    main(sys.argv[1])
