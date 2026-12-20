# E · OPNsense i FortiGate

!!! abstract "En 1 minut"
    Les idees són les mateixes i els noms canvien. Si n'entens un, l'altre s'aprèn en una tarda.

## El diccionari

| Idea | OPNsense | FortiGate (FortiOS) |
| --- | --- | --- |
| Regla | *Rule*, a la **zona d'entrada** | *Firewall Policy*, amb entrada **i sortida** |
| El que no encaixa | *Default deny* | *Implicit Deny* |
| Nom per a adreces | *Alias* | *Address* i *Address Group* |
| Nom per a ports | *Alias* de ports | *Service* |
| Publicar un servei | *Destination NAT* | *Virtual IP* (VIP) |
| Sortir a internet | *Source NAT*, automàtic | Casella **NAT** de cada política |
| Detectar intrusos | Suricata amb ET Open | IPS de FortiGuard |
| Filtrar webs | DNS d'Unbound | *Web Filter* i *DNS Filter* |
| Alta disponibilitat | CARP + pfsync | FGCP |
| Diversos tallafocs en un | No en té | VDOM |
| Configuració | `config.xml` | Fitxer de text `config … end` |
| Ordre de diagnosi | `tcpdump`, `pfctl -ss` | `diagnose sniffer packet`, `diagnose sys session` |

**La diferència que fa equivocar tothom:** a OPNsense, la regla de la LAN que diu *any* obre també la DMZ, i cal bloquejar les xarxes privades a sobre. A FortiGate, la política diu *de LAN a WAN*, i la
DMZ queda fora sola.

## Què triar

| | OPNsense | FortiGate |
| --- | --- | --- |
| Preu | Gratuït; el maquinari i les hores a part | Equip i subscripció anual |
| Codi | Obert | Tancat |
| Firmes d'atacs | Gratuïtes, amb retard o menys abast | De pagament i molt actualitzades |
| Wi-Fi i commutadors integrats | No | Sí |
| Mirar dins de l'HTTPS | Amb un *proxy* i feina | Integrat, si l'equip és prou gran |
| Suport | Comunitat, o contracte amb un proveïdor | Fabricant |
| Qui el sap portar | Tu, si el cuides | Molta gent al mercat laboral |

Cap dels dos és segur per la marca. Una regla *any → any* és igual de dolenta a tots dos, i tots dos han tingut vulnerabilitats greus a la part d'administració. Per això, **cap administració a
internet**.

## Exercici

Agafa la política de la [L4](../l04-regles.md) i escriu-la com ho faria un FortiGate: entrada, sortida, origen, destinació, servei, acció i NAT. Quantes línies surten? Quina de les set ja no cal?

??? success "Solució"
    | # | De | A | Origen | Destinació | Servei | NAT |
    | --- | --- | --- | --- | --- | --- | --- |
    | 1 | LAN | DMZ | LAN | `SERVIDORS_WEB` | HTTP, HTTPS | No |
    | 2 | LAN | WAN | LAN | all | HTTP, HTTPS | Sí |
    | 3 | DMZ | WAN | `SERVIDORS_WEB` | all | HTTP, HTTPS | Sí |
    | 4 | WAN | DMZ | all | VIP de la web | HTTP | No |

    Sobra el bloqueig de xarxes privades: sense política de DMZ a LAN, no hi passa res. L'accés a l'administració i el DNS del mateix equip no van amb polítiques, sinó amb *Administrative Access* i *Trusted
    Hosts*.
