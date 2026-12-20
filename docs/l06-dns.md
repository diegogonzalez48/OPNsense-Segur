# L6 · DHCP i DNS

!!! abstract "En 1 minut"
    Qui controla el DNS controla on va tothom. OPNsense en fa dues coses útils: **no respon** als dominis dolents i **xifra** les preguntes que surten a fora. Només funciona si ningú no pot
    fer servir un altre DNS.

## Demo

<div class="demo" data-demo="l06-dns"></div>

??? example "La demo en text"
    ```text
    --8<-- "docs/demos/l06-dns.txt"
    ```

## DHCP: Dnsmasq

*Services ‣ Dnsmasq DNS & DHCP ‣ DHCP ranges*. Ve engegat a la LAN.

![Els rangs](assets/captures/dnsmasq-rangs.png)

| Què | On |
| --- | --- |
| El rang de cada zona | *DHCP ranges* |
| Una adreça fixa per a un equip | *Hosts*: la MAC i l'adreça, **fora** del rang |
| Qui hi ha ara | *Leases* |

Per a una xarxa gran o per a dos tallafocs alhora hi ha **Kea**, al mateix menú. Fes-ne servir un o l'altre, mai tots dos a la mateixa zona.

!!! warning "Una adreça no és una identitat"
    Qualsevol es pot posar a mà l'adreça d'un altre. Una regla per a `192.168.10.50` para els despistats, però no qui ho vol fer malament. Per això l'administració també demana contrasenya i
    [segon factor](l11-bastionatge.md).

## DNS: Unbound

Unbound és qui contesta al port 53. *Services ‣ Unbound DNS*

### Noms de dins

*Overrides*: `intranet.empresa.lab` → `172.16.0.10`. Des de dins s'hi arriba pel nom i sense passar per internet.

### Llistes de bloqueig

*Blocklists*

![Les llistes](assets/captures/unbound-llistes.png)

Quan algú demana un domini de la llista, la resposta és `0.0.0.0`. El programa maliciós no troba casa seva i l'enllaç del correu no s'obre.

| Comença per | Per què |
| --- | --- |
| *Threat Intelligence Feeds – Medium* | Programari maliciós i estafes. Gairebé mai no s'equivoca |
| Després, una de publicitat | Trencarà alguna web. Tingues a punt *Allowlist Domains* |

La llista es baixa sola, i Unbound mira si ha canviat **un cop per minut**: espera't una mica abans de dir que no va.

### Preguntes xifrades: DNS over TLS

Sense xifrar, l'operador veu i pot canviar totes les preguntes. *DNS over TLS*

![DNS over TLS](assets/captures/unbound-dot.png)

| Camp | Valor |
| --- | --- |
| Server IP | `9.9.9.9` i `149.112.112.112` |
| Server Port | `853` |
| **Verify CN** | `dns.quad9.net` |

!!! danger "🔒 Seguretat: sense «Verify CN» no serveix"
    La connexió va xifrada, però no se sap **amb qui**. Qui es posi al mig contestarà el que vulgui. És un camp que es pot deixar buit, i molta gent ho fa.

I comprova-ho. En preparar aquest curs, el guió va crear l'entrada amb el camí equivocat de l'API. Tot semblava bé i els noms es resolien **quan es resolien**. Una captura ho va dir en un segon: sortia UDP, i no TCP.

```bash
tcpdump -ni vtnet1 port 53 or port 853
```

Si tot va bé, al port 53 no hi surt **res**.

### Que no se'l saltin

Una llista de bloqueig no serveix si el PC pregunta a `8.8.8.8`. La regla 7 de la [L4](l04-regles.md) només deixa sortir els ports web, i la 3 només deixa preguntar al tallafocs.

Queda el **DNS over HTTPS** dels navegadors: va pel 443 i sembla una web. Hi ajuda la llista *DoH/VPN/TOR/Proxy Bypass*, i en una empresa es desactiva per política al navegador.

## Tot alhora, amb un guió

??? example "`dns.py`"
    ```python
    --8<-- "exemples/dns.py"
    ```

## Errors típics

| Símptoma | Causa | Solució |
| --- | --- | --- |
| Cap nom no es resol, `SERVFAIL` | El rellotge del tallafocs va malament, i DNSSEC i TLS fallen | *System ‣ Settings ‣ General* i *Network Time* |
| Una web concreta no va | És a la llista | *Blocklists ‣ Tester*, i *Allowlist Domains* |
| La llista no bloca | Encara no ha passat el minut, o el PC té el nom a la memòria | `ipconfig /flushdns` o `resolvectl flush-caches` |
| El port 53 està ocupat | Dnsmasq i Unbound volen el mateix | Dnsmasq ha de tenir el `53053`, com ve de sèrie |

## Comprova què has après

??? question "Què fa DNSSEC que no faci DNS over TLS?"
    DNS over TLS protegeix **el camí** fins a Quad9. DNSSEC comprova que **la resposta** és la que va signar el propietari del domini, encara que Quad9 menteixi. Calen tots dos.

??? question "Al domini dolent li toca 0.0.0.0. Per què no es posa una pàgina que digui «blocat»?"
    Perquè gairebé tot és HTTPS. El tallafocs no té el certificat d'aquell domini, i l'usuari veuria un error de certificat encara més estrany.
