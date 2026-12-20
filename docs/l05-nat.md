# L5 · NAT: publicar un servei

!!! abstract "En 1 minut"
    El NAT canvia adreces. Amb el d'**origen**, tota l'empresa surt amb una sola adreça. Amb el de **destinació**, internet arriba a **un** servei de dins. Cada port que publiques és una
    porta al carrer.

## NAT d'origen: sortir

*Firewall ‣ NAT ‣ Source NAT*. De sèrie és **automàtic** i no s'ha de tocar: tot el que surt per la WAN porta l'adreça de la WAN.

Només es canvia a *Hybrid* quan vols una excepció, com ara sortir amb l'adreça compartida de [dos tallafocs](ampliacio/a1-ha.md).

## NAT de destinació: publicar

*Firewall ‣ NAT ‣ Destination NAT*. Els tutorials antics en diuen *Port Forward*.

![Destination NAT](assets/captures/nat-desti.png)

| Camp | Valor | |
| --- | --- | --- |
| Interface | WAN | Per on arriba |
| Protocol | TCP | |
| Destination | WAN address, port 80 | El que demana el client |
| Redirect Target IP | `172.16.0.10` | Qui ho atén de debò |
| Redirect Target Port | 80 | |
| Firewall rule | **Pass** | Deixa passar el que encaixa i res més |
| Log | Sí | És la porta del carrer |

La part de tallafocs és fàcil d'oblidar. Amb *Pass*, la mateixa línia ho fa tot. Amb *Manual*, has de fer una regla a la WAN, i la destinació és l'adreça **de dins** (`172.16.0.10`): el NAT es fa
**abans** de mirar les regles.

## Comprovar-ho des de fora

Des de kali, no des de pc01:

```bash
nmap -Pn -n -p 22,80,443,3389 10.0.0.2
```

```text
22/tcp   filtered ssh
80/tcp   open     http
443/tcp  filtered https
3389/tcp filtered ms-wbt-server
```

Ha de sortir obert **només** el que has publicat. Si en surt algun més, atura't i mira per què.

!!! danger "🔒 Seguretat: què no es publica mai"
    | Servei | Port | Què passa |
    | --- | --- | --- |
    | Escriptori remot | 3389 | És una de les entrades preferides del *ransomware* |
    | Fitxers de Windows | 445 | WannaCry va entrar per aquí |
    | Bases de dades | 1433, 3306, 5432 | Robots provant contrasenyes tot el dia |
    | Administració (Proxmox, càmeres, el mateix tallafocs) | 8006, 443… | Una vulnerabilitat i són a dins |

    Per a tot això, [VPN](l09-wireguard.md). Canviar el port no és protegir: un escaneig troba el 33389 en segons.

## Des de dins, amb el nom públic

pc01 vol entrar a la web amb el nom que fa servir tothom, i aquest nom apunta a la WAN. Hi ha dues solucions:

| Solució | Com |
| --- | --- |
| **DNS intern** (la bona) | A dins, el nom respon `172.16.0.10`: [L6](l06-dns.md) |
| *NAT reflection* | El tallafocs fa la volta. Amaga qui ha demanat què |

## Errors típics

| Símptoma | Causa | Solució |
| --- | --- | --- |
| Des de fora no arriba | El servidor té una altra passarel·la | La de web01 ha de ser `172.16.0.1` |
| Des de pc01 no va i des de fora sí | Ho proves amb l'adreça de la WAN | DNS intern |
| No hi arriba ningú, i la WAN és privada | *Block private networks* | Al laboratori es desmarca: [L2](l02-acces.md) |
| A casa tampoc | El router de l'operador fa un altre NAT | Publica'l també allà, o demana una adreça pública |

## Comprova què has après

??? question "El NAT és una mesura de seguretat?"
    No. Amaga adreces, i això fa que molts atacs no arribin de rebot. Qui protegeix són les regles. Amb IPv6 no hi ha NAT, i sense regles tot queda a la vista.

??? question "Has publicat el port 80 cap a web01. Entren a web01. Què poden fer a la LAN?"
    Amb les regles de la [L4](l04-regles.md), res: la DMZ no entra enlloc. Per això la web és a la DMZ i no a la LAN.
