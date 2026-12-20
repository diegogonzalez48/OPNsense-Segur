#!/usr/bin/env python3
"""Comprova l'auditor sense cap tallafocs: cada codi ha de sortir quan toca i només quan toca."""
import pathlib
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

AQUI = pathlib.Path(__file__).resolve().parent
EX = AQUI.parent / "exemples"
sys.path.insert(0, str(EX / "auditor"))
from audita import audita  # noqa: E402

BASE = """<opnsense><system><webgui><protocol>https</protocol></webgui>{sistema}</system>
<interfaces><wan><descr>WAN</descr></wan><lan><descr>LAN</descr></lan></interfaces><OPNsense>{cos}</OPNsense></opnsense>"""
OVPN = """<OpenVPN><Instances><Instance><enabled>1</enabled><role>server</role><description>x</description><verify_client_cert>{c}</verify_client_cert>
<authmode>{a}</authmode><data-ciphers>{x}</data-ciphers></Instance></Instances></OpenVPN>"""
TOTP = "<authserver><name>T</name><type>totp</type></authserver>"
DOT = "<unboundplus><dots><dot><enabled>1</enabled><type>dot</type><server>9.9.9.9</server><verify>{v}</verify></dot></dots></unboundplus>"
IDS = "<IDS><general><enabled>1</enabled></general><files><file><enabled>{f}</enabled></file></files></IDS>"
WG = "<wireguard><client><clients><client><enabled>1</enabled><name>x</name><tunneladdress>{t}</tunneladdress></client></clients></client></wireguard>"
LDAP = "<authserver><name>D</name><type>ldap</type><host>{h}</host><ldap_urltype>{t}</ldap_urltype><ldap_sync_memberof>1</ldap_sync_memberof><ldap_sync_memberof_groups>{g}</ldap_sync_memberof_groups></authserver>"
SYSLOG = "<Syslog><destinations><destination><enabled>1</enabled><transport>{t}</transport><hostname>log01</hostname></destination></destinations></Syslog>"
DDNS = "<DynDNS><accounts><account><enabled>1</enabled><hostnames>x</hostnames><force_ssl>{s}</force_ssl></account></accounts></DynDNS>"
CASOS = [  # (sistema, cos, codis que han de sortir)
    ("", "", set()),
    (TOTP, OVPN.format(c="require", a="T", x="AES-256-GCM"), set()),
    (TOTP, OVPN.format(c="none", a="T", x="AES-256-GCM"), {"V1"}),
    (TOTP, OVPN.format(c="require", a="Local Database", x="AES-256-GCM"), {"V2"}),
    (TOTP, OVPN.format(c="require", a="T", x="AES-256-GCM,AES-256-CBC"), {"V3"}),
    ("", DOT.format(v="dns.quad9.net"), set()),
    ("", DOT.format(v=""), {"S1"}),
    ("", IDS.format(f="1"), set()),
    ("", IDS.format(f="0"), {"S2"}),
    ("", WG.format(t="10.99.0.2/32"), set()),
    ("", WG.format(t="10.99.0.0/24"), {"V4"}),
    (LDAP.format(h="dc01", t="SSL - Encrypted", g="wifi"), "", set()),
    (LDAP.format(h="dc01", t="TCP - Standard", g="wifi"), "", {"C1"}),
    (LDAP.format(h="127.0.0.1", t="TCP - Standard", g="wifi"), "", set()),
    (LDAP.format(h="dc01", t="StartTLS", g=""), "", {"C2"}),
    ("", SYSLOG.format(t="tls4"), set()),
    ("", SYSLOG.format(t="udp4"), {"C3"}),
    ("", DDNS.format(s="1"), set()),
    ("", DDNS.format(s="0"), {"C4"}),
]
for sistema, cos, esperats in CASOS:
    surten = {a.codi for a in audita(ET.fromstring(BASE.format(sistema=sistema, cos=cos)))}
    assert surten == esperats, (cos, surten, esperats)

heretat = audita(ET.parse(EX / "lab2-heretat" / "heretat.xml").getroot())
assert len(heretat) == 10, len(heretat)
assert not any("$2y$" in a.que for a in heretat)
for text in ("<opnsense", "<altra/>", "<!DOCTYPE a><opnsense/>"):
    with tempfile.NamedTemporaryFile("w", suffix=".xml") as f:
        f.write(text)
        f.flush()
        r = subprocess.run([sys.executable, EX / "auditor" / "audita.py", f.name], capture_output=True)
        assert r.returncode == 2, text
print(f"L'auditor passa {len(CASOS) + 4} proves")
