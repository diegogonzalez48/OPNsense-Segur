# A1 · Alta disponibilitat

!!! abstract "En 1 minut"
    Dos tallafocs que en semblen un. Quan el principal cau, l'altre pren la seva adreça en uns segons. Calen tres coses: una **adreça compartida** (CARP), les **connexions copiades** (pfsync) i
    **una sola configuració** (XMLRPC).

## Demo

A la sessió de pc01 li apaguem el tallafocs enmig de la conversa:

<div class="demo" data-demo="a1-ha"></div>

??? example "La demo en text"
    ```text
    --8<-- "docs/demos/a1-ha.txt"
    ```

## Les adreces

| Zona | fw01 | fw02 | **Compartida** | VHID |
| --- | --- | --- | --- | --- |
| LAN | `192.168.10.2` | `192.168.10.3` | `192.168.10.1` | 1 |
| WAN | `10.0.0.11` | `10.0.0.12` | `10.0.0.2` | 2 |
| DMZ | `172.16.0.2` | `172.16.0.3` | `172.16.0.1` | 3 |
| SYNC | `10.255.255.1` | `10.255.255.2` | — | — |

Els equips només coneixen la compartida. **SYNC** és un cable directe entre els dos, i res més: hi va la contrasenya i la llista de connexions.

## Muntar-ho

Les targetes han d'estar **en el mateix ordre** als dos: `opt1` ha de ser la DMZ a tots dos.

| Pas | On | Què |
| --- | --- | --- |
| 1 | Els dos | Regla a SYNC: deixar passar de SYNC a *This Firewall* |
| 2 | Els dos | *System ‣ High Availability ‣ Settings*: *Synchronize all states via* SYNC i l'adreça de l'altre a *Synchronize Peer IP* |
| 3 | fw01 | *Synchronize Config*: l'adreça de fw02, l'usuari i els serveis a copiar |
| 4 | fw01 | *Interfaces ‣ Virtual IPs*: tres de tipus **CARP** |
| 5 | Els dos | *Firewall ‣ NAT ‣ Source NAT*: mode **Hybrid** |
| 6 | fw01 | Source NAT: LAN i DMZ surten amb `10.0.0.2` |
| 7 | fw01 | *High Availability ‣ Status*: *Synchronize and reconfigure all* |

??? example "`ha.py`"
    ```python
    --8<-- "exemples/ha.py"
    ```

A partir d'aquí, **tot es configura a fw01**. El que canviïs a fw02 es perd a la propera còpia.

## Què ha passat a les proves

| Prova | Resultat |
| --- | --- |
| Sessió interactiva en marxa | **Continua**. Una pausa de pocs segons |
| Ping al `192.168.10.1` | 13 o 14 perduts de 121, un cada 0,2 s: **uns 2,7 segons** |
| Una baixada de 6 MB en marxa | En cinc intents, **quatre es van tallar** a mitges |
| Les regles noves | Arriben a fw02 |
| Torna fw01 | Recupera el lloc tot sol |

La baixada es pot tallar perquè fw02 rep l'estat amb un petit retard, i amb molt trànsit de vegades ja no li quadren els números. La sessió tranquil·la sí que continua. Val la pena saber-ho **abans** de prometre a
ningú que «no es notarà».

!!! danger "🔒 Seguretat: el que no es copia"
    - El **mode** de Source NAT no es copia: el primer cop que falli fw01, la sortida pot canviar d'adreça.
    - Si es copien els usuaris, les **claus d'API** de fw02 desapareixen i hi valen les de fw01.
    - Es copia la configuració, **també els errors**. Dos tallafocs no són una còpia de seguretat.
    - Els dos han de tenir la **mateixa versió**. S'actualitza primer fw02, es prova, i després fw01.

## Errors típics

| Símptoma | Causa | Solució |
| --- | --- | --- |
| Els dos són *MASTER* | No es veuen: la xarxa virtual filtra el *multicast* o les MAC de CARP | A Proxmox, la casella **Firewall** de cada targeta, desmarcada |
| Just després de muntar-ho, fw02 és el *MASTER* | Mentre es copien les connexions, cada node baixa de categoria | Espera un o dos minuts |
| *Synchronize* dona error | Falta la regla a SYNC, o l'usuari | Pas 1 |
| Falla i ningú no té internet | Els clients tenen `.2` de passarel·la | DHCP ha de donar la compartida |
| Adreces repetides | Un altre equip de la xarxa fa servir el mateix **VHID** | Canvia'l |

## Comprova què has après

??? question "Hi ha dos tallafocs, però un sol commutador i una sola línia. Què has guanyat?"
    Poder actualitzar sense tallar, i aguantar que un s'espatlli. Si cau el commutador o l'operador, cau tot igualment. Busca sempre **el següent** punt únic.
