# L10 · OpenVPN amb doble factor

!!! abstract "En 1 minut"
    Teletreball per a tota l'empresa: per entrar calen **tres coses alhora**: el fitxer amb el certificat, la contrasenya i el codi del mòbil. I un cop a dins, només s'arriba al que fa falta.

## Demo

<div class="demo" data-demo="l10-openvpn"></div>

??? example "La demo en text"
    ```text
    --8<-- "docs/demos/l10-openvpn.txt"
    ```

## Els passos

### 1 · La fàbrica de certificats

*System ‣ Trust*. Una **autoritat** signa, i els altres són signats per ella.

| | On | Dades importants |
| --- | --- | --- |
| CA teletreball | *Authorities* | RSA 4096, 10 anys |
| `vpn.empresa.lab` | *Certificates* | Tipus **Server**, signat per la CA |
| `anna` | *Certificates* | Tipus **Client**, *Common name* igual que l'usuari |

![Els certificats](assets/captures/certificats.png)

Un certificat per **persona i aparell**. Si se'n perd un, es posa a *Revocation* i els altres continuen. Amb un de compartit, caldria canviar-los tots.

!!! danger "🔒 Seguretat: els certificats caduquen"
    De sèrie, als 397 dies. El dia que caduqui el del servidor, **ningú** no podrà entrar. Apunta-ho al calendari el mateix dia que el crees.

### 2 · L'usuari i el codi

1. *System ‣ Access ‣ Servers*: un de nou, *Type* **Local + Timebased One Time Password**, nom `Local TOTP`.
2. *System ‣ Access ‣ Users*: l'Anna. Sense cap grup ni permís, amb *OTP seed* generada.
3. Ella escaneja el codi QR amb l'aplicació del mòbil. Davant teu, no per correu.
4. *System ‣ Access ‣ Tester*: prova-ho abans de continuar.

Per entrar, l'Anna escriu el **codi i la contrasenya enganxats**, sense espai: `123456LaSevaContrasenya`.

### 3 · El servidor

*VPN ‣ OpenVPN ‣ Instances*

| Camp | Valor | Per què |
| --- | --- | --- |
| Role / Protocol / Port | Server, UDP (IPv4), 1194 | |
| Server (IPv4) | `10.98.0.0/24` | Les adreces dels que entren |
| Certificate | `vpn.empresa.lab` | |
| **Verify Client Certificate** | required | Primera cosa |
| **Authentication** | `Local TOTP` | Segona i tercera |
| **Strict User/CN Matching** | Sí | El certificat de l'Anna només val per a l'Anna |
| TLS static key | Mode *crypt* | Qui no la té no pot ni començar a parlar |
| Data Ciphers | AES-256-GCM, CHACHA20-POLY1305 | Cap d'antiga |
| Local Network | `172.16.0.0/24` | Les rutes que rebrà |
| Auth Token Lifetime | 28800 | 8 hores sense tornar a demanar el codi |

Sense l'últim, cada hora la connexió es renova amb un codi que **ja ha caducat**, i es talla.

### 4 · Les regles

| Zona | Regla |
| --- | --- |
| **WAN** | Pass UDP, WAN address, 1194 |
| **OpenVPN (Group)** | Pass TCP `10.98.0.0/24` → `SERVIDORS_WEB`, `PORTS_WEB` |

I prou. Qui teletreballa no ha de veure la LAN, ni el tallafocs, ni l'SSH dels servidors.

### 5 · El fitxer

*VPN ‣ OpenVPN ‣ Client Export*. Posa-hi el *Hostname* i marca *Validate server subject* i *Disable password save*.

![L'exportació](assets/captures/openvpn-exporta.png)

El fitxer `.ovpn` porta la **clau privada**. Fes-lo arribar en mà o per un canal xifrat, i esborra la còpia.

## Quina VPN triar

| | WireGuard | OpenVPN | IPsec |
| --- | --- | --- | --- |
| Velocitat | Molta | Prou | Molta |
| Sap qui és la persona | No | **Sí**, amb certificat i codi | Sí |
| Segon factor | No | **Sí** | Segons el client |
| S'amaga si l'escanegen | Sí | Sí, amb la clau estàtica | No |
| Bona per a | Administradors, seus | Teletreball | Seus amb altres marques |

## Errors típics

| Símptoma | Causa | Solució |
| --- | --- | --- |
| `AUTH_FAILED` amb el codi bo | El rellotge del mòbil o del tallafocs | El codi depèn de l'hora: mira *Network Time* |
| `AUTH_FAILED` i la contrasenya és bona | Has escrit la contrasenya **abans** que el codi | Primer el codi |
| `TLS key negotiation failed` | No arriba res, o la clau estàtica no és la mateixa | Live View a la WAN |
| Connecta i no arriba enlloc | Falta la regla d'*OpenVPN (Group)* | |

## Comprova què has après

??? question "Un atacant té la contrasenya i el codi de l'Anna, robats amb una web falsa. Entra?"
    No: li falta el certificat, que és al portàtil. Per això en són tres. Amb només contrasenya i codi, la web falsa hauria funcionat.

??? question "L'Anna deixa l'empresa. Què fas, i en quin ordre?"
    Desactivar l'usuari, **tallar la sessió** a *Connection Status* (si no, pot continuar fins a vuit hores), revocar el certificat, i mirar al registre què va fer els últims dies.
