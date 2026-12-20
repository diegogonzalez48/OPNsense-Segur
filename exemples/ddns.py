#!/usr/bin/env python3
"""DNS dinàmic: quan canvia l'adreça de la WAN, avisa el proveïdor. Cal el connector os-ddclient.

  python3 ddns.py servei servidor usuari nom.del.tallafocs       (demana la clau sense ensenyar-la, o la llegeix de DDNS_CLAU)
  python3 ddns.py desec-v4 - empresa.dedyn.io empresa.dedyn.io
"""
import getpass
import os
import pathlib
import sys

from convidats import busca
from opn import Opn


def main(servei, servidor, usuari, nom):
    fitxer = os.environ.get("DDNS_CLAU")
    clau = pathlib.Path(fitxer).read_text().strip() if fitxer else getpass.getpass("Clau del DDNS: ")
    o = Opn()
    dades = {"enabled": "1", "service": servei, "username": usuari, "password": clau, "hostnames": nom, "checkip": "if", "interface": "wan",
             "force_ssl": "1", "description": nom}
    if servei == "custom":
        dades.update(protocol="dyndns2", server=servidor)
    if not busca(o, "dyndns/accounts/search_item", "description", nom):
        o.afegeix("dyndns/accounts/add_item", "account", **dades)
    o.post("dyndns/settings/set", {"ddclient": {"general": {"enabled": "1", "verbose": "1", "daemon_delay": "60"}}})
    o.post("dyndns/service/reconfigure")


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(*sys.argv[1:])
