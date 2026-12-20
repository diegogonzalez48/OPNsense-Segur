# L1 · Instal·lar-lo

!!! abstract "En 1 minut"
    Comproves que la imatge és bona, l'instal·les, li dius quina targeta és cada zona i li poses les adreces. Tot des de la consola: el web encara no és segur.

## Demo

Des que entra per primera vegada fins que té les tres adreces, per la consola:

<div class="demo" data-demo="l01-consola"></div>

??? example "La demo en text"
    ```text
    --8<-- "docs/demos/l01-consola.txt"
    ```

## Quina imatge

| Imatge | Per a què |
| --- | --- |
| **dvd** (`.iso`) | Màquines virtuals. La que farem servir |
| **vga** | Un USB per instal·lar en un equip amb pantalla |
| **serial** | El mateix, per a equips sense pantalla (consola sèrie a 115200) |
| **nano** | Es copia directament a una targeta o disc, ja instal·lat |

Es baixa d'un mirall de la llista oficial: <https://opnsense.org/download/>.

## Comprovar-la abans d'engegar-la

El mirall no és d'OPNsense: és d'una empresa o universitat que el deixa. La **suma** diu si la descàrrega ha arribat sencera. La **signatura** diu si la imatge és d'OPNsense.
Per a les dues coses cal baixar quatre fitxers:

```text
OPNsense-26.7-dvd-amd64.iso.bz2            la imatge
OPNsense-26.7-checksums-amd64.sha256       les sumes
OPNsense-26.7-dvd-amd64.iso.sig            la signatura
OPNsense-26.7.pub                          la clau pública
```

```bash
./verifica.sh OPNsense-26.7-dvd-amd64.iso.bz2 OPNsense-26.7.pub
```

```text
OPNsense-26.7-dvd-amd64.iso.bz2: OK
Verified OK
```

??? example "El guió"
    ```bash
    --8<-- "exemples/verifica.sh"
    ```

!!! danger "🔒 Seguretat: la clau, d'un altre lloc"
    Si algú ha canviat la imatge al mirall, també hi pot haver canviat la suma, la signatura i la clau. La clau s'ha de comparar amb una d'**un altre lloc**: l'anunci de la versió
    al fòrum d'OPNsense, o el fitxer <https://pkg.opnsense.org/releases/mirror/README>, que és del mateix projecte.

## Instal·lar-lo

La imatge engega un sistema provisional. A la pantalla d'entrada:

1. Usuari `installer`, contrasenya `opnsense`.
2. Teclat: el teu.
3. Sistema de fitxers: **ZFS**, amb un sol disc, tipus *stripe*.
4. Canvia la contrasenya de `root` **aquí mateix**, quan ho ofereix.
5. *Complete install*, treu la imatge i reinicia.

ZFS permet fer [instantànies](l03-copies.md) abans d'actualitzar. Amb l'altre sistema, UFS, no n'hi ha.

## La consola

Després d'entrar com a `root` surt aquest menú, que et salvarà més d'una vegada:

```text
  0) Logout                              7) Ping host
  1) Assign interfaces                   8) Shell
  2) Set interface IP address            9) pfTop
  3) Reset the root password            10) Firewall log
  4) Reset to factory defaults          11) Reload all services
  5) Power off system                   12) Update from console
  6) Reboot system                      13) Restore a backup
```

### 1 · Quina targeta és cada zona

OPNsense no sap quin cable va a internet. Opció **1**:

| Pregunta | Resposta |
| --- | --- |
| LAGGs? VLANs? | `n` a les dues |
| WAN interface name | `vtnet1` |
| LAN interface name | `vtnet0` |
| Optional interface 1 name | `vtnet2` (la DMZ) |

Els noms depenen de la targeta: `vtnet` és la de les màquines virtuals amb VirtIO, `igb` i `ix` són d'Intel, `em` és la que dona VirtualBox. Per saber quina és quina, mira l'adreça
**MAC** a la configuració de la màquina virtual.

### 2 · Les adreces

Opció **2**, una vegada per a cada zona:

| Zona | Adreça | Passarel·la | DHCP |
| --- | --- | --- | --- |
| LAN | `192.168.10.1/24` | cap | sí, de `.100` a `.199` |
| OPT1 (DMZ) | `172.16.0.1/24` | cap | no |
| WAN | `10.0.0.2/24` | `10.0.0.1` | no |

IPv6: `n` a tot, en aquest curs. Al final pregunta *Do you want to change the web GUI protocol from HTTPS to HTTP?* La resposta és sempre **no**.

!!! danger "🔒 Seguretat: la passarel·la només a la WAN"
    Si poses una passarel·la a la LAN o a la DMZ, OPNsense es pensa que és una altra sortida a internet. Hi fa NAT, i les regles es comporten de manera estranya.

## Errors típics

| Símptoma | Causa | Solució |
| --- | --- | --- |
| `file copy failed` durant la instal·lació | Poca RAM | 3 GB com a mínim |
| No es pot entrar al web des de la LAN | LAN i WAN estan intercanviades | Opció 1 una altra vegada, mirant les MAC |
| El client no rep adreça | Un altre DHCP a la mateixa xarxa, o la xarxa virtual no és la que toca | Comprova a quin pont està connectada cada targeta |
| `Verification failure` | La signatura és de la imatge **descomprimida** | Descomprimeix-la i torna-ho a provar. Si encara falla, no la facis servir |

## Comprova què has après

??? question "La suma SHA256 és correcta. Per què cal també la signatura?"
    Perquè la suma surt del mateix mirall. Qui pot canviar la imatge pot canviar la suma. La signatura només la pot fer qui té la clau **privada** d'OPNsense.

??? question "Has deixat el DHCP apagat a la DMZ. Per què?"
    Perquè els servidors tenen adreça fixa: les regles en depenen. Si un servidor canvia d'adreça, una regla pot acabar obrint la porta d'un altre.
