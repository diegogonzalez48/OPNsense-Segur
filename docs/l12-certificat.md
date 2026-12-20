# L12 · DNS dinàmic i Let's Encrypt

!!! abstract "En 1 minut"
    El **DNS dinàmic** fa que un nom apunti sempre a la teva adreça, encara que l'operador la canviï. **Let's Encrypt** dona un certificat que tots els navegadors coneixen. El truc és fer-ho
    **sense obrir cap port**: es demostra que el domini és teu escrivint al DNS.

## Demo

<div class="demo" data-demo="l12-certificat"></div>

??? example "La demo en text"
    ```text
    --8<-- "docs/demos/l12-certificat.txt"
    ```

## DNS dinàmic

Cal el connector `os-ddclient`: *System ‣ Firmware ‣ Plugins*. Després, *Services ‣ Dynamic DNS ‣ Settings*.

![DNS dinàmic](assets/captures/ddns.png)

| Camp | Valor |
| --- | --- |
| Service | El teu proveïdor. N'hi ha de gratuïts, com deSEC o DuckDNS |
| Username i Password | Un **token** només per a això, mai la contrasenya del compte |
| Hostname(s) | `fw01.empresa.cat` |
| Check ip method | *Interface*, i la WAN |
| Force SSL | Sí. Sense, el token va en clar |

??? example "`ddns.py`"
    ```python
    --8<-- "exemples/ddns.py"
    ```

!!! warning "Si l'adreça de la WAN no és pública, no servirà"
    Amb *Interface*, el connector només publica adreces públiques de debò. Si la WAN té una adreça privada (`192.168.…`, `10.…`) o de CGNAT (de `100.64` a `100.127`), **no fa res i no avisa** si no mires
    el registre. Tant se val: a una adreça així no hi arribaria ningú. Cal demanar-ne una de pública a l'operador, o fer servir IPv6.

## El certificat

### Quina validació triar

| | HTTP-01 | **DNS-01** |
| --- | --- | --- |
| Com ho demostres | Let's Encrypt entra al teu port 80 | Escrius un registre `TXT` al DNS |
| Ports oberts | El 80, a tot internet | **Cap** |
| Equips interns | No | Sí, també si no es veuen des de fora |
| Cal | Poca cosa | Un DNS amb API |

Per a un tallafocs, **sempre DNS-01**.

### Muntar-ho

Connector `os-acme-client`, i *Services ‣ ACME Client*:

1. *Settings*: engegat, amb *Auto Renewal*.
2. *Accounts*: **primer** amb *Let's Encrypt Test CA*. La de debò et bloca una setmana si t'equivoques massa vegades.
3. *Challenge Types*: *DNS-01*, el teu proveïdor i un token.
4. *Automations*: *Restart OPNsense Web UI*.
5. *Certificates*: el nom, el compte, la validació i l'automatització. Botó d'emetre.
6. Quan funcioni, el mateix amb *Let's Encrypt*, i tria'l a *System ‣ Settings ‣ Administration ‣ SSL Certificate*.

![Els certificats](assets/captures/acme-certificats.png)

??? example "`certificat_acme.py`"
    ```python
    --8<-- "exemples/certificat_acme.py"
    ```

### Duren cada vegada menys

| Des de | Duració normal |
| --- | --- |
| Fins ara | 90 dies |
| **10 de febrer de 2027** | **64 dies** |
| 16 de febrer de 2028 | 45 dies |

Renovar a mà ja no és una opció. I sense l'automatització del pas 4, el certificat es renova i el web **continua ensenyant el vell**.

!!! danger "🔒 Seguretat: el token del DNS val més que el certificat"
    Qui pot escriure al teu DNS pot demanar certificats **en nom teu** i desviar el correu. Per això:

    - Un token que només toqui **una zona**; si el proveïdor en sap, només el registre `_acme-challenge`. Al laboratori s'ha fet així, i la clau d'ACME **no** pot canviar cap altre nom.
    - Un token per al DDNS i un altre per a ACME.
    - Els certificats de Let's Encrypt són **públics**: el nom surt als registres de transparència. No hi posis `vpn-comptabilitat-antiga`.

    Que el web tingui un bon certificat no vol dir que s'hagi d'obrir a internet. Continua tancat, com a la [L2](l02-acces.md).

## Com s'ha provat

Amb **Pebble**, el servidor de proves que fa Let's Encrypt, i un DNS propi amb RFC 2136. No s'ha demanat cap certificat a la de debò, ni s'ha provat cap proveïdor comercial de DNS.

## Errors típics

| Símptoma | Causa | Solució |
| --- | --- | --- |
| El certificat surt com a no vàlid | Encara fas servir la CA de proves | Canvia el compte |
| `rateLimited` | Massa intents amb la de debò | Espera, i fes les proves a la de proves |
| El registre `TXT` no es troba | El DNS triga a escampar-se | *DNS Sleep Time*, 60 o 120 segons |
| `HTTP_REFERER does not match` en entrar pel nom | OPNsense no sap que es diu així | *Alternate Hostnames* |
| El nom no canvia quan canvia l'adreça | Connector aturat, o WAN privada | *Services ‣ Dynamic DNS ‣ Log File* |

## Comprova què has après

??? question "Per què no val un certificat de Let's Encrypt per a la VPN de la L10?"
    Per al servidor podria anar, però el client ha de confiar **només en la teva** autoritat. Si confia en Let's Encrypt, qualsevol que tingui un certificat seu s'hi pot fer passar. Autoritat pròpia per a
    qui és dels teus; pública per als navegadors de tothom.
