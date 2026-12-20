# L0 · Què és i el laboratori

!!! abstract "En 1 minut"
    Un tallafocs és un equip amb **una pota a cada xarxa**. Tot el que va d'una a l'altra hi passa, i ell decideix. OPNsense és un tallafocs lliure que també fa d'encaminador, de DNS,
    de VPN i de detector d'intrusos.

## La xarxa del curs

```text
            internet
               │
        10.0.0.0/24   WAN ───── remot .50 (teletreball) · kali .66 (atacant)
               │ .2
        ┌──────┴──────┐
        │  fw01        │
        │  OPNsense    │
        └──┬────────┬──┘
        .1 │        │ .1
   192.168.10.0/24  172.16.0.0/24
       LAN          DMZ
   pc01 .20         web01 .10
   admin .50
```

| Zona | Qui hi ha | Quanta confiança |
| --- | --- | --- |
| **LAN** | Les persones de l'empresa | Mitjana: hi ha qui obre correus estranys |
| **DMZ** | El que es veu des d'internet | Poca: algun dia algú hi entrarà |
| **WAN** | Tothom | Cap |

La **DMZ** existeix per una sola raó: quan entrin al servidor web, que no puguin saltar a la LAN. Si la DMZ arriba a la LAN, no serveix de res.

## Què fa OPNsense i què no

| Ho fa | No ho fa sol |
| --- | --- |
| Filtrar per adreça, port i zona | Saber si un usuari és bona persona |
| Recordar cada connexió i deixar passar la resposta (*stateful*) | Mirar dins del trànsit xifrat |
| NAT, DHCP, DNS, VPN, portal captiu | Protegir dos equips de la mateixa xarxa l'un de l'altre |
| Detectar atacs coneguts amb Suricata | Actualitzar-se tot sol |

## No hi ha versió LTS

OPNsense treu **dues versions l'any**, al gener (`.1`) i al juliol (`.7`). Només té suport **l'última**. Quan surt la 27.1, la 26.7 deixa de rebre correccions.

| Número | Què vol dir |
| --- | --- |
| 26.**7** | Versió gran, del juliol de 2026 |
| 26.7.**11** | Correccions, cada dues setmanes més o menys |
| 26.7.11**p3** | Un pedaç petit |

Per a un tallafocs no és cap problema, però s'ha de **planificar**: dos dies l'any, amb còpia i pla per tornar enrere. La [L3](l03-copies.md) explica com. També hi ha una *Business
Edition*, de pagament, que va més a poc a poc.

!!! danger "🔒 Seguretat: un tallafocs sense actualitzar"
    És l'equip que tothom pot atacar des de fora. Si no hi ha ningú que l'actualitzi, és millor un servei gestionat que un OPNsense oblidat.

## L'idioma

El web d'OPNsense **no està traduït al català**. El curs fa servir els noms en anglès perquè són els que surten a la documentació i als fòrums. El camí del menú s'escriu així:
*Firewall ‣ Rules*.

## Comprova què has après

??? question "Si el tallafocs deixa sortir pc01 cap a una web, cal una regla perquè torni la resposta?"
    No. Quan deixa passar el primer paquet, apunta la connexió en una taula d'**estats**. La resposta hi encaixa i passa sola.

??? question "pc01 i un altre PC de la LAN es poden atacar entre ells?"
    Sí. Parlen directament pel commutador i **no passen pel tallafocs**. Per evitar-ho calen zones més petites (VLAN) o un tallafocs a cada equip.
