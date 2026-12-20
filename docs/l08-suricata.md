# L8 · Suricata: detectar i aturar

!!! abstract "En 1 minut"
    Les regles del tallafocs miren **qui** parla amb **qui**. Suricata mira **què es diuen**. La web publicada ha d'estar oberta a tothom; amb Suricata, l'atac que hi arriba es pot veure i, després,
    tallar.

## Demo

<div class="demo" data-demo="l08-suricata"></div>

??? example "La demo en text"
    ```text
    --8<-- "docs/demos/l08-suricata.txt"
    ```

## Mirar (IDS) o aturar (IPS)

| | IDS | IPS |
| --- | --- | --- |
| *Capture mode* | PCAP live mode | Netmap |
| Què fa | Copia el trànsit i avisa | És al mig: pot tallar |
| Si s'equivoca | Una alerta de més | **Una empresa sense servei** |
| Quan | Les primeres setmanes | Quan ja coneixes les alertes |

Sempre en aquest ordre. Qui engega l'IPS el primer dia, l'apaga el segon.

## Engegar-lo

*Services ‣ Intrusion Detection ‣ Administration*

![Els ajustos](assets/captures/ids.png)

1. **Abans**: *Interfaces ‣ Settings*, i comprova que *Hardware CRC*, *TSO* i *LRO* estan **desactivats**. Si no, l'IPS veu paquets estranys.
2. *Settings*: *Enabled*, interfície **WAN**.
3. *Advanced mode* ‣ *Home networks*: les xarxes **teves**, i prou.
4. *Download*: marca pocs conjunts, *Enable selected* i **Download & Update Rules**.

| Conjunt d'ET Open | Què busca |
| --- | --- |
| `emerging-scan` | Escanejos: nmap, sqlmap… |
| `emerging-web_server` | Atacs a servidors web |
| `emerging-exploit` | Vulnerabilitats conegudes |
| `emerging-attack_response` | Senyals que un atac ha funcionat |

Pocs i triats. Més conjunts són més RAM, més feina i més falses alarmes. Amb aquests quatre, Suricata va ocupar uns **210 MB**.

!!! warning "«Home networks» i la WAN privada"
    De sèrie, *Home networks* inclou totes les xarxes privades. Al laboratori la WAN també ho és, i Suricata no distingeix kali de casa: moltes regles busquen «de fora cap a dins» i **no salta cap
    alerta**. Per això el guió hi posa la LAN, la DMZ i **només** l'adreça `10.0.0.2/32` de la WAN.

## Llegir les alertes

Pestanya *Alerts*:

![Les alertes](assets/captures/ids-alertes.png)

Davant d'una alerta, quatre preguntes:

1. **D'on ve?** De fora, és soroll normal. **De dins cap a fora** és una altra cosa: un equip nostre es porta malament.
2. **Ens afecta?** Un atac contra Oracle quan no tens Oracle no és res.
3. **Ha funcionat?** Mira el registre del servidor.
4. **N'hi ha més** de la mateixa adreça?

A la demo, un sol escaneig amb nmap fa **gairebé 2.000 alertes**. L'alerta important d'aquell dia podria ser la 1.500.

## Aturar

Canviar a Netmap **no atura res**. Les regles d'ET Open venen amb acció *alert*. Cal una **política** que les canviï. *Intrusion Detection ‣ Policy*

![La política](assets/captures/ids-politica.png)

| Camp | Valor |
| --- | --- |
| Rulesets | Buit: tots els que tens |
| Action | *Alert* |
| New action | **Drop** |

A la demo es veu: el navegador normal entra i l'escàner es queda esperant. La columna *Action* passa d'*allowed* a *blocked*.

??? example "`ids.py`"
    ```python
    --8<-- "exemples/ids.py"
    ```

!!! danger "🔒 Seguretat: el que Suricata no veu"
    - **El que va xifrat.** D'una web HTTPS només en veu el nom i poca cosa més. Per mirar a dins cal un *proxy* invers amb el certificat, i un WAF.
    - **El que és nou.** Busca atacs coneguts.
    - **Qui canvia el nom.** La regla d'nmap busca el seu nom a la petició. `curl` amb el nom d'un navegador hi passa.

    És una alarma, no un mur. El mur són les regles i els servidors actualitzats.

## Errors típics

| Símptoma | Causa | Solució |
| --- | --- | --- |
| Cap alerta | No has baixat les regles, o *Home networks* inclou la WAN | *Download*, i la taula de dalt |
| Amb l'IPS, internet va a batzegades | L'acceleració de la targeta | *Interfaces ‣ Settings* |
| Alertes però cap *blocked* | Falta la política, o el mode és PCAP | |
| Molta CPU | Massa conjunts | Treu els de serveis que no tens |

## Comprova què has après

??? question "Suricata, a la WAN o a la LAN?"
    A la **WAN** veu tot el soroll d'internet i tothom surt amb l'adreça del tallafocs. A la **LAN** veu quin PC ha fet què. Per a l'IPS de la web publicada, WAN. Per trobar un PC infectat, LAN.

??? question "Tens una falsa alarma amb un client important. Apagues l'IPS?"
    No: busques aquella regla pel **SID**, i la poses en *alert* a *Policy ‣ Rule adjustments*. La resta continua aturant.
