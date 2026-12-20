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
    "nat-origen": "/ui/firewall/source_nat", "registre": "/ui/diagnostics/firewall/log", "estats": "/ui/diagnostics/firewall/states", "assignacions": "/ui/interfaces/assignment",
    "vlan": "/ui/interfaces/vlan", "dnsmasq": "/ui/dnsmasq/settings#hosts", "dnsmasq-rangs": "/ui/dnsmasq/settings#dhcpranges", "unbound": "/ui/unbound/general",
    "unbound-llistes": "/ui/unbound/dnsbl/index", "unbound-dot": "/ui/unbound/dot", "unbound-informe": "/ui/unbound/overview", "portal-zones": "/ui/captiveportal", "portal-vals": "/ui/captiveportal/voucher",
    "shaper": "/ui/trafficshaper#pipes", "ids": "/ui/ids", "ids-alertes": "/ui/ids#alerts", "ids-politica": "/ui/ids/policy", "wireguard": "/ui/wireguard/general#peers", "wireguard-estat": "/ui/wireguard/diagnostics",
    "openvpn": "/ui/openvpn/instances", "openvpn-exporta": "/ui/openvpn/export", "autoritats": "/ui/trust/ca", "certificats": "/ui/trust/cert", "usuaris": "/ui/auth/user", "permisos": "/ui/auth/priv",
    "servidors-acces": "/system_authservers.php", "administracio": "/system_advanced_admin.php", "copies": "/diag_backup.php", "historial": "/ui/core/backup/history/this",
    "programari": "/ui/core/firmware#status", "instantanies": "/ui/core/snapshots", "registre-remot": "/ui/syslog", "ajustos-tallafocs": "/system_advanced_firewall.php",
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
        base = "https://192.168.10.1"
        entra(p, base)
        for nom, cami in {"abans": ABANS, "despres": DESPRES}[quan].items():
            try:
                p.goto("about:blank")
                r = p.goto(base + cami)
                p.wait_for_timeout(6000 if nom.startswith(("tauler", "registre", "unbound-informe", "ids")) else 3000)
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
