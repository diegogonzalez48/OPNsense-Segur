#!/usr/bin/env python3
"""Alta disponibilitat: dos tallafocs, adreces compartides (CARP), estats sincronitzats (pfsync) i una sola configuració.

  python3 ha.py reserva      s'executa primer contra fw02 (10.255.255.2)
  python3 ha.py principal    després contra fw01 (10.255.255.1), i li passa tota la configuració a fw02

OPN_SYNC és un fitxer (600) amb dues línies: la contrasenya de root de fw02 i una clau inventada per a CARP.
"""
import os
import pathlib
import sys

from convidats import busca
from opn import Opn

VIRTUALS = [("lan", "192.168.10.1/24", "1"), ("wan", "10.0.0.2/24", "2"), ("opt1", "172.16.0.1/24", "3")]
SERVEIS = ["aliases", "rules", "nat", "virtualip", "dnsresolver", "users", "authservers", "certs", "suricata", "wireguard", "openvpn", "shaper"]


def sincronia(o, company, **camps):
    """La xarxa SYNC (opt2) és un cable entre els dos: només hi parlen ells."""
    if not busca(o, "firewall/filter/search_rule", "description", "HA · entre tallafocs"):
        o.afegeix("firewall/filter/add_rule", "rule", enabled="1", sequence="10", action="pass", quick="1", interface="opt2", direction="in",
                  ipprotocol="inet", protocol="any", source_net="opt2", destination_net="(self)", description="HA · entre tallafocs")
    # Aquest mode no es passa d'un a l'altre: s'ha de posar als dos.
    o.post("firewall/filter/set", {"filter": {"general": {"snat_mode": "hybrid"}}})
    o.post("firewall/filter/apply")
    o.post("core/hasync/set", {"hasync": {"pfsyncinterface": "opt2", "pfsyncpeerip": company, "pfsyncversion": "1500", **camps}})
    o.post("core/hasync/reconfigure")


def principal(o):
    clau_root, clau_carp = pathlib.Path(os.environ["OPN_SYNC"]).read_text().split("\n")[:2]
    sincronia(o, "10.255.255.2", synchronizetoip="10.255.255.2", username="root", password=clau_root, syncitems=",".join(SERVEIS))
    for zona, adreca, vhid in VIRTUALS:
        if not busca(o, "interfaces/vip_settings/search_item", "vhid", vhid):
            o.afegeix("interfaces/vip_settings/add_item", "vip", interface=zona, mode="carp", subnet=adreca.split("/")[0], subnet_bits=adreca.split("/")[1],
                      vhid=vhid, password=clau_carp, advbase="1", advskew="0", descr=f"HA {zona}")
    o.post("interfaces/vip_settings/reconfigure")
    # La sortida a internet també ha de fer servir l'adreça compartida: si no, les connexions moren amb fw01.
    if not busca(o, "firewall/source_nat/search_rule", "description", "HA · sortida"):
        for i, zona in enumerate(("lan", "opt1")):
            o.afegeix("firewall/source_nat/add_rule", "rule", enabled="1", sequence=str(100 + i), interface="wan", ipprotocol="inet", protocol="any",
                      source_net=zona, destination_net="any", target="10.0.0.2", description="HA · sortida")
    o.post("firewall/filter/apply")
    print(o.post("core/hasync_status/restart_all"))


if __name__ == "__main__":
    if sys.argv[1:] == ["reserva"]:
        sincronia(Opn(), "10.255.255.1")
    elif sys.argv[1:] == ["principal"]:
        principal(Opn())
    else:
        sys.exit(__doc__)
