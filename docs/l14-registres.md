# L14 · Registres, NetFlow i Grafana

!!! abstract "En 1 minut"
    El dia de l'incident algú preguntarà «què va passar i des de quan?». Si la resposta només és al tallafocs, l'atacant l'haurà esborrada. En aquesta lliçó tot surt **xifrat** cap a un altre equip, es desa i es
    dibuixa.

![El tauler de Grafana](assets/captures/grafana.png)

## Què s'envia i què respon

| | Què és | Pregunta que respon |
| --- | --- | --- |
| **Registres** (syslog) | Una línia per a cada cosa que passa | Qui ha entrat? Què s'ha blocat? |
| **NetFlow** | Un resum de cada connexió: qui, amb qui, quant | Qui gasta la línia? Ha sortit molta informació de nit? |
| **Mètriques** | Números cada 15 segons | El tallafocs va just? |

NetFlow **no desa el contingut**, només la factura de telèfon. Per això es pot guardar molt de temps.

## Sense instal·lar res

OPNsense ja porta un visor de fluxos: *Reporting ‣ NetFlow* per engegar-lo i *Reporting ‣ Insight* per mirar-lo. Per a una aula pot ser suficient.

![NetFlow](assets/captures/netflow.png)

Té un límit: les dades són al mateix tallafocs.

## El conjunt

```text
fw01 ──syslog per TLS :6514──▶ Alloy ──┐
     ──NetFlow :2055─────▶ goflow2 ────┴▶ Loki ──▶ Grafana
     ◀──cada 15 s :9100── Prometheus ────────────▶
```

Cinc programes lliures en un sol equip, `log01`, amb Docker. Promtail, que surt a molts tutorials, **va quedar sense suport el març de 2026**: el substitueix Alloy.

??? example "`compose.yaml`"
    ```yaml
    --8<-- "exemples/registres/compose.yaml"
    ```

??? example "`config.alloy`: com es llegeix cada línia"
    ```text
    --8<-- "exemples/registres/alloy/config.alloy"
    ```

### 1 · A log01

```bash
cd exemples/registres
./certificat.sh log01.empresa.lab
cp .env.exemple .env && chmod 600 .env     # i posa-hi una contrasenya
docker compose up -d
```

El guió fa **dos** certificats: un perquè el tallafocs sàpiga que parla amb log01, i un perquè log01 sàpiga que qui escriu és el tallafocs. Sense el segon, qualsevol podria omplir els registres de mentides.

### 2 · A OPNsense

| Pas | On | Què |
| --- | --- | --- |
| 1 | *System ‣ Trust* | Importa `ca.crt`, i `fw01.crt` amb la seva clau |
| 2 | *System ‣ Settings ‣ Logging ‣ Remote* | *TLS(4)*, `log01.empresa.lab`, 6514, el certificat, *RFC5424* |
| 3 | *Reporting ‣ NetFlow* | LAN, DMZ i WAN; *NAT interfaces*: WAN; versió **5**; destinació `192.168.10.50:2055`; *Capture local* |
| 4 | Connector `os-node_exporter` | *Services ‣ Prometheus Exporter*, escoltant només a l'adreça de la LAN |
| 5 | *Firewall ‣ Rules ‣ LAN* | Només log01 pot entrar al port 9100 |

![El registre remot](assets/captures/registre-remot.png)

??? example "`registres.py`: els passos 2 a 5"
    ```python
    --8<-- "exemples/registres.py"
    ```

### 3 · Mirar-ho

Grafana només escolta a log01. Entra-hi amb un túnel: `ssh -L 3000:127.0.0.1:3000 log01`, i obre `http://localhost:3000`.

Algunes preguntes, a *Explore*, amb Loki:

```text
{origen="opnsense", accio="block"} | src="10.0.0.66"                       què ha provat kali
{origen="opnsense"} |= "authentication failure"                            intents d'entrar fallits
topk(5, sum by (src) (count_over_time({origen="opnsense", accio="block"}[1h])))   qui més prova portes
```

## Un registre només de fitxers

Si no vols gràfics, n'hi ha prou amb `rsyslog` en un AlmaLinux 10 (`dnf install rsyslog-gnutls`) que rebi per TLS i desi un fitxer per dia. Aquesta variant no s'ha provat aquí.

!!! danger "🔒 Seguretat"
    - **Syslog per UDP** va en clar, es pot perdre i es pot falsificar. Només per a un laboratori.
    - **NetFlow** tampoc va xifrat mai. Per la xarxa d'administració, o per una VPN.
    - **log01 és un objectiu**: sap tot el que fa tothom. Que només hi entri qui l'ha de mirar.
    - **Són dades personals**. Decideix quant de temps es guarden (a l'exemple, 90 dies), escriu-ho i digues-ho a la gent.
    - L'hora de tots els equips ha de ser la mateixa, o no podràs ordenar res.

## Què passa si log01 cau

S'ha provat: mentre log01 és apagat, el tallafocs guarda els registres a la memòria i, quan torna, **els envia**. Reconnecta en un o dos minuts. La cua és limitada: si log01 està apagat un dia, en perdràs, i si
alhora es reinicia el tallafocs, els de la cua també. Per això OPNsense en guarda sempre una còpia seva.

## Altres programes útils

| Programa | Connector | Per a què |
| --- | --- | --- |
| **Zabbix** | `os-zabbix-agent` | Avisos quan una cosa falla. Bo si ja el tens |
| **ntopng** | `os-ntopng` | Veure el trànsit en directe, per equip i aplicació. Necessita RAM |
| **CrowdSec** | `os-crowdsec` | Bloca adreces que altres ja han vist atacant. Comparteix les que ataquen a tu |
| **Wazuh** | `os-wazuh-agent` | Un SIEM: ajunta els registres de tots els equips i avisa |
| **Telegraf** | `os-telegraf` | Envia mètriques a InfluxDB, si no fas servir Prometheus |
| **Caddy** | `os-caddy` | *Proxy* invers amb HTTPS automàtic per a les webs de la DMZ |
| **Monit** | Ja hi és | Un correu si un servei s'atura |

Cap d'aquests s'ha provat aquí. I recorda la [L11](l11-bastionatge.md): cada connector és més programari que s'ha d'actualitzar. Instal·la els que faràs servir.

## Errors típics

| Símptoma | Causa | Solució |
| --- | --- | --- |
| No arriba res per TLS | El nom no quadra amb el certificat, o falta l'autoritat | Posa-hi el nom, no l'adreça. `docker compose logs alloy` |
| `A certificate is required for tls types` | OPNsense en vol un per identificar-se | `fw01.crt`, del pas 1 |
| Arriben registres, però no els bloquejos | Les regles no tenen *Log* marcat | [L4](l04-regles.md) |
| Els fluxos arriben amb **0 bytes** | Versió 9: el tallafocs envia dos comptadors i goflow2 es queda el que val zero | Versió 5. Només perds l'IPv6 |
| Insight surt buit | Acabes d'engegar-lo | Espera uns minuts |
| Loki diu `too many streams` | Has posat les adreces com a etiqueta | Han d'anar a *structured metadata*, com a l'exemple |

## Comprova què has après

??? question "Tens NetFlow de tot l'any i un equip que cada nit, a les 3, envia 2 GB al mateix lloc. Què saps i què no?"
    Saps qui, on, quant i quan. No saps **què** hi ha a dins. Pot ser la còpia de seguretat o un robatori. La pista és la destinació, i si aquella còpia la va programar algú.

## Repte

Afegeix al tauler un gràfic amb els intents fallits d'entrar al web del tallafocs, i una alerta de Grafana si n'hi ha més de cinc en cinc minuts.

??? success "Pista"
    ```text
    sum(count_over_time({origen="opnsense"} |= "authentication failure" [5m]))
    ```
    Primer comprova a *Explore* quin text exacte surt quan t'equivoques de contrasenya.
