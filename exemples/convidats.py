#!/usr/bin/env python3
"""Una xarxa de convidats: VLAN 20, DHCP, portal captiu amb vals i amplada de banda limitada.

  python3 convidats.py            la munta (es pot repetir)
  python3 convidats.py vals 5     crea 5 vals de 4 hores i els escriu
"""
import json
import sys

from opn import Opn
from zones import regles, treu

XARXA = "192.168.20"
REGLES = [
    ("CONVIDATS", "pass", "TCP/UDP", "CONVIDATS", "(self)", "53", "0", "DNS"),
    ("CONVIDATS", "pass", "TCP", "CONVIDATS", "(self)", "8000-10000", "0", "pàgina del portal"),
    ("CONVIDATS", "block", "any", "any", "XARXES_PRIVADES", "", "1", "cap xarxa de l'empresa"),
    ("CONVIDATS", "block", "any", "any", "(self)", "", "1", "ni el tallafocs"),
    ("CONVIDATS", "pass", "TCP", "CONVIDATS", "any", "PORTS_WEB", "0", "navegar"),
]


def busca(o, cami, clau, valor):
    """Torna la primera fila on clau val valor, o None."""
    return next((f for f in o.post(cami, {"current": 1, "rowCount": -1}).get("rows", []) if f.get(clau) == valor), None)


def interficie(o):
    """Crea la VLAN sobre la targeta de la LAN i li dona adreça. Torna el nom intern (opt2, opt3…)."""
    fila = busca(o, "interfaces/assignment/search_item", "descr", "CONVIDATS")
    if not fila:
        lan = busca(o, "interfaces/assignment/search_item", "identifier", "lan")
        o.afegeix("interfaces/vlan_settings/add_item", "vlan", **{"if": lan["if"], "tag": "20", "pcp": "0", "descr": "convidats"})
        o.post("interfaces/vlan_settings/reconfigure")
        targeta = busca(o, "interfaces/vlan_settings/search_item", "tag", "20")["vlanif"].split()[0]
        o.afegeix("interfaces/assignment/add_item", "interface", **{"if": targeta, "descr": "CONVIDATS", "enable": "1", "lock": "1",
                  "type4": "staticv4", "ipaddr": f"{XARXA}.1/24"})
        o.post("interfaces/assignment/reconfigure")
        fila = busca(o, "interfaces/assignment/search_item", "descr", "CONVIDATS")
    return fila["identifier"]


def dhcp(o, zona):
    generals = o.get("dnsmasq/settings/get")["dnsmasq"]["interface"]
    actives = {k for k, v in generals.items() if v.get("selected") and k} | {zona}
    o.post("dnsmasq/settings/set", {"dnsmasq": {"enable": "1", "interface": ",".join(sorted(actives))}})
    if not busca(o, "dnsmasq/settings/search_range", "start_addr", f"{XARXA}.100"):
        o.afegeix("dnsmasq/settings/add_range", "range", interface=zona, start_addr=f"{XARXA}.100", end_addr=f"{XARXA}.199", lease_time="3600")
    o.post("dnsmasq/service/reconfigure")


def limit(o, zona, mbits=5):
    """Cada convidat té el mateix màxim en cada sentit: una canonada per adreça (mask)."""
    for sentit, mascara, filtre in (("baixada", "dst-ip", {"destination": f"{XARXA}.0/24", "direction": "out"}),
                                    ("pujada", "src-ip", {"source": f"{XARXA}.0/24", "direction": "in"})):
        nom = f"convidats {sentit}"
        if not busca(o, "trafficshaper/settings/search_pipes", "description", nom):
            uuid = o.afegeix("trafficshaper/settings/add_pipe", "pipe", enabled="1", bandwidth=str(mbits), bandwidthMetric="Mbit",
                             mask=mascara, description=nom)
            o.afegeix("trafficshaper/settings/add_rule", "rule", enabled="1", sequence="1", interface=zona, proto="ip", target=uuid,
                      description=nom, **filtre)
    o.post("trafficshaper/service/reconfigure")


def portal(o, zona):
    if not busca(o, "captiveportal/settings/search_zones", "description", "Convidats"):
        o.afegeix("captiveportal/settings/add_zone", "zone", enabled="1", interfaces=zona, authservers="Vals", idletimeout="60",
                  hardtimeout="240", concurrentlogins="0", description="Convidats")
    o.post("captiveportal/service/reconfigure")


def main():
    o = Opn()
    if sys.argv[1:2] == ["vals"]:
        vals = o.post("captiveportal/voucher/generate_vouchers/Vals", {"count": int(sys.argv[2]), "validity": 4 * 3600, "expirytime": 0,
                                                                      "vouchergroup": "curs"})
        print(json.dumps([{"usuari": v["username"], "clau": v["password"]} for v in vals], indent=1))
        return
    zona = interficie(o)
    treu(o, ("CONVIDATS",))
    regles(o, [(zona, *r[1:3], zona if r[3] == "CONVIDATS" else r[3], *r[4:]) for r in REGLES], inici=300, marca="CONVIDATS")
    o.post("firewall/filter/apply")
    dhcp(o, zona)
    limit(o, zona)
    portal(o, zona)


if __name__ == "__main__":
    main()
