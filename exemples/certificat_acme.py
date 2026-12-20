#!/usr/bin/env python3
"""Un certificat de Let's Encrypt per al web del tallafocs, amb validació per DNS: no s'obre cap port.

  python3 certificat_acme.py fw01.empresa.cat            contra la CA de proves de Let's Encrypt
  python3 certificat_acme.py fw01.empresa.cat --real     el de debò, quan el de proves ja va

Cal el connector os-acme-client. Les dades del DNS, en un fitxer 600 que digui ACME_DNS, amb línies camp=valor. Per exemple, per a Cloudflare:
  dns_service=dns_cf
  dns_cf_token=…            (un token que només pugui editar aquesta zona)
"""
import os
import pathlib
import sys
import time

from convidats import busca
from opn import Opn


def camps():
    f = pathlib.Path(os.environ["ACME_DNS"])
    if f.stat().st_mode & 0o077:
        sys.exit(f"{f}: el pot llegir algú més. chmod 600")
    return {k: v.replace("\\n", "\n") for k, _, v in (x.partition("=") for x in f.read_text().splitlines() if "=" in x)}


def crea(o, que, nom, **dades):
    fila = busca(o, f"acmeclient/{que}s/search", "name", nom)
    return fila["uuid"] if fila else o.afegeix(f"acmeclient/{que}s/add", que, enabled="1", name=nom, **dades)


def main(noms, ca, **compte):
    o = Opn()
    o.post("acmeclient/settings/set", {"acmeclient": {"settings": {"enabled": "1", "autoRenewal": "1"}}})
    o.post("acmeclient/service/reconfigure")
    uuid_compte = crea(o, "account", ca, ca=ca, **compte)
    validacio = crea(o, "validation", "dns", method="dns01", **camps())
    accio = crea(o, "action", "reinicia el web", type="configd_restart_gui")
    cert = crea(o, "certificate", noms[0] if ca != "letsencrypt_test" else f"{noms[0]}-prova", altNames=",".join(noms[1:]), account=uuid_compte,
                validationMethod=validacio, keyLength="key_ec256", restartActions=accio)
    o.post(f"acmeclient/certificates/sign/{cert}")
    for _ in range(60):
        time.sleep(5)
        estat = o.get(f"acmeclient/certificates/get/{cert}")["certificate"]["statusCode"]
        if str(estat) == "200":
            print("Certificat fet. Tria'l a System ‣ Settings ‣ Administration ‣ SSL Certificate.")
            return cert
        if str(estat) in ("400", "500"):
            break
    sys.exit("No ha anat bé. Mira Services ‣ ACME Client ‣ Log Files")


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1].startswith("-"):
        sys.exit(__doc__)
    main([x for x in sys.argv[1:] if not x.startswith("-")], "letsencrypt" if "--real" in sys.argv else "letsencrypt_test")
