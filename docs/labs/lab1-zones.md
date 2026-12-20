# Lab 1 · De zero a tres zones

!!! abstract "Objectiu"
    Muntar el tallafocs d'una empresa petita amb LAN, DMZ i internet, i **demostrar** amb una taula de proves què passa i què no. Temps: 2 h.

## L'encàrrec

> Som 15 persones. Tenim una web que ha de veure tothom. Volem internet als despatxos i que, si algú entra a la web, no arribi als nostres ordinadors. El tallafocs només l'ha de poder tocar el
> tècnic.

## Què has de fer

1. Instal·la OPNsense i posa les adreces: [L1](../l01-instalar.md). Muntatge a Proxmox: [annex C](../annexos/proxmox.md).
2. Canvia la contrasenya, passa l'assistent i **baixa una còpia** abans de tocar res: [L2](../l02-acces.md), [L3](../l03-copies.md).
3. Abans de fer cap regla, **omple la taula** de la [L4](../l04-regles.md) pel teu compte i compara-la amb la del veí.
4. Crea els àlies i les regles. Les de sèrie de la LAN, fora.
5. Publica la web: [L5](../l05-nat.md).
6. Passa les proves.

## La taula de proves

No val «ja va». Cada fila es prova i s'apunta. Les que han de **fallar** són les importants.

| # | Des de | Cap a | Ha de… | Resultat |
| --- | --- | --- | --- | --- |
| 1 | pc01 | `172.16.0.10:80` i `:443` | passar | |
| 2 | pc01 | `172.16.0.10:22` | **fallar** | |
| 3 | pc01 | internet, 443 | passar | |
| 4 | pc01 | internet, 853 | **fallar** | |
| 5 | pc01 | tallafocs, 443 | **fallar** | |
| 6 | admin | tallafocs, 443 | passar | |
| 7 | web01 | internet, 443 | passar | |
| 8 | web01 | `192.168.10.20:445` | **fallar** | |
| 9 | web01 | tallafocs, 443 | **fallar** | |
| 10 | kali | `10.0.0.2:80` | passar | |
| 11 | kali | `10.0.0.2:22` i `:443` | **fallar** | |

La prova, des d'un Linux o des d'un Windows:

=== "Linux"

    ```bash
    nc -zw2 172.16.0.10 22 && echo passa || echo NO passa
    ```

=== "Windows"

    ```powershell
    Test-NetConnection 172.16.0.10 -Port 22 -InformationLevel Quiet
    ```

!!! warning "Un «falla» pot enganyar"
    Si web01 no té cap servei al port 22, la prova 2 falla encara que el tallafocs ho deixi passar. Posa-hi un servei de mentida (`python3 -m http.server 22`) i comprova que **Live View** ensenya el
    bloqueig amb el nom de la teva regla.

## Comprovar-ho amb un guió

`zones.py` deixa la política feta per l'API, i serveix per comparar-la amb la teva. Executa'l en una còpia de la màquina, no a la que entregues.

??? example "`zones.py`"
    ```python
    --8<-- "exemples/zones.py"
    ```

```bash
export OPN_URL=https://192.168.10.1 OPN_CLAU=~/fw01.clau OPN_CERT=~/fw01.pem
python3 zones.py
```

La clau i el certificat s'expliquen a [A2](../ampliacio/a2-api.md).

??? question "La prova 5 no falla: pc01 encara veu l'administració. Per què?"
    Per la regla **contra bloquejos**, que va abans que les teves. Quan la 6 funcioni, marca *Disable anti-lockout* a *Firewall ‣ Settings ‣ Advanced*.

??? question "La 9 fallaria encara que no hi hagués cap regla a la DMZ. Per què es prova?"
    Perquè d'aquí a un any algú hi afegirà una regla. La taula es torna a passar **després de cada canvi**.

## Entrega

1. La taula de la política i la de proves, plenes.
2. Captures de les regles de cada zona i d'una línia del registre per a cada prova que falla.
3. La sortida de l'[auditor](lab2-heretat.md) sobre la teva còpia. **La còpia, no.**

| Criteri | Punts |
| --- | --- |
| La política està escrita i té sentit | 2 |
| Les onze proves donen el que toca | 4 |
| Regles amb àlies, descripció i registre on cal | 2 |
| Explica una regla qualsevol que li assenyala el docent | 2 |
