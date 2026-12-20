# L7 · Una xarxa de convidats

!!! abstract "En 1 minut"
    Les visites volen internet. No els has de donar la teva xarxa. Amb una **VLAN**, un **portal** i un **límit de velocitat** tenen el que volen i no toquen res.

## Demo

<div class="demo" data-demo="l07-portal"></div>

??? example "La demo en text"
    ```text
    --8<-- "docs/demos/l07-portal.txt"
    ```

## Quatre peces

### 1 · La VLAN

Una VLAN és una xarxa **separada** que va pel mateix cable, amb un número enganxat a cada trama. *Interfaces ‣ Devices ‣ VLAN*

![La VLAN](assets/captures/vlan.png)

Es crea sobre la targeta de la LAN, amb l'etiqueta **20**. Després se li dona zona i adreça a *Interfaces ‣ Assignments*: `CONVIDATS`, `192.168.20.1/24`.

![Les assignacions](assets/captures/assignacions.png)

Falta l'altra meitat, que **no** és al tallafocs: el commutador ha de portar la VLAN 20 etiquetada fins al tallafocs, i el punt d'accés ha de posar-hi la xarxa Wi-Fi de visites. A Proxmox, el pont ha de tenir
marcat *VLAN aware*.

### 2 · Les regles

Una zona nova no deixa passar **res**. Cal afegir-hi:

| # | Acció | Destinació | Port | |
| --- | --- | --- | --- | --- |
| 1 | Pass | This Firewall | 53 | DNS |
| 2 | Pass | This Firewall | 8000-10000 TCP | La pàgina del portal |
| 3 | **Block** | `XARXES_PRIVADES` | any | Cap xarxa de l'empresa |
| 4 | **Block** | This Firewall | any | Ni el tallafocs |
| 5 | Pass | any | `PORTS_WEB` | Navegar |

La 4 cal encara que hi hagi la 3: el tallafocs també té una adreça a la WAN, i si és pública no és a `XARXES_PRIVADES`.

### 3 · El portal captiu

1. *System ‣ Access ‣ Servers*: un servidor nou de tipus **Voucher**, que es digui `Vals`.
2. *Services ‣ Captive Portal ‣ Administration*: una zona sobre `CONVIDATS`, autenticació `Vals`, *Idle timeout* 60 i *Hard timeout* 240 minuts.
3. *Vouchers ‣ Create vouchers*: quants, i quant duren.

![Els vals](assets/captures/portal-vals.png)

El convidat veu això, i fins que no hi posa el val no surt enlloc:

![El portal](assets/captures/portal-convidat.png)

### 4 · El límit

*Firewall ‣ Shaper*. Una **canonada** (*pipe*) de 5 Mbit/s i una **regla** que hi envia el trànsit.

![El límit](assets/captures/shaper.png)

La columna *Mask* és la clau. Amb *destination*, cada convidat té **els seus** 5 Mbit/s. Buida, se'ls reparteixen entre tots. Al laboratori: **4,8 Mbit/s** per al convidat i uns **770** per a
pc01, a la mateixa prova.

## Tot alhora, amb un guió

??? example "`convidats.py`"
    ```python
    --8<-- "exemples/convidats.py"
    ```

El servidor de vals s'ha de crear abans al web: aquesta pantalla encara no té API.

!!! danger "🔒 Seguretat: el que el portal no fa"
    - **No xifra la Wi-Fi.** Qui hi ha a prop pot escoltar. Posa-hi WPA3, o WPA2 amb una clau, a més del portal.
    - **No identifica.** Identifica una MAC, i una MAC es copia en deu segons.
    - La pàgina va per **HTTP** si no li poses certificat. No demanis mai contrasenyes de l'empresa en un portal sense certificat. Amb certificat i usuaris del domini: [L13](l13-usuaris.md).
    - Dins de la VLAN, un convidat veu els altres. El punt d'accés té una opció per aïllar-los (*client isolation*): activa-la.

## Errors típics

| Símptoma | Causa | Solució |
| --- | --- | --- |
| No rep adreça | La VLAN no arriba: falta etiquetar un port del commutador | Prova amb un equip en un port de la VLAN 20 |
| No surt el portal | El convidat ha obert una web **HTTPS** | Els mòbils el troben sols. En un PC, obre una web que sigui `http://` |
| El portal surt però no carrega | Falta la regla 2 o la del DNS | Live View, filtrant per la zona |
| El límit no es nota | La regla del *shaper* va en l'altre sentit | Baixada: *out* cap al convidat. Pujada: *in* |

## Comprova què has après

??? question "Per què una VLAN i no un altre rang d'adreces a la mateixa xarxa?"
    Perquè un altre rang no separa res. Qualsevol convidat es canvia l'adreça i ja és a la LAN. Amb VLAN, les trames no hi arriben.

## Repte

Les impressores han d'estar en una VLAN pròpia. Els PC de la LAN hi han de poder imprimir, i elles no han de poder anar **enlloc**, ni a internet. Quines regles fan falta?

??? success "Solució"
    A la **LAN**, abans del bloqueig de xarxes privades: passar cap a l'àlies `IMPRESSORES`, ports 631 i 9100. A la VLAN d'impressores, **cap**: sense regles no surt res, i les respostes tornen per
    l'estat. Si el fabricant demana internet per al tòner, la resposta és no.
