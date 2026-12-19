#!/usr/bin/env python3
"""Lab 1: tres zones amb el mínim permès. Deixa el tallafocs com descriu la matriu de la lliçó L4.

  OPN_URL=… OPN_CLAU=… OPN_CERT=… python3 zones.py

Es pot tornar a executar: esborra les seves regles (les que comencen per «ZONES») i les torna a fer.
"""
from opn import Opn

ALIES = [  # nom, tipus, contingut, descripció
    ("SERVIDORS_WEB", "host", "172.16.0.10", "Servidors publicats a la DMZ"),
    ("PORTS_WEB", "port", "80\n443", "HTTP i HTTPS"),
    ("XARXES_PRIVADES", "network", "10.0.0.0/8\n172.16.0.0/12\n192.168.0.0/16", "Tot el que no és internet"),
    ("ADMINISTRADORS", "host", "192.168.10.50", "Equips des d'on s'administra el tallafocs"),
]
# zona, acció, protocol, origen, destinació, port, registre, descripció. L'ordre compta: guanya la primera que encaixa.
REGLES = [
    ("lan", "pass", "TCP", "ADMINISTRADORS", "(self)", "443", "1", "administrar el tallafocs"),
    ("lan", "block", "TCP", "any", "(self)", "443", "1", "ningú més no veu l'administració"),
    ("lan", "pass", "TCP/UDP", "lan", "(self)", "53", "0", "DNS, només el del tallafocs"),
    ("lan", "pass", "ICMP", "lan", "(self)", "", "0", "ping al tallafocs"),
    ("lan", "pass", "TCP", "lan", "SERVIDORS_WEB", "PORTS_WEB", "0", "webs de la DMZ"),
    ("lan", "block", "any", "any", "XARXES_PRIVADES", "", "1", "cap altra xarxa interna"),
    ("lan", "pass", "TCP", "lan", "any", "PORTS_WEB", "0", "navegar"),
    ("opt1", "pass", "TCP/UDP", "opt1", "(self)", "53", "0", "DNS"),
    ("opt1", "block", "any", "any", "XARXES_PRIVADES", "", "1", "la DMZ no entra enlloc"),
    ("opt1", "pass", "TCP", "SERVIDORS_WEB", "any", "PORTS_WEB", "0", "actualitzacions"),
]


def alies(o):
    for nom, tipus, contingut, descripcio in ALIES:
        camps = {"enabled": "1", "name": nom, "type": tipus, "content": contingut, "description": descripcio}
        uuid = o.get(f"firewall/alias/get_alias_u_u_i_d/{nom}")
        if uuid and uuid.get("uuid"):
            o.post(f"firewall/alias/set_item/{uuid['uuid']}", {"alias": camps})
        else:
            o.post("firewall/alias/add_item", {"alias": camps})
    o.post("firewall/alias/reconfigure")


def treu(o, inicis):
    """Esborra les regles la descripció de les quals comença per algun d'aquests textos."""
    for cami in ("firewall/filter", "firewall/d_nat"):
        for r in o.post(f"{cami}/search_rule", {"current": 1, "rowCount": -1})["rows"]:
            if (r.get("description") or r.get("descr") or "").startswith(inicis):
                o.post(f"{cami}/del_rule/{r['uuid']}")


def regles(o, llista=REGLES, inici=100, marca="ZONES"):
    for i, (zona, accio, protocol, origen, desti, port, registre, text) in enumerate(llista):
        o.afegeix("firewall/filter/add_rule", "rule", enabled="1", sequence=str(inici + 10 * i), action=accio, quick="1", interface=zona,
                  direction="in", ipprotocol="inet", protocol=protocol, source_net=origen, destination_net=desti,
                  destination_port=port, log=registre, description=f"{marca} · {text}")


def publica(o):
    o.afegeix("firewall/d_nat/add_rule", "rule", disabled="0", sequence="100", interface="wan", ipprotocol="inet", protocol="tcp",
              source={"network": "any"}, destination={"network": "wanip", "port": "80"}, target="172.16.0.10",
              **{"local-port": "80", "pass": "pass", "log": "1", "descr": "ZONES · web publicat"})


def main():
    o = Opn()
    treu(o, ("ZONES",))
    alies(o)
    regles(o)                                          # primer les noves…
    publica(o)
    treu(o, ("Default allow LAN",))                    # …i després fora les que ho deixen passar tot
    print(o.post("firewall/filter/apply"))


if __name__ == "__main__":
    main()
