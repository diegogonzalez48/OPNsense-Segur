# OPNsense segur

Aprèn a muntar, defensar i **posar a prova** un tallafocs de veritat amb **OPNsense 26.7**. Totes les demos i captures són d'un OPNsense de debò, amb atacs de debò dins d'un laboratori
aïllat. CFGS ASIX, perfil professional en ciberseguretat. Curs 2026-27.

!!! abstract "En 1 minut"
    Un tallafocs mal configurat és pitjor que no tenir-ne: dona confiança i no protegeix. En aquest curs no n'hi ha prou que «funcioni». Cada cosa que configuris l'has de
    **demostrar** des dels dos costats: el que ha de passar, passa, i el que no, no.

## Així acaba: els mateixos atacs, abans i després

<div class="demo" data-demo="lab4-porpra"></div>

??? example "La demo en text"
    ```text
    --8<-- "docs/demos/lab4-porpra.txt"
    ```

## Com funciona cada lliçó

| Bloc | Per a què serveix |
| --- | --- |
| **En 1 minut** | La idea principal |
| **Demo** ▶ | Les ordres gravades. Es pot aturar i copiar el text |
| **On és** | El camí del menú, en anglès, com surt a la pantalla |
| **🔒 Seguretat** | El que un atacant aprofitaria i com evitar-ho |
| **Errors típics** | Els problemes que es troba tothom |
| **Comprova què has après** i **Repte** | Preguntes i exercicis amb la solució amagada |

## Ruta d'aprenentatge

| Bloc | Lliçó | Aprendràs a… | Temps |
| --- | --- | --- | --- |
| 1 · Començar | [L0 · El laboratori](l00-que-es.md) | Entendre què fa un tallafocs i dibuixar la xarxa | 30 min |
| | [L1 · Instal·lar-lo](l01-instalar.md) | Comprovar la imatge i posar les adreces | 60 min |
| | [L2 · El primer accés](l02-acces.md) | Entrar-hi sense que ningú més ho pugui fer | 30 min |
| | [L3 · Còpies](l03-copies.md) | Tornar enrere quan t'equivoquis | 30 min |
| 2 · Tallafocs | [L4 · Regles](l04-regles.md) | Deixar passar només el que toca | 75 min |
| | [L5 · NAT](l05-nat.md) | Publicar una web sense obrir res més | 45 min |
| 3 · Serveis | [L6 · DHCP i DNS](l06-dns.md) | Filtrar dominis i xifrar les consultes | 60 min |
| | [L7 · Convidats](l07-convidats.md) | Una Wi-Fi per a visites que no toca res | 60 min |
| 4 · Ciberseguretat | [L8 · Suricata](l08-suricata.md) | Detectar un atac i després aturar-lo | 60 min |
| | [L9 · WireGuard](l09-wireguard.md) | Administrar de lluny sense obrir l'administració | 45 min |
| | [L10 · OpenVPN](l10-openvpn.md) | Teletreball amb certificat i doble factor | 60 min |
| | [L11 · Bastionatge](l11-bastionatge.md) | Donar els permisos justos i tancar la resta | 45 min |
| 5 · Connectar-lo | [L12 · DDNS i Let's Encrypt](l12-certificat.md) | Un nom i un certificat sense obrir ports | 60 min |
| | [L13 · Usuaris](l13-usuaris.md) | Windows Server, AlmaLinux, RADIUS, Google i Microsoft 365 | 90 min |
| | [L14 · Registres](l14-registres.md) | Centralitzar, NetFlow i Grafana | 90 min |
| 6 · Laboratoris | [Labs 1 a 4](labs/lab1-zones.md) | Tres zones, el tallafocs heretat, teletreball i porpra | 8 h |
| 7 · Ampliació | [A1 a A3](ampliacio/a1-ha.md) | Dos tallafocs, API i Ansible, i la 27.1 | 4 h |

Unes **22 hores** de curs i **4 més** d'ampliació. Curs curt, de 6 hores: L0, L2, L4, L5 i els labs [1](labs/lab1-zones.md) i [2](labs/lab2-heretat.md).

## Què necessites

- Un **Proxmox** ([annex C](annexos/proxmox.md)), o qualsevol programa de màquines virtuals amb xarxes internes. Cada tallafocs vol **2 nuclis, 3 GB de RAM i 16 GB de disc**.
- Tres màquines petites més: un client, un servidor web i un atacant.
- Saber què són una adreça IP, una màscara, una passarel·la i un port.

## Versió de referència (desembre de 2026)

| Component | Versió | Suport |
| --- | --- | --- |
| **OPNsense** | 26.7.11 (provat amb la revisió p3) | Fins que surti la següent. **No n'hi ha cap LTS** |
| Base | FreeBSD 15.1 | La porta OPNsense |
| Suricata | 8 | La porta OPNsense |
| La següent | **27.1**, prevista per al 27 de gener de 2027 | [Què caldrà fer](ampliacio/a3-27.1.md) |

!!! note "Llicència i autoria"
    Material docent de Diego González (curs 2026-27), amb llicència
    [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.ca). OPNsense és una marca de Deciso B.V.; aquest curs no hi té cap relació. El reproductor de les
    demos és [asciinema-player](https://github.com/asciinema/asciinema-player) (Apache 2.0).
