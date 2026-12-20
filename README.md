# OPNsense segur

**🌐 Web: <https://diegogonzalez48.github.io/OPNsense-Segur/>**

Curs d'**OPNsense 26.7**: muntar un tallafocs, defensar-lo i **posar-lo a prova**, amb demos i captures fetes en un de debò. CFGS ASIX, perfil professional en ciberseguretat (material de
suport per a 0378, C037, C038, 0370 i 0375).

| Part | Contingut |
| --- | --- |
| [L0–L3](docs/l00-que-es.md) | Comprovar la imatge, instal·lar, primer accés, còpies i actualitzacions |
| [L4–L5](docs/l04-regles.md) | Regles, àlies, registre, publicar un servei |
| [L6–L7](docs/l06-dns.md) | DHCP, DNS filtrat i xifrat, xarxa de convidats amb portal |
| [L8–L11](docs/l08-suricata.md) | Suricata, WireGuard, OpenVPN amb doble factor, bastionatge |
| [L12–L14](docs/l12-certificat.md) | DNS dinàmic, Let's Encrypt, usuaris remots, registres, NetFlow i Grafana |
| [Labs 1–4](docs/labs/lab1-zones.md) | Tres zones, el tallafocs heretat, teletreball, exercici porpra |
| [A1–A3](docs/ampliacio/a1-ha.md) | Alta disponibilitat, API i Ansible, el pas a la 27.1 |

## Els guions

Només fan servir la biblioteca estàndard de Python, i comproven el certificat del tallafocs.

```bash
export OPN_URL=https://192.168.10.1 OPN_CLAU=~/fw01.clau OPN_CERT=~/fw01.pem
python3 exemples/zones.py                       # la política del lab 1
python3 exemples/mira.py blocats                # què s'ha blocat
python3 exemples/auditor/audita.py config.xml   # dinou menes d'error, sense connectar-se enlloc
```

`exemples/lab2-heretat/heretat.xml` és **insegur a propòsit**, i `exemples/lab4-porpra/ataca.sh` és només per al laboratori aïllat.

## Proves

```bash
proves/baixa.sh                                 # cal un Linux amb KVM
sudo python3 proves/prova.py
```

**Provat el 20/12/2026** amb OPNsense 26.7.11p3 en màquines KVM a `ubuntu-26.04`: instal·lació per la consola, signatura de la imatge, actualització, les tres zones, DNS, convidats, WireGuard, OpenVPN
amb TOTP, Suricata 8 mirant i aturant, permisos d'usuari, el lab 2 sencer, els vuit atacs abans i després, el relleu entre dos tallafocs i el playbook d'Ansible. També el bloc 5: un domini Samba, FreeIPA i FreeRADIUS sobre AlmaLinux 10, un LDAP amb certificat de client com el de Google,
ACME amb Pebble, DNS dinàmic amb un proveïdor simulat, el portal amb usuaris del domini, i els registres, el NetFlow i les mètriques fins a Grafana.

**No provat:** les pantalles de Proxmox, cap equip físic, l'instal·lador amb ZFS (les proves fan servir la imatge *nano*, amb UFS), les instantànies, l'enviament de registres a fora, el segon
factor al web d'administració, la revocació de certificats i la **27.1**. Tampoc un Windows Server, un Google Workspace, un Microsoft 365, un Let's Encrypt ni un proveïdor de DNS de debò.

## Web i manteniment

Es genera amb [Zensical](https://zensical.org/) i es publica a GitHub Pages amb cada `push` a `main` (Settings → Pages → Source: GitHub Actions).

| Component | Versió | Fi de suport |
| --- | --- | --- |
| OPNsense | 26.7 | Quan surti la 27.1 (prevista per al 27/1/2027) |
| Col·lecció `oxlorg.opnsense` | 26.7.11, a `exemples/ansible/requirements.yml` | Va amb la versió d'OPNsense |
| Loki, Alloy, Prometheus, Grafana i goflow2 | A `exemples/registres/compose.yaml` | Dependabot avisa |
| asciinema-player | 3.19.0, a `docs/assets/asciinema/` | — (actualització manual) |
| Zensical | 0.1.5 (beta, MIT) | — |

- `exemples.yml`: totes les proves, quan canvien els guions i l'1 de cada mes. `auditoria.yml`: `pip-audit`, ShellCheck i enllaços. Dependabot, cada dilluns.

Contingut: [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.ca). OPNsense és una marca de Deciso B.V.; aquest curs no hi té cap relació.
