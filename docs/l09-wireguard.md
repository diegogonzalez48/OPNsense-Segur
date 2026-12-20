# L9 · WireGuard

!!! abstract "En 1 minut"
    Una VPN petita i ràpida, amb un parell de claus a cada costat. Qui no té la clau **no rep cap resposta**, ni un «no». És la manera d'administrar el tallafocs des de fora.

## Demo

<div class="demo" data-demo="l09-wireguard"></div>

??? example "La demo en text"
    ```text
    --8<-- "docs/demos/l09-wireguard.txt"
    ```

`open|filtered` vol dir que nmap **no ho sap**: hi pot haver alguna cosa o no res.

## Com funciona

Cada equip té una clau **privada**, que no surt mai d'ell, i una de **pública**, que dona als altres. Per a cada client, el tallafocs apunta dues coses: la seva clau pública i **quina adreça pot fer servir**.

| | Tallafocs | Portàtil |
| --- | --- | --- |
| Adreça del túnel | `10.99.0.1/24` | `10.99.0.2/32` |
| Té | La seva privada i la pública del portàtil | La seva privada i la pública del tallafocs |
| *Allowed IPs* | `10.99.0.2/32` | `10.99.0.1/32`, `172.16.0.0/24` |

*Allowed IPs* vol dir dues coses alhora: **què hi envio** i **què n'accepto**. Al tallafocs, sempre una `/32` per client. Amb una xarxa sencera, un client es podria fer passar per un altre.

## Muntar-ho

**1 · Al portàtil**, les claus. La privada no en surt:

```bash
umask 077
wg genkey > /etc/wireguard/portatil.key
wg pubkey < /etc/wireguard/portatil.key
```

**2 · Al tallafocs**, *VPN ‣ WireGuard*:

![WireGuard](assets/captures/wireguard.png)

| Pestanya | Què hi poses |
| --- | --- |
| *Instances* | Nom `administradors`, la roda genera les claus, port `51820`, *Tunnel address* `10.99.0.1/24` |
| *Peers* | La clau **pública** del portàtil, *Allowed IPs* `10.99.0.2/32`, una *Pre-shared key* generada |
| A baix | **Enable WireGuard** i *Apply* |

També hi ha *Peer generator*, que fa la configuració amb un codi QR. És còmode, però la clau privada es crea al **tallafocs**: fes-ho servir només si l'has d'ensenyar a una pantalla que tens al davant.

**3 · Les regles.** N'hi ha de dues menes i cal no confondre-les:

| Zona | Regla | Per a què |
| --- | --- | --- |
| **WAN** | Pass UDP, WAN address, 51820 | Que el túnel es pugui fer |
| **WireGuard (Group)** | Pass TCP `10.99.0.0/24` → This Firewall, 443 | Administrar |
| **WireGuard (Group)** | Pass TCP `10.99.0.0/24` → `SERVIDORS_WEB`, 22 | Entrar als servidors |

**4 · El client:**

```ini
[Interface]
PrivateKey = …
Address = 10.99.0.2/32

[Peer]
PublicKey = (la del tallafocs)
PresharedKey = …
Endpoint = 10.0.0.2:51820
AllowedIPs = 10.99.0.1/32, 172.16.0.0/24
PersistentKeepalive = 25
```

??? example "`vpn.py`: el mateix amb un guió"
    ```python
    --8<-- "exemples/vpn.py"
    ```

![L'estat](assets/captures/wireguard-estat.png)

!!! danger "🔒 Seguretat: WireGuard no coneix persones"
    Només coneix **claus**. No hi ha usuari, contrasenya ni segon factor. Si et roben el portàtil, qui el tingui entra. Per això:

    - El disc del portàtil, **xifrat**.
    - Un *peer* per **aparell**, amb nom. El dia que es perdi, saps quin has d'esborrar.
    - Darrere de la VPN, el tallafocs **encara** demana contrasenya i segon factor.

    Per a molta gent, i quan cal saber qui és qui, [OpenVPN](l10-openvpn.md).

## Errors típics

| Símptoma | Causa | Solució |
| --- | --- | --- |
| No hi ha *handshake* | Port blocat, o una clau pública canviada | Live View a la WAN, i compara les claus |
| Hi ha *handshake* però no passa res | Falten les regles de *WireGuard (Group)* | |
| `fopen: Permission denied` a Ubuntu 26.04, com a root | AppArmor només deixa que `wg` llegeixi dins d'`/etc/wireguard` | Desa-hi les claus |
| Es talla al cap d'una estona quieta | Un NAT pel camí ha oblidat la connexió | `PersistentKeepalive = 25` |
| Va amb webs petites i es penja amb les grans | La MTU | Prova amb 1380 als dos costats |

## Comprova què has après

??? question "Per què UDP i no contestar és millor que TCP i dir que no?"
    Un port TCP obert es veu amb un escaneig, i ja és una pista. WireGuard només contesta a qui ja ha demostrat que té una clau bona. Per als altres, allà no hi ha res.

??? question "AllowedIPs = 0.0.0.0/0 al client. Què canvia?"
    **Tot** el trànsit del portàtil va per la VPN, també internet. Protegeix en una Wi-Fi d'hotel, però gasta la línia de l'empresa i cal una regla que el deixi sortir.
