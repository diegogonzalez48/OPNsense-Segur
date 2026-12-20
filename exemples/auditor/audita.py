#!/usr/bin/env python3
"""Revisa una còpia de la configuració d'OPNsense (config.xml) i avisa dels riscos. No canvia res ni envia res enlloc.

  python3 audita.py config.xml            llista els avisos
  python3 audita.py --json config.xml     el mateix, per a un altre programa

Surt amb 0 si no hi ha cap avís, amb 1 si n'hi ha, i amb 2 si el fitxer no es pot llegir.
Mai no escriu contrasenyes, claus ni hashs. La còpia sí que en porta: desa-la xifrada i esborra-la quan acabis.
"""
import argparse
import collections
import json
import re
import sys
import xml.etree.ElementTree as ET

ALTA, MITJANA, BAIXA = "ALTA", "MITJANA", "BAIXA"
CLAU_DE_FABRICA = "$2y$10$YRVoF4SgskIsrXOvOQjGieB9XqHPRra9R7d80B3BZdbY/j21TwBfS"
ADMINISTRACIO = {22, 80, 443, 445, 1433, 3306, 3389, 5432, 5900, 5985, 5986, 8006}
QUALSEVOL = {"", "any"}
Avis = collections.namedtuple("Avis", "codi gravetat que arregla")


def text(node, cami, defecte=""):
    return (node.findtext(cami) or defecte).strip() if node is not None else defecte


def actiu(node, cami):
    """Els ajustos antics s'activen només sent-hi; els nous, amb un 1."""
    e = node.find(cami) if node is not None else None
    return e is not None and (e.text or "1").strip() not in ("0", "no", "disabled", "false")


class Configuracio:
    def __init__(self, arrel):
        self.r = arrel
        self.noms = {i.tag: text(i, "descr") or i.tag.upper() for i in arrel.iterfind("interfaces/*")}
        self.alies = {text(a, "name"): text(a, "content").split("\n") for a in arrel.iterfind(".//Alias/aliases/alias")}
        regles = [r for r in arrel.iterfind("OPNsense/Firewall/Filter/rules/rule") if text(r, "enabled", "1") == "1"]
        self.regles = sorted(regles, key=lambda r: int(text(r, "sequence", "1")))
        self.sortides = {i for i in self.noms if i == "wan" or text(arrel, f"interfaces/{i}/gateway")}

    def ports(self, valor):
        """Torna el conjunt de ports d'un camp, o None si hi caben tots."""
        if valor in QUALSEVOL:
            return None
        fets = set()
        for p in self.alies.get(valor, [valor]):
            p = {"http": "80", "https": "443", "ssh": "22", "domain": "53"}.get(p, p)
            m = re.fullmatch(r"(\d+)(?:[-:](\d+))?", p)
            if m:
                fets |= set(range(int(m[1]), int(m[2] or m[1]) + 1))
        return fets

    def zones(self, regla):
        return text(regla, "interface").split(",")

    def privada(self, desti):
        """Diu si una destinació abasta totes les xarxes privades (un àlies amb els tres blocs)."""
        return {"10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"} <= set(self.alies.get(desti, []))


def accessos(c):
    s = c.r.find("system")
    if any(text(u, "password") == CLAU_DE_FABRICA for u in s.iterfind("user")):
        yield Avis("A1", ALTA, "root té la contrasenya de fàbrica", "Consola, opció 3, o Lobby ‣ Password")
    if text(s, "webgui/protocol", "https") != "https":
        yield Avis("A2", ALTA, "el web d'administració va sense xifrar (HTTP)", "System ‣ Settings ‣ Administration ‣ Protocol: HTTPS")
    ssh = s.find("ssh")
    if text(ssh, "enabled") and (actiu(ssh, "passwordauth") or actiu(ssh, "permitrootlogin")):
        yield Avis("A3", ALTA, "SSH deixa entrar amb contrasenya o com a root", "System ‣ Settings ‣ Administration ‣ Secure Shell: només amb clau, i sense root")
    admins = {m for g in s.iterfind("group") if "page-all" in text(g, "priv").split(",") for e in g.iterfind("member") for m in (e.text or "").split(",")}
    for u in s.iterfind("user"):
        if text(u, "uid") in admins - {"0"} and not text(u, "otp_seed") and text(u, "disabled", "0") != "1":
            yield Avis("A4", MITJANA, f"{text(u, 'name')} és administrador i no té segon factor", "System ‣ Access ‣ Users: treu-lo, desactiva'l o posa-li OTP")


def tallafocs(c):
    vistes = collections.defaultdict(list)
    for r in c.regles:
        accio, desc = text(r, "action"), text(r, "description") or "(sense descripció)"
        origen, desti, ports = text(r, "source_net", "any"), text(r, "destination_net", "any"), c.ports(text(r, "destination_port"))
        proto, tot = text(r, "protocol", "any"), text(r, "protocol", "any") == "any" and c.ports(text(r, "destination_port")) is None
        if text(r, "direction", "in") != "in":
            continue
        for z in c.zones(r):
            tapa = next((v for v in vistes[z] if v[1] in (origen, "any") and v[2] == "any" and v[3] and v[4] == text(r, "ipprotocol")), None)
            if tapa:
                yield Avis("T1", MITJANA, f"«{desc}» ({c.noms.get(z, z)}) no actua mai: abans hi ha «{tapa[0]}»", "Firewall ‣ Rules: mou-la més amunt o esborra-la")
                continue
            if accio == "pass" and z in c.sortides and origen == "any" and desti in ("any", "(self)", "wanip", "wan"):
                if ports is None and proto in ("any", "TCP", "TCP/UDP") or ports and ports & ADMINISTRACIO:
                    yield Avis("T2", ALTA, f"«{desc}» obre l'administració del tallafocs a tot internet", "Firewall ‣ Rules ‣ WAN: esborra-la i fes servir la VPN")
            elif accio == "pass" and tot and desti == "any" and z not in c.sortides:
                tancat = any(v[5] == "block" and (c.privada(v[2])) for v in vistes[z])
                if not tancat:
                    yield Avis("T3", ALTA if z != "lan" else MITJANA, f"«{desc}» deixa sortir {c.noms.get(z, z)} cap a qualsevol lloc, també les altres xarxes",
                               "Firewall ‣ Rules: només els ports que calen, i abans una regla que bloqui les xarxes privades")
            vistes[z].append((desc, origen if text(r, "source_not", "0") != "1" else "?", desti if text(r, "destination_not", "0") != "1" else "?", tot,
                              text(r, "ipprotocol"), accio))
    for r in c.r.iterfind("nat/rule"):
        ports = c.ports(text(r, "local-port") or text(r, "destination/port"))
        if not actiu(r, "disabled") and text(r, "source/network", "any") == "any" and (ports is None or ports & (ADMINISTRACIO - {80, 443})):
            yield Avis("T4", ALTA, f"«{text(r, 'descr')}» publica un servei d'administració a tot internet", "Firewall ‣ NAT ‣ Destination NAT: esborra-la i fes servir la VPN")
    if c.r.find("syslog/nologdefaultblock") is not None:
        yield Avis("T5", MITJANA, "no es registra el que es bloca", "Firewall ‣ Settings ‣ Advanced ‣ Logging: Default block")


def serveis(c):
    for d in c.r.iterfind("OPNsense/unboundplus/dots/dot"):
        if text(d, "enabled") == "1" and text(d, "type") == "dot" and not text(d, "verify"):
            yield Avis("S1", MITJANA, f"DNS over TLS cap a {text(d, 'server')} sense comprovar amb qui parla", "Services ‣ Unbound DNS ‣ DNS over TLS ‣ Verify CN")
    ids = c.r.find("OPNsense/IDS")
    if ids is not None and text(ids, "general/enabled") == "1" and not any(text(f, "enabled") == "1" for f in ids.iterfind("files/file")):
        yield Avis("S2", ALTA, "Suricata està engegat però sense cap conjunt de regles", "Services ‣ Intrusion Detection ‣ Administration ‣ Download")


def connexions(c):
    """El que el tallafocs parla amb altres servidors: directori, registres i DNS dinàmic."""
    for a in c.r.iterfind("system/authserver"):
        nom = text(a, "name")
        if text(a, "type").startswith("ldap"):
            if text(a, "ldap_urltype") == "TCP - Standard" and text(a, "host") not in ("127.0.0.1", "::1", "localhost"):
                yield Avis("C1", ALTA, f"«{nom}» envia les contrasenyes del domini sense xifrar", "System ‣ Access ‣ Servers ‣ Transport: SSL - Encrypted")
            if text(a, "ldap_sync_memberof") == "1" and not text(a, "ldap_sync_memberof_groups"):
                yield Avis("C2", ALTA, f"un grup «admins» creat a «{nom}» donaria permisos d'administrador aquí", "System ‣ Access ‣ Servers ‣ Limit groups: només els que calen")
    for d in c.r.iterfind("OPNsense/Syslog/destinations/destination"):
        if text(d, "enabled") == "1" and not text(d, "transport").startswith("tls"):
            yield Avis("C3", MITJANA, f"els registres van a {text(d, 'hostname')} sense xifrar", "System ‣ Settings ‣ Logging ‣ Remote ‣ Transport: TLS")
    for d in c.r.iterfind("OPNsense/DynDNS/accounts/account"):
        if text(d, "enabled") == "1" and text(d, "force_ssl") == "0":
            yield Avis("C4", MITJANA, f"la clau del DNS dinàmic de {text(d, 'hostnames')} va sense xifrar", "Services ‣ Dynamic DNS ‣ Force SSL")


def vpn(c):
    for i in c.r.iterfind("OPNsense/OpenVPN/Instances/Instance"):
        if text(i, "enabled") != "1" or text(i, "role") != "server":
            continue
        nom = text(i, "description") or "instància"
        if text(i, "verify_client_cert") == "none":
            yield Avis("V1", ALTA, f"OpenVPN «{nom}» no demana certificat al client", "VPN ‣ OpenVPN ‣ Instances ‣ Verify Client Certificate: required")
        tipus = {text(a, "name"): text(a, "type") for a in c.r.iterfind("system/authserver")}
        if not any("totp" in tipus.get(a, "") or tipus.get(a) == "radius" for a in text(i, "authmode").split(",")):
            yield Avis("V2", ALTA, f"OpenVPN «{nom}» no demana segon factor", "VPN ‣ OpenVPN ‣ Instances ‣ Authentication: un servidor «Local + TOTP»")
        if re.search(r"-(CBC|CFB\d?|OFB)", text(i, "data-ciphers") + text(i, "data-ciphers-fallback")):
            yield Avis("V3", MITJANA, f"OpenVPN «{nom}» accepta xifres antigues", "VPN ‣ OpenVPN ‣ Instances ‣ Data Ciphers: només les recomanades")
    for p in c.r.iterfind("OPNsense/wireguard/client/clients/client"):
        if text(p, "enabled") == "1" and not text(p, "serveraddress") and any(not x.endswith(("/32", "/128")) for x in text(p, "tunneladdress").split(",")):
            yield Avis("V4", MITJANA, f"el client de WireGuard «{text(p, 'name')}» pot fer servir més d'una adreça", "VPN ‣ WireGuard ‣ Peers ‣ Allowed IPs: una /32 per client")


def audita(arrel):
    c = Configuracio(arrel)
    ordre = [ALTA, MITJANA, BAIXA]
    return sorted((a for f in (accessos, tallafocs, serveis, connexions, vpn) for a in f(c)), key=lambda a: (ordre.index(a.gravetat), a.codi))


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("fitxer")
    p.add_argument("--json", action="store_true")
    q = p.parse_args()
    try:
        with open(q.fitxer, "rb") as f:
            dades = f.read()
        if b"<!DOCTYPE" in dades or b"<!ENTITY" in dades:
            raise ValueError("porta una DTD: no és una còpia d'OPNsense")
        arrel = ET.fromstring(dades)
        if arrel.tag != "opnsense":
            raise ValueError("no és una configuració d'OPNsense (o està xifrada)")
    except (OSError, ET.ParseError, ValueError) as e:
        print(f"{q.fitxer}: {e}", file=sys.stderr)
        sys.exit(2)
    avisos = audita(arrel)
    if q.json:
        print(json.dumps([a._asdict() for a in avisos], ensure_ascii=False, indent=2))
    else:
        for a in avisos:
            print(f"{a.gravetat:8}{a.codi}  {a.que}\n            → {a.arregla}")
        print(f"\n{len(avisos)} avisos. Que no n'hi hagi cap no vol dir que sigui segur: l'auditor només mira el que sap mirar.")
    sys.exit(len(avisos) > 0)


if __name__ == "__main__":
    main()
