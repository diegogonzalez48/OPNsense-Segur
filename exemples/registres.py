#!/usr/bin/env python3
"""Envia els registres (per TLS) i el NetFlow a log01, i engega les mètriques per a Prometheus.

  python3 registres.py log01.empresa.lab 192.168.10.50

Abans: a System ‣ Trust, importa ca.crt (Authorities) i fw01.crt amb la seva clau (Certificates) amb el nom «fw01 registres»,
i instal·la el connector os-node_exporter.
"""
import sys

from convidats import busca
from opn import Opn
from zones import regles, treu


def main(nom, adreca):
    o = Opn()
    if not busca(o, "unbound/settings/search_host_override", "server", adreca):
        equip, domini = nom.split(".", 1)
        o.afegeix("unbound/settings/add_host_override", "host", enabled="1", hostname=equip, domain=domini, rr="A", server=adreca)
        o.post("unbound/service/reconfigure")
    # Amb TLS cal el nom, no l'adreça: és el que hi ha al certificat.
    if not busca(o, "syslog/settings/search_destinations", "description", "log01"):
        cert = busca(o, "trust/cert/search", "descr", "fw01 registres")
        if not cert:
            sys.exit("Falta el certificat «fw01 registres» a System ‣ Trust ‣ Certificates")
        o.afegeix("syslog/settings/add_destination", "destination", enabled="1", transport="tls4", hostname=nom, port="6514", rfc5424="1",
                  certificate=cert["refid"], description="log01")
    o.post("syslog/service/reconfigure")
    # La versió 5, i no la 9: FreeBSD hi posa dos comptadors, goflow2 es queda amb el que val zero i sembla que ningú no gasti res.
    o.post("diagnostics/netflow/setconfig", {"netflow": {"capture": {"interfaces": "lan,opt1,wan", "egress_only": "wan", "version": "v5", "targets": f"{adreca}:2055"},
                                                         "collect": {"enable": "1"}, "activeTimeout": "60", "inactiveTimeout": "15"}})
    o.post("diagnostics/netflow/reconfigure")
    o.post("nodeexporter/general/set", {"general": {"enabled": "1", "listenaddress": "192.168.10.1", "listenport": "9100",
                                                   "cpu": "1", "meminfo": "1", "netdev": "1", "filesystem": "1", "loadavg": "1"}})
    o.post("nodeexporter/service/reconfigure")
    treu(o, ("REGISTRES",))
    regles(o, [("lan", "pass", "TCP", adreca, "(self)", "9100", "0", "només log01 llegeix les mètriques")], inici=50, marca="REGISTRES")
    o.post("firewall/filter/apply")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
