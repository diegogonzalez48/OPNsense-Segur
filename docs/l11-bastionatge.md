# L11 · Usuaris i bastionatge

!!! abstract "En 1 minut"
    Cada persona amb el seu compte, amb els permisos que li calen i amb segon factor. I tot el que no es fa servir, apagat. El tallafocs és l'últim lloc on vols una drecera.

## Cadascú, el seu compte

`root` és per al primer dia i per a les emergències. *System ‣ Access*

![Els usuaris](assets/captures/usuaris.png)

| Compte | Grup o permís | Segon factor |
| --- | --- | --- |
| `diego.admin` | `admins` | **Sí** |
| `suport` | Només *Diagnostics: Logs: Firewall: Live View* | Sí |
| `anna` | Cap: només serveix per a la VPN | Sí |
| `auditor` (API) | Només llegir la configuració | Una clau, limitada per adreça |

Un compte **sense cap permís** no pot entrar al web, però sí a la VPN. Al laboratori s'ha comprovat amb `suport`: veu el registre, i quan demana les regles, les còpies o els usuaris, rep un **403**.

## El segon factor també al web

*System ‣ Settings ‣ Administration ‣ Authentication ‣ Server*: **Local TOTP** en lloc de *Local Database*.

![Els servidors d'autenticació](assets/captures/servidors-acces.png)

!!! warning "No et quedis fora"
    1. Posa la llavor a **tots** els administradors.
    2. Prova-ho a *System ‣ Access ‣ Tester*.
    3. Canvia el *Server*.
    4. Obre **una altra finestra** del navegador i entra-hi. No tanquis la primera fins que funcioni.

    Si falla, la consola continua demanant només la contrasenya, i l'opció 13 torna enrere.

## La llista

| | Què | On |
| --- | --- | --- |
| ☐ | Contrasenya de root canviada, llarga i desada en un lloc segur | *Lobby ‣ Password* |
| ☐ | Web només per HTTPS | *System ‣ Settings ‣ Administration* |
| ☐ | Administració només des d'un equip o per VPN | Regla de la [L4](l04-regles.md), i *Disable anti-lockout* |
| ☐ | Segon factor per als administradors | *Administration ‣ Authentication* |
| ☐ | Sessió de 30 minuts | *Session Timeout* |
| ☐ | SSH apagat. O amb clau, sense root i només a la LAN | *Secure Shell* |
| ☐ | DNS xifrat **amb** *Verify CN* | [L6](l06-dns.md) |
| ☐ | Es registra el que es bloca | *Firewall ‣ Settings ‣ Advanced ‣ Logging* |
| ☐ | Els registres s'envien a **un altre equip** | *System ‣ Settings ‣ Logging ‣ Remote* |
| ☐ | Còpia xifrada i provada | [L3](l03-copies.md) |
| ☐ | Cap connector que no facis servir | *System ‣ Firmware ‣ Plugins* |
| ☐ | Algú mira si hi ha versions noves cada setmana | *System ‣ Firmware* |

!!! danger "🔒 Seguretat: els registres, a fora"
    Qui entri al tallafocs esborrarà els registres. Si ja han sortit cap a un altre servidor, no pot. Amb TLS, *Transport* `TLS(4)` i el certificat; per UDP van en clar i es poden falsificar.

## Les claus de l'API

Una clau d'API **és** un usuari sense segon factor. *System ‣ Access ‣ Users*, la icona del tiquet.

- Un usuari per a cada programa, amb els permisos que li calen.
- El fitxer, amb permisos `600`. El client del curs, `opn.py`, es nega a llegir-lo si el pot veure algú més.
- El programa ha de **comprovar el certificat**. La majoria d'exemples d'internet el salten.

## Errors típics

| Símptoma | Causa | Solució |
| --- | --- | --- |
| L'usuari entra i veu una pàgina en blanc | Només té permisos d'API | Afegeix-li la pàgina, al camp *Privileges* |
| No entra ningú després del canvi de servidor | Falta la llavor, o l'hora és dolenta | Consola, opció 13 |
| `403` amb una clau d'API nova | A l'usuari li falta el permís | Mira quin camí cobreix cada permís a *Privileges* |

## Comprova què has après

??? question "Dos administradors comparteixen el compte root. Quin problema tindràs el dia de l'incident?"
    Al registre de canvis sortirà `root` sempre. No sabràs qui ho va fer, ni si va ser algun dels dos.

## Repte

Passa l'[auditor](labs/lab2-heretat.md) a la teva còpia i arriba a zero avisos. Després, troba **una cosa insegura que l'auditor no veu**.

??? success "Algunes idees"
    Contrasenyes curtes (només en veu el hash), un certificat a punt de caducar, una versió antiga, un usuari que ja no treballa aquí, un àlies amb una adreça equivocada. L'eina ajuda, però no decideix.
