# A · Full de referència

## On és cada cosa (26.7)

| Vull… | Menú |
| --- | --- |
| Regles i àlies | *Firewall ‣ Rules*, *Firewall ‣ Aliases* |
| Publicar un servei | *Firewall ‣ NAT ‣ Destination NAT* |
| Veure què es bloca ara | *Firewall ‣ Log Files ‣ Live View* |
| Connexions obertes | *Firewall ‣ Diagnostics ‣ States* |
| Adreça d'una zona, VLAN | *Interfaces ‣ Assignments*, *Interfaces ‣ Devices ‣ VLAN* |
| Capturar paquets, ping, provar un port | *Interfaces ‣ Diagnostics* |
| DHCP | *Services ‣ Dnsmasq DNS & DHCP* |
| DNS, llistes, DNS xifrat | *Services ‣ Unbound DNS* |
| Suricata | *Services ‣ Intrusion Detection* |
| Portal captiu | *Services ‣ Captive Portal* |
| Límit de velocitat | *Firewall ‣ Shaper* |
| VPN | *VPN ‣ WireGuard*, *VPN ‣ OpenVPN* |
| Usuaris, permisos, segon factor | *System ‣ Access* |
| Certificats | *System ‣ Trust* |
| HTTPS, SSH, sessió | *System ‣ Settings ‣ Administration* |
| Contra bloquejos, registre de sèrie | *Firewall ‣ Settings ‣ Advanced* |
| Enviar els registres fora | *System ‣ Settings ‣ Logging* |
| Còpia, historial, instantània | *System ‣ Configuration*, *System ‣ Snapshots* |
| DNS dinàmic, Let's Encrypt | *Services ‣ Dynamic DNS*, *Services ‣ ACME Client* (connectors) |
| Usuaris d'un domini, RADIUS o Google | *System ‣ Access ‣ Servers*, i *Tester* per provar-ho |
| NetFlow | *Reporting ‣ NetFlow* i *Insight* |
| Actualitzar, connectors | *System ‣ Firmware* |

## Els noms que han canviat

| Als tutorials antics | A la 26.7 |
| --- | --- |
| Port Forward | Destination NAT |
| Outbound | Source NAT |
| Roadwarrior, Servers (OpenVPN) | Instances |
| ISC DHCPv4 | Dnsmasq o Kea |
| Other Types | Devices |

## Ordres de la consola (opció 8)

| Ordre | Què fa |
| --- | --- |
| `opnsense-version` | Versió |
| `pfctl -sr` | Regles carregades de debò |
| `pfctl -sn` | NAT |
| `pfctl -ss` | Estats |
| `pfctl -t NOM -T show` | Què hi ha dins d'un àlies |
| `pfctl -d` / `pfctl -e` | **Apaga** / engega el tallafocs. Només si t'has quedat fora, i un minut |
| `tcpdump -ni vtnet1 port 53` | Què passa per una targeta |
| `wg show` | WireGuard |
| `configctl filter reload` | Torna a carregar les regles |

La shell de root és **csh**, no bash: `2>&1` i els bucles no hi funcionen igual. Escriu `sh` per entrar en una de normal.

## L'ordre de tot

```text
entra per una targeta → Destination NAT → regles d'aquella zona → encaminament → Source NAT → surt
```

## Els guions del curs

| Guió | Fa |
| --- | --- |
| `verifica.sh` | Suma i signatura de la imatge |
| `opn.py` | Client de l'API, amb el certificat comprovat |
| `zones.py` | La política del lab 1 |
| `dns.py`, `convidats.py`, `vpn.py`, `ids.py`, `ha.py` | Una lliçó cadascun |
| `certificat_acme.py`, `ddns.py`, `registres.py` | Let's Encrypt, DNS dinàmic i registres |
| `registres/` | Loki, Alloy, Prometheus i Grafana, amb Docker |
| `mira.py` | Últims bloquejos i alertes |
| `auditor/audita.py` | Busca riscos en una còpia |
| `lab4-porpra/ataca.sh` | Vuit atacs |
