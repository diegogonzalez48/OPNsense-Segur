#!/usr/bin/env python3
"""Accés remot: WireGuard per als administradors, OpenVPN amb certificat i doble factor per a la resta.

  python3 vpn.py wireguard portatil CLAU_PUBLICA     dona d'alta un client i escriu la seva configuració (sense clau privada)
  python3 vpn.py openvpn   anna                      crea CA, servidor i certificat si cal, i desa anna.ovpn (permisos 600)

Abans d'OpenVPN cal crear, al web, el servidor d'autenticació «Local TOTP» (System ‣ Access ‣ Servers) i l'usuari.
"""
import base64
import os
import pathlib
import sys

from convidats import busca
from opn import Opn
from zones import regles, treu

WAN = "10.0.0.2"
REGLES_WG = [("wan", "pass", "UDP", "any", "wanip", "51820", "1", "WireGuard"),
             ("wireguard", "pass", "TCP", "10.99.0.0/24", "(self)", "443", "1", "administrar el tallafocs"),
             ("wireguard", "pass", "TCP", "10.99.0.0/24", "SERVIDORS_WEB", "22", "1", "SSH als servidors")]
REGLES_OV = [("wan", "pass", "UDP", "any", "wanip", "1194", "1", "OpenVPN"),
             ("openvpn", "pass", "TCP", "10.98.0.0/24", "SERVIDORS_WEB", "PORTS_WEB", "1", "teletreball: només les webs")]


def wireguard(o, nom, publica):
    servidor = busca(o, "wireguard/server/search_server", "name", "administradors")
    if not servidor:
        claus = o.get("wireguard/server/key_pair")
        o.afegeix("wireguard/server/add_server", "server", enabled="1", name="administradors", pubkey=claus["pubkey"], privkey=claus["privkey"],
                  port="51820", tunneladdress="10.99.0.1/24")
        servidor = busca(o, "wireguard/server/search_server", "name", "administradors")
    fets = o.post("wireguard/client/search_client", {"current": 1, "rowCount": -1})["rows"]
    client = next((c for c in fets if c["name"] == nom), None)
    if not client:
        ocupades = {int(c["tunneladdress"].split("/")[0].rsplit(".", 1)[1]) for c in fets}
        adreca = f"10.99.0.{min(set(range(2, 255)) - ocupades)}"
        psk = o.get("wireguard/client/psk")["psk"]
        o.afegeix("wireguard/client/add_client", "client", enabled="1", name=nom, pubkey=publica, psk=psk, tunneladdress=f"{adreca}/32",
                  servers=servidor["uuid"])
    else:
        adreca = client["tunneladdress"].split("/")[0]
        psk = o.get(f"wireguard/client/get_client/{client['uuid']}")["client"]["psk"]
    o.post("wireguard/general/set", {"general": {"enabled": "1"}})
    o.post("wireguard/service/reconfigure")
    treu(o, ("WIREGUARD",))
    regles(o, REGLES_WG, inici=500, marca="WIREGUARD")
    o.post("firewall/filter/apply")
    print(f"""[Interface]
# PrivateKey = (la teva: no surt mai del teu equip)
Address = {adreca}/32

[Peer]
PublicKey = {servidor['pubkey']}
PresharedKey = {psk}
Endpoint = {WAN}:51820
AllowedIPs = 10.99.0.1/32, 172.16.0.0/24
PersistentKeepalive = 25""")


def certificat(o, tipus, descripcio, **camps):
    """Crea una CA o un certificat si no hi és, i en torna el refid."""
    fila = busca(o, f"trust/{tipus}/search", "descr", descripcio)
    if not fila:
        o.afegeix(f"trust/{tipus}/add", tipus, action="internal", descr=descripcio, digest="sha256", country="ES", **camps)
        fila = busca(o, f"trust/{tipus}/search", "descr", descripcio)
    return fila["refid"]


def openvpn(o, usuari):
    ca = certificat(o, "ca", "CA teletreball", key_type="4096", lifetime="3650", commonname="CA teletreball", organization="Empresa")
    servidor = certificat(o, "cert", "vpn.empresa.lab", key_type="prime256v1", lifetime="397", caref=ca, cert_type="server_cert",
                          commonname="vpn.empresa.lab", altnames_dns="vpn.empresa.lab")
    personal = certificat(o, "cert", f"vpn-{usuari}", key_type="prime256v1", lifetime="397", caref=ca, cert_type="usr_cert", commonname=usuari)
    instancia = busca(o, "openvpn/instances/search", "description", "teletreball")
    if not instancia:
        clau = o.get("openvpn/instances/gen_key")["key"]
        tls = o.afegeix("openvpn/instances/add_static_key", "statickey", mode="crypt", key=clau, description="teletreball")
        numero = o.get("openvpn/instances/get")["instance"]["vpnid"]
        o.afegeix("openvpn/instances/add", "instance", vpnid=str(numero), enabled="1", role="server", dev_type="tun", proto="udp4", port="1194", topology="subnet",
                  server="10.98.0.0/24", push_route="172.16.0.0/24", cert=servidor, ca=ca, verify_client_cert="require",
                  remote_cert_tls="1", tls_key=tls, authmode="Local TOTP", strictusercn="1", username_as_common_name="1",
                  **{"data-ciphers": "AES-256-GCM,CHACHA20-POLY1305", "auth-gen-token": "28800", "description": "teletreball"})
        instancia = busca(o, "openvpn/instances/search", "description", "teletreball")
    o.post("openvpn/service/reconfigure")
    treu(o, ("OPENVPN",))
    regles(o, REGLES_OV, inici=600, marca="OPENVPN")
    o.post("firewall/filter/apply")
    r = o.post(f"openvpn/export/download/{instancia['uuid']}/{personal}", {"openvpn_export": {
        "servers": instancia["uuid"], "template": "PlainOpenVPN", "hostname": WAN, "local_port": "1194", "validate_server_cn": "1",
        "auth_nocache": "1", "cryptoapi": "0", "random_local_port": "1"}})
    sortida = pathlib.Path(f"{usuari}.ovpn")
    sortida.unlink(missing_ok=True)
    with open(os.open(sortida, os.O_WRONLY | os.O_CREAT, 0o600), "wb") as f:
        f.write(base64.b64decode(r["content"]))
    print(f"{sortida}: porta la clau privada. Fes-lo arribar per un canal segur i esborra la còpia.")


if __name__ == "__main__":
    if sys.argv[1:2] == ["wireguard"] and len(sys.argv) == 4:
        wireguard(Opn(), *sys.argv[2:])
    elif sys.argv[1:2] == ["openvpn"] and len(sys.argv) == 3:
        openvpn(Opn(), sys.argv[2])
    else:
        sys.exit(__doc__)
