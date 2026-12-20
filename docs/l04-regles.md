# L4 · Regles i àlies

!!! abstract "En 1 minut"
    Cada zona té una llista de regles. Es llegeix **de dalt a baix i guanya la primera que encaixa**. El que no encaixa amb cap, no passa. La feina és que la llista sigui curta i que cada
    línia tingui un motiu.

## Demo

<div class="demo" data-demo="l04-regles"></div>

??? example "La demo en text"
    ```text
    --8<-- "docs/demos/l04-regles.txt"
    ```

## Com pensa el tallafocs

1. El paquet **entra** per una targeta. Es mira la llista d'**aquella** zona.
2. Si encaixa amb una regla, s'aplica i s'acaba. Això és el *quick*, que ve marcat.
3. Si no encaixa amb cap, es bloca i queda al registre com a *Default deny*.
4. Si passa, s'apunta l'estat i la resposta torna sola.

Per tant, perquè pc01 arribi a web01 la regla va a la **LAN**, que és per on entra. No a la DMZ.

De sèrie:

| Zona | Què hi ha |
| --- | --- |
| LAN | *Default allow LAN to any rule*: **tot** passa |
| DMZ i qualsevol de nova | Res: no surt ni a internet |
| WAN | Res |

La regla de la LAN és còmoda per al primer dia i massa per a tots els altres.

## Primer, els àlies

Un àlies posa **nom** a una llista d'adreces o ports. *Firewall ‣ Aliases*

![Els àlies](assets/captures/alies.png)

| Àlies | Tipus | Contingut |
| --- | --- | --- |
| `ADMINISTRADORS` | Host(s) | `192.168.10.50` |
| `SERVIDORS_WEB` | Host(s) | `172.16.0.10` |
| `PORTS_WEB` | Port(s) | `80`, `443` |
| `XARXES_PRIVADES` | Network(s) | `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` |

El dia que hi hagi un segon servidor, s'afegeix a l'àlies i no es toca cap regla.

## La política, en una taula

Abans de tocar res, escriu-la. Aquesta és la del [lab 1](labs/lab1-zones.md):

| De ↓ a → | Tallafocs | DMZ | Internet | LAN |
| --- | --- | --- | --- | --- |
| **LAN** | DNS i ping | Webs | Webs | — |
| **Administradors** | Web d'administració | Webs | Webs | — |
| **DMZ** | DNS | — | Actualitzacions (web) | **Res** |
| **Internet** | **Res** | La web publicada | — | **Res** |

I després, les regles. *Firewall ‣ Rules*, i dalt a l'esquerra tries la zona:

![Les regles de la LAN](assets/captures/regles-lan.png)

| # | Acció | Origen | Destinació | Port | |
| --- | --- | --- | --- | --- | --- |
| 1 | Pass | `ADMINISTRADORS` | This Firewall | 443 | administrar |
| 2 | Block | any | This Firewall | 443 | ningú més |
| 3 | Pass | LAN network | This Firewall | 53 | DNS, només el nostre |
| 4 | Pass | LAN network | This Firewall | ICMP | ping |
| 5 | Pass | LAN network | `SERVIDORS_WEB` | `PORTS_WEB` | la DMZ |
| 6 | **Block** | any | `XARXES_PRIVADES` | any | cap altra xarxa interna |
| 7 | Pass | LAN network | any | `PORTS_WEB` | navegar |

Les regles **6 i 7 van juntes**. Per a OPNsense, «internet» no existeix: *any* vol dir qualsevol lloc, també la DMZ i la xarxa que afegiràs l'any que ve. Per això, abans de cada
«cap a any», es bloquen les xarxes privades.

![Una regla per dins](assets/captures/regles-lan-edita.png)

!!! tip "La pantalla nova"
    A la 26.7, *Firewall ‣ Rules* és la pantalla **nova**, la que tens a la captura. Molts tutorials i vídeos encara ensenyen l'antiga. Els conceptes són els mateixos; canvien
    l'aspecte i el nom d'algun camp. Res no s'aplica fins que prems **Apply**.

## Mirar què passa

*Firewall ‣ Log Files ‣ Live View* és la primera pantalla que has d'obrir quan una cosa «no va».

![El registre en directe](assets/captures/registre.png)

La columna *Label* diu **quina regla** ha decidit. Per això cada regla ha de tenir una descripció que s'entengui. Només surten les regles amb *Log* marcat i el bloqueig de sèrie: marca'l a
totes les de bloquejar i a les d'accés a l'administració.

| Eina | On és | Quan |
| --- | --- | --- |
| Live View | *Firewall ‣ Log Files* | Qui ha blocat aquest paquet? |
| States | *Firewall ‣ Diagnostics* | Quines connexions hi ha ara? |
| Packet Capture | *Interfaces ‣ Diagnostics* | El paquet arriba, almenys? |

!!! danger "🔒 Seguretat: les quatre regles que fan mal"
    1. **any → any** en una zona, «i ja ho arreglarem».
    2. Una de bloquejar **sota** una que ho deixa passar tot: no actua mai.
    3. La **temporal** del proveïdor, de fa tres anys.
    4. La que no té descripció, i que ningú no gosa esborrar.

    Totes quatre són al [lab 2](labs/lab2-heretat.md).

## Errors típics

| Símptoma | Causa | Solució |
| --- | --- | --- |
| He blocat una cosa i encara passa | La connexió ja tenia un estat | *Firewall ‣ Diagnostics ‣ States ‣ Actions ‣ Reset* |
| La regla no fa res | Està a la zona de **destinació**, o n'hi ha una altra a sobre | Va a la zona per on entra el paquet |
| He canviat la regla i tot segueix igual | No has premut **Apply** | |
| Ping va i el web no | Has deixat ICMP, no TCP | Mira el protocol |

## Comprova què has après

??? question "Pass o Block ja s'entén. Quan faries servir Reject?"
    Quan qui pregunta és dels teus. *Block* no contesta, i l'equip s'espera fins que es cansa. *Reject* diu que no de seguida. A la WAN, sempre *Block*: no cal donar conversa.

??? question "Canvies de lloc les regles 6 i 7. Què passa?"
    Que pc01 pot entrar a qualsevol **web** de qualsevol xarxa interna, perquè «any» hi encaixa abans d'arribar al bloqueig.

## Repte

L'equip de comptabilitat, `192.168.10.30`, només ha de poder arribar a `https://seu.agenciatributaria.gob.es` i al DNS. Quines regles caldrien i quin problema hi veus?

??? success "Solució"
    Un àlies de tipus *Host(s)* amb el nom, una regla que el deixi passar al port 443 i a sota una que bloqui la resta per a `192.168.10.30`, totes dues **abans** de la 7. El problema: l'àlies es tradueix
    a adreces cada pocs minuts. Si la web és darrere d'un servei compartit, hi passaran altres webs, i si canvia d'adreça, fallarà una estona. Per nom, filtra millor el DNS o un *proxy*.
