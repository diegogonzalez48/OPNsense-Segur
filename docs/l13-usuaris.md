# L13 · Els usuaris de l'empresa

!!! abstract "En 1 minut"
    Ningú no vol una contrasenya més, i tu no vols donar de baixa la gent en sis llocs. OPNsense pot preguntar a un directori que ja existeix: **Windows Server**, **AlmaLinux amb FreeIPA**, **RADIUS** o
    **Google Workspace**. Amb **Microsoft 365** sol, sense servidor propi, no és tan fàcil.

## Quin camí tens

| On són els usuaris | Com s'hi connecta | Cost | Provat aquí |
| --- | --- | --- | --- |
| **Al mateix OPNsense** | *Local Database* | Cap | Sí |
| **Windows Server** (Active Directory) | LDAPS | El servidor | Sí, amb un domini **Samba** |
| **AlmaLinux 10** (FreeIPA) | LDAPS | Cap | Sí, amb AlmaLinux 10.3 |
| **RADIUS** (FreeRADIUS, NPS) | RADIUS | Cap | Sí, amb FreeRADIUS d'AlmaLinux 10 |
| **Google Workspace for Education Fundamentals** (el gratuït) | Secure LDAP, amb certificat | Cap | El mecanisme, amb un servidor que l'imita |
| **Microsoft 365** amb domini propi sincronitzat | LDAPS al teu domini | El servidor | Com Windows Server |
| **Microsoft 365** sol, al núvol | No té LDAP ni RADIUS. [Més avall](#microsoft-365) | Depèn | No |

I per a què serveix cada un:

| | Web d'administració | Portal captiu | OpenVPN | WireGuard |
| --- | --- | --- | --- | --- |
| Local, LDAP | ✓ | ✓ | ✓ | No té usuaris |
| RADIUS | ✓ | ✓ | ✓ | No té usuaris |
| LDAP amb codi (*LDAP + TOTP*) | ✓ | ✓ | ✓ | No té usuaris |

## Windows Server

**1 · Al domini**, un compte que només llegeixi i un grup per decidir qui entra:

```powershell
New-ADUser svc-opnsense -Path "OU=Serveis,DC=empresa,DC=lab" -AccountPassword (Read-Host -AsSecureString) -Enabled $true -PasswordNeverExpires $true
New-ADGroup wifi -GroupScope Global -Path "OU=Grups,DC=empresa,DC=lab"
Add-ADGroupMember wifi -Members anna
```

El controlador necessita un **certificat** per fer LDAPS. El més senzill és el rol *Active Directory Certificate Services*. Importa'n l'**autoritat** a *System ‣ Trust ‣ Authorities*.

**2 · A OPNsense**, *System ‣ Access ‣ Servers*:

![Servidors remots](assets/captures/servidors-remots.png)

| Camp | Valor |
| --- | --- |
| Type | LDAP |
| Hostname | `dc01.empresa.lab`: **el nom**, no l'adreça. Ha de quadrar amb el certificat |
| Port i Transport | 636, *SSL - Encrypted* |
| Bind credentials | `CN=svc-opnsense,OU=Serveis,DC=empresa,DC=lab` |
| Search scope | *Entire Subtree*, `DC=empresa,DC=lab` |
| Authentication containers | `OU=Persones,DC=empresa,DC=lab` |
| Extended Query | `&(objectClass=user)(!(userAccountControl:1.2.840.113556.1.4.803:=2))` |
| User naming attribute | `sAMAccountName` |
| Read properties, Synchronize groups, Automatic user creation | Marcats |
| Limit groups | Només `wifi` |

L'*Extended Query* comença amb `&` i **sense** parèntesi a fora: OPNsense ja l'hi posa. Amb el parèntesi, no troba ningú i només diu `User DN not found`.

**3 · Prova-ho** a *System ‣ Access ‣ Tester*, amb una contrasenya bona, una de dolenta i un usuari desactivat.

### Els grups

Un grup del domini s'enganxa al d'OPNsense **pel nom**. Crea aquí un grup `wifi`, i qui en sigui membre allà ho serà aquí quan entri. Els permisos es donen al grup d'OPNsense, mai a persones.

Amb *Automatic user creation*, el compte local es crea sol el primer dia, **però només si la persona és d'algun dels grups** de *Limit groups*. En Pere, que no és de `wifi`, no en té.

!!! danger "🔒 Seguretat: «Limit groups» no és opcional"
    Si no limites els grups, qui pugui crear un grup `admins` al domini es fa **administrador del tallafocs**. Deixa que se sincronitzin només els que has triat, i `admins`, **mai**.

## AlmaLinux 10 amb FreeIPA

FreeIPA és el directori de la família Red Hat: usuaris, grups, Kerberos i autoritat de certificats, tot junt.

```bash
sudo dnf install ipa-server
sudo ipa-server-install -U -r IPA.EMPRESA.LAB -n ipa.empresa.lab --no-ntp
kinit admin
ipa group-add wifi
ipa user-add joan --first=Joan --last=Puig --random
ipa group-add-member wifi --users=joan
```

| Camp | Valor |
| --- | --- |
| Hostname, port | `ipa01.empresa.lab`, 636, *SSL - Encrypted* |
| Bind credentials | `uid=opnsense,cn=sysaccounts,cn=etc,dc=ipa,dc=empresa,dc=lab`, un compte de sistema |
| Authentication containers | `cn=users,cn=accounts,dc=ipa,dc=empresa,dc=lab` |
| User naming attribute | `uid` |

L'autoritat és a `/etc/ipa/ca.crt`. Compte: la contrasenya que posa l'administrador **caduca de seguida**, i la persona l'ha de canviar abans de poder entrar enlloc.

## RADIUS

Útil quan ja en tens un per a la Wi-Fi (WPA-Enterprise). A AlmaLinux 10, `dnf install freeradius`:

```text
--8<-- "proves/serveis/rad01/clients.conf"
```

!!! danger "🔒 Seguretat: RADIUS és vell"
    - `require_message_authenticator = yes` al servidor. Sense, l'atac **BlastRADIUS** pot convertir un «no» en un «sí». OPNsense l'envia, i s'ha comprovat.
    - El secret, de 32 caràcters a l'atzar.
    - RADIUS no xifra gairebé res. Només per una xarxa d'administració, mai per internet.

## Google Workspace

Secure LDAP **sí que està inclòs a Education Fundamentals**, l'edició gratuïta per a centres. En canvi, no hi és a les edicions d'empresa més barates. Es diferencia d'un LDAP normal en una cosa: el client s'ha
d'identificar amb un **certificat**, i la pantalla d'OPNsense no en sap. Ho fa el connector `os-stunnel`.

```text
OPNsense ──(127.0.0.1:1636)──▶ stunnel ──(TLS amb el certificat)──▶ ldap.google.com:636
```

1. Consola d'administració de Google, *Apps ‣ LDAP ‣ Add LDAP client*. Tria quines unitats organitzatives hi entren: professorat, per exemple. Baixa el certificat i genera unes credencials d'accés.
2. *System ‣ Trust*: importa el certificat amb la seva clau, i l'autoritat que fa servir Google.
3. *VPN ‣ Stunnel*: mode client, escolta a `127.0.0.1:1636`, connecta a `ldap.google.com:636`, amb el certificat i **amb l'autoritat**.
4. *System ‣ Access ‣ Servers*: LDAP a `127.0.0.1`, port 1636, *TCP - Standard*, usuari `mail`.

![L'stunnel](assets/captures/stunnel.png)

El tram sense xifrar no surt del tallafocs.

!!! warning "Abans de fer-ho"
    - **No demana el segon factor** de Google: només usuari i contrasenya. Fes servir *LDAP + TOTP* i posa'l tu.
    - El tallafocs veurà contrasenyes de Google. Parla-ho amb qui porta la protecció de dades del centre, sobretot si són **menors**.
    - Per a la Wi-Fi de tota una escola hi ha **límits de consultes**. Google avisa que es poden superar.
    - Només l'administrador del domini ho pot activar.

## Microsoft 365

Entra ID no parla LDAP ni RADIUS. Les opcions, de més a menys recomanable per a un centre:

| Opció | Què cal | Pros i contres |
| --- | --- | --- |
| **Domini propi sincronitzat** amb Entra | Un Windows Server que segurament ja tens | Com a dalt. Els mateixos usuaris i contrasenyes |
| **RADIUS amb NPS** i l'extensió d'MFA | Domini propi i llicència Entra ID **P1** | Demana el segon factor de Microsoft. Microsoft ja recomana SAML en lloc d'això |
| **OpenID Connect** de la *Business Edition* | Llicència d'OPNsense | Oficial, per al web i per al portal. L'edició gratuïta no el porta |
| **OpenID Connect** amb un connector de tercers | Res | N'hi ha uns quants a GitHub, recents i **sense revisar per OPNsense**. Un connector així decideix qui entra al tallafocs |
| **Entra Domain Services** | Subscripció d'Azure, de pagament cada mes | Un domini al núvol, amb LDAPS |

Cap d'aquestes s'ha provat en aquest curs.

## Domini i codi del mòbil

Un servidor de tipus **LDAP + Timebased One Time Password**: la contrasenya és la del domini i el codi el comprova el tallafocs. La llavor es posa a l'usuari d'OPNsense, que s'ha creat sol en entrar per primera
vegada. Per entrar: el codi i la contrasenya enganxats, com a la [L10](l10-openvpn.md). És la millor opció per a la VPN.

## El portal captiu amb usuaris

A la zona de la [L7](l07-convidats.md), canvia tres camps:

| Camp | Valor |
| --- | --- |
| Authenticate using | `Domini`. Es pot sumar a `Vals`: personal amb el seu compte i visites amb val |
| **Enforce local group** | `wifi` |
| SSL certificate i Hostname | El certificat i el nom de la [L12](l12-certificat.md) |

El certificat aquí **és obligatori**: ara hi viatja la contrasenya del domini, no un val d'un dia.

## Que no et quedis fora

!!! danger "🔒 Seguretat: sempre un compte local"
    El dia que caigui el domini, o que l'ataquin, has de poder entrar al tallafocs. Deixa *Local Database* a la llista i un compte local amb segon factor i una contrasenya en un sobre tancat.

    I pensa-ho al revés: si el domini administra el tallafocs, **qui es fa amo del domini es fa amo del tallafocs**. En molts centres és millor que els administradors siguin locals, i que el domini
    només serveixi per a la VPN i la Wi-Fi.

## Errors típics

| Símptoma | Causa | Solució |
| --- | --- | --- |
| `Can't contact LDAP server` amb LDAPS | Falta l'autoritat, o has posat l'adreça en lloc del nom | *Trust ‣ Authorities*, i el nom del certificat |
| `Strong(er) authentication required` | Has triat *TCP - Standard* | LDAPS o StartTLS. El servidor fa bé de negar-s'hi |
| `User DN not found` | *Extended Query* o contenidor dolents | Treu l'*Extended Query* i prova-ho |
| Entra, però no té permisos | El grup no es diu igual, o no és a *Limit groups* | Mira'l a *System ‣ Access ‣ Users* |
| Un usuari de baixa encara navega | La sessió ja era oberta | *Captive Portal ‣ Sessions*, i *Hard timeout* |

## Comprova què has après

??? question "Per què svc-opnsense no ha de ser administrador del domini?"
    Perquè la seva contrasenya és dins del `config.xml`. Qui robi una còpia del tallafocs tindria el domini sencer. Amb un compte que només llegeix, té una llista de noms.

## Repte

A la teva escola, el professorat és a Google i l'alumnat en un Windows Server. Com faries la Wi-Fi?

??? success "Una solució"
    Dos servidors d'autenticació a la mateixa zona, o dues VLAN si han de tenir permisos diferents: professorat per Google amb l'stunnel i alumnat per LDAPS, cadascuna amb el seu grup i les seves regles. Amb vals
    per a les visites.
