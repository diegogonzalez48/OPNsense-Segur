#!/usr/bin/env python3
"""DNS segur amb Unbound: llista de bloqueig, noms interns i consultes xifrades cap a fora (DNS over TLS)."""
from convidats import busca
from opn import Opn

o = Opn()
if not busca(o, "unbound/settings/search_host_override", "hostname", "intranet"):
    o.afegeix("unbound/settings/add_host_override", "host", enabled="1", hostname="intranet", domain="empresa.lab", rr="A", server="172.16.0.10")
if not busca(o, "unbound/settings/search_dnsbl", "description", "publicitat i programari maliciós"):
    o.afegeix("unbound/settings/add_dnsbl", "blocklist", enabled="1", type="hgz012", blocklists="dolent.example",
              allowlists="", description="publicitat i programari maliciós")
for ip, nom in (("9.9.9.9", "dns.quad9.net"), ("149.112.112.112", "dns.quad9.net")):
    if not busca(o, "unbound/settings/search_forward", "server", ip):
        # verify és imprescindible: sense el nom, es xifra però no se sap amb qui es parla.
        o.afegeix("unbound/settings/add_forward", "dot", enabled="1", type="dot", server=ip, port="853", verify=nom)
o.post("unbound/settings/set", {"unbound": {"general": {"dnssec": "1"}, "advanced": {"hideidentity": "1", "hideversion": "1"}}})
print(o.post("unbound/service/reconfigure"))
print(o.post("unbound/service/dnsbl"))
