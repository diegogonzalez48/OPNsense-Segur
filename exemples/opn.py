#!/usr/bin/env python3
"""Client petit per a l'API d'OPNsense (només biblioteca estàndard).

  python3 opn.py GET  core/firmware/status
  python3 opn.py POST firewall/filter/apply

Llegeix tres coses de l'entorn, mai de la línia d'ordres:
  OPN_URL     https://192.168.10.1
  OPN_CLAU    fitxer amb key= i secret=, tal com el baixa OPNsense, amb permisos 600
  OPN_CERT    certificat del tallafocs en PEM. Només es parla amb qui el tingui
              Amb un certificat de Let's Encrypt, no el posis: es comprova com ho fa un navegador, i OPN_URL ha de portar el nom
"""
import base64
import json
import os
import pathlib
import ssl
import sys
import urllib.error
import urllib.request


class Opn:
    def __init__(self, url=None, clau=None, cert=None):
        self.url = (url or os.environ["OPN_URL"]).rstrip("/")
        fitxer = pathlib.Path(clau or os.environ["OPN_CLAU"])
        if fitxer.stat().st_mode & 0o077:
            sys.exit(f"{fitxer} el pot llegir algú més: chmod 600 {fitxer}")
        dades = dict(l.split("=", 1) for l in fitxer.read_text().splitlines() if "=" in l)
        self.auth = "Basic " + base64.b64encode(f"{dades['key']}:{dades['secret']}".encode()).decode()
        cert = cert or os.environ.get("OPN_CERT")
        self.tls = ssl.create_default_context(cafile=cert)
        # Si el certificat és del mateix tallafocs, s'accepta aquest i cap altre. Si és públic, el nom s'ha de comprovar sempre.
        self.tls.check_hostname = not cert

    def crida(self, metode, cami, cos=None):
        dades = json.dumps(cos or {}).encode() if metode == "POST" else None
        p = urllib.request.Request(f"{self.url}/api/{cami}", data=dades, method=metode, headers={"Authorization": self.auth})
        if dades is not None:
            p.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(p, context=self.tls, timeout=180) as r:
                text = r.read().decode()
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"{metode} {cami}: {e.code} {e.read().decode()[:300]}") from None
        try:
            return json.loads(text) if text else {}
        except json.JSONDecodeError:
            return text

    def get(self, cami):
        return self.crida("GET", cami)

    def post(self, cami, cos=None):
        r = self.crida("POST", cami, cos)
        if isinstance(r, dict) and (r.get("validations") or r.get("result") == "failed"):
            raise RuntimeError(f"POST {cami}: {json.dumps(r, ensure_ascii=False)}")
        return r

    def afegeix(self, cami, nom, **camps):
        """Crea un element i en torna l'identificador. Exemple: afegeix("firewall/filter/add_rule", "rule", action="pass")"""
        return self.post(cami, {nom: camps})["uuid"]


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4) or sys.argv[1] not in ("GET", "POST"):
        sys.exit(__doc__)
    cos = json.loads(sys.argv[3]) if len(sys.argv) == 4 else None
    print(json.dumps(Opn().crida(sys.argv[1], sys.argv[2], cos), ensure_ascii=False, indent=2))
