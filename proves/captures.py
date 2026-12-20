#!/usr/bin/env python3
"""Captures de pantalla del web d'administració. Ús: captures.py abans|despres|portal"""
import pathlib
import sys

from playwright.sync_api import sync_playwright

from lab import CLAU_ROOT

SORTIDA = pathlib.Path(__file__).resolve().parent.parent / "docs" / "assets" / "captures"
ABANS = {"assistent": "/ui/core/initial_setup", "tauler": "/ui/core/dashboard"}
DESPRES = {
    "tauler-final": "/ui/core/dashboard", "regles-lan": "/ui/firewall/filter#interface=lan", "alies": "/ui/firewall/alias", "nat-desti": "/ui/firewall/d_nat",
    "nat-origen": "/ui/firewall/source_nat", "registre": "/ui/diagnostics/firewall/log", "assignacions": "/ui/interfaces/assignment",
    "vlan": "/ui/interfaces/vlan", "dnsmasq-rangs": "/ui/dnsmasq/settings#dhcpranges", "unbound": "/ui/unbound/general",
    "unbound-llistes": "/ui/unbound/dnsbl/index", "unbound-dot": "/ui/unbound/dot", "portal-zones": "/ui/captiveportal", "portal-vals": "/ui/captiveportal/voucher",
    "shaper": "/ui/trafficshaper#pipes", "ids": "/ui/ids", "ids-alertes": "/ui/ids#alerts", "ids-politica": "/ui/ids/policy", "wireguard": "/ui/wireguard/general#peers", "wireguard-estat": "/ui/wireguard/diagnostics",
    "openvpn": "/ui/openvpn/instances", "openvpn-exporta": "/ui/openvpn/export", "certificats": "/ui/trust/cert", "usuaris": "/ui/auth/user",
    "servidors-acces": "/system_authservers.php", "administracio": "/system_advanced_admin.php", "copies": "/diag_backup.php",
   
}

INTEGRA = {
    "acme-certificats": "/ui/acmeclient/certificates", "acme-validacio": "/ui/acmeclient/validations", "ddns": "/ui/dyndns/", "servidors-remots": "/system_authservers.php",
    "registre-remot": "/ui/syslog", "netflow": "/ui/diagnostics/netflow", "insight": "/ui/diagnostics/networkinsight", "stunnel": "/ui/stunnel/services",
}


def entra(p, base):
    p.goto(f"{base}/")
    p.fill("#usernamefld", "root")
    p.fill("#passwordfld", CLAU_ROOT)
    p.click("button[type=submit], input[type=submit]")
    p.wait_for_load_state("load")


def main(quan):
    SORTIDA.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--no-sandbox"])
        c = b.new_context(viewport={"width": 1280, "height": 800}, ignore_https_errors=True, locale="en-GB", timezone_id="Europe/Madrid")     # el certificat és el del laboratori
        p = c.new_page()
        if quan == "portal":
            p.set_viewport_size({"width": 900, "height": 560})
            p.goto("http://203.0.113.10/")
            p.wait_for_timeout(3000)
            p.screenshot(path=SORTIDA / "portal-convidat.png")
            return
        if quan == "grafana":
            p.set_viewport_size({"width": 1500, "height": 1080})
            p.goto("http://127.0.0.1:3000/login")
            p.fill("input[name=user]", "admin")
            p.fill("input[name=password]", "Sense-Valor-2026")
            p.click("button[type=submit]")
            p.wait_for_timeout(4000)
            p.goto("http://127.0.0.1:3000/d/opnsense?kiosk&theme=light")
            p.wait_for_timeout(12000)
            p.screenshot(path=SORTIDA / "grafana.png")
            print("gràfics sense dades:", p.get_by_text("No data", exact=True).count())
            return
        base = "https://192.168.10.1"
        entra(p, base)
        for nom, cami in {"abans": ABANS, "despres": DESPRES, "integra": INTEGRA}[quan].items():
            try:
                p.set_viewport_size({"width": 1750 if nom in ("regles-lan", "nat-desti", "registre") else 1280, "height": 800})
                p.goto("about:blank")
                r = p.goto(base + cami)
                p.wait_for_timeout(6000 if nom.startswith(("tauler", "registre", "unbound-informe", "ids")) else 3000)
                pestanya = {"acme-certificats": "Certificates", "acme-validacio": "Challenge Types", "registre-remot": "Remote"}.get(nom)
                if pestanya:
                    p.locator(".nav-tabs a", has_text=pestanya).last.click()
                    p.wait_for_timeout(2000)
                if nom == "registre":
                    p.get_by_placeholder("Quick search").fill("ZONES")
                    p.wait_for_timeout(2500)
                p.screenshot(path=SORTIDA / f"{nom}.png")
                print(f"captura {nom}: {r.status if r else '-'} {p.title()[:60]}")
                if nom in ("regles-lan", "assignacions"):
                    p.locator("button.command-edit, .command-edit").first.click()
                    p.wait_for_timeout(2500)
                    p.screenshot(path=SORTIDA / f"{nom}-edita.png")
            except Exception as e:  # noqa: BLE001  una captura que falla no ha d'aturar les altres
                print(f"captura {nom}: ERROR {str(e)[:200]}")


if __name__ == "__main__":
    main(sys.argv[1])
