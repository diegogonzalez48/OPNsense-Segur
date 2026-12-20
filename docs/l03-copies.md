# L3 · Còpies i actualitzacions

!!! abstract "En 1 minut"
    Tota la configuració és **un sol fitxer**, `config.xml`. Amb ell tornes a tenir el tallafocs en deu minuts. També el té qui te'l robi.

## Tres maneres de tornar enrere

| Eina | On és | Serveix per a |
| --- | --- | --- |
| **Historial** | *System ‣ Configuration ‣ History* | Desfer l'últim canvi. N'apunta un a cada *Save* i ensenya la diferència |
| **Còpia** | *System ‣ Configuration ‣ Backups* | Un equip espatllat. S'ha de desar **fora** |
| **Instantània** | *System ‣ Snapshots* (només amb ZFS) | Una actualització que surt malament |

Des de la consola, l'opció **13** fa el mateix que l'historial. És la que faràs servir el dia que et tanquis fora.

![Còpies de la configuració](assets/captures/copies.png)

!!! danger "🔒 Seguretat: la còpia és el tallafocs"
    `config.xml` porta els hashs de les contrasenyes, les claus privades dels certificats i de la VPN, les llavors del doble factor i les claus de l'API. Marca **Encrypt this configuration
    file**, posa-hi una contrasenya llarga i no l'enviïs mai per correu ni el pengis a Git. Tampoc l'enganxis a cap xat per demanar ajuda.

Una còpia que no has restaurat mai no és una còpia. Prova-la en una màquina virtual nova, una vegada cada trimestre.

## Actualitzar

*System ‣ Firmware ‣ Status ‣ Check for updates*

| Tipus | Quan | Compte amb |
| --- | --- | --- |
| Correccions (26.7.**11** → 26.7.12) | La mateixa setmana | Sovint demana reiniciar |
| Versió gran (26.7 → **27.1**) | Passats uns dies, amb calma | Llegeix les notes: [A3](ampliacio/a3-27.1.md) |

Sempre en aquest ordre:

1. Llegeix el *Changelog*.
2. Baixa una còpia xifrada.
3. Fes una instantània.
4. Actualitza i reinicia quan no hi hagi ningú.
5. Torna a passar **la taula de proves** del [lab 1](labs/lab1-zones.md): el que ha de passar i el que no.

A les proves d'aquest curs, passar de la 26.7 a la 26.7.11 va trigar **uns dos minuts**, reinici inclòs. En una empresa, són dos minuts sense internet.

Per la consola, l'opció **12**, o des de la shell:

```bash
opnsense-version                # quina tinc
opnsense-update -c && echo "n'hi ha de noves"
```

## Errors típics

| Símptoma | Causa | Solució |
| --- | --- | --- |
| No troba actualitzacions | El tallafocs no té DNS o passarel·la | *Interfaces ‣ Diagnostics ‣ Ping* cap a `9.9.9.9` i *DNS Lookup* |
| Es restaura una còpia i no hi ha xarxa | La còpia diu `igb0` i ara la targeta es diu `vtnet0` | Consola, opció 1 |
| No hi ha instantànies | Es va instal·lar amb UFS | Còpia, reinstal·lació amb ZFS i restaurar |

## Comprova què has après

??? question "L'alumne A envia el seu config.xml a l'alumna B perquè l'ajudi. Què li acaba de donar?"
    La VPN, les claus dels certificats i les contrasenyes, per provar-les sense pressa a casa. Cal canviar-ho tot. Si vols ajuda, envia una **captura** de la regla, o la sortida de
    l'[auditor](labs/lab2-heretat.md), que no escriu cap secret.

## Repte

Esborra una regla a propòsit, desa-ho, i recupera-la només amb l'historial. Quant has trigat?

??? success "Solució"
    *System ‣ Configuration ‣ History*, tria la versió d'abans a la llista de l'esquerra, mira la diferència i prem la fletxa de *revert*. Menys d'un minut.
