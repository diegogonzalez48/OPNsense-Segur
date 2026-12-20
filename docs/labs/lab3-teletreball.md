# Lab 3 · Teletreball

!!! abstract "Objectiu"
    Dues maneres d'entrar des de casa: el tècnic amb **WireGuard** per administrar, i l'Anna amb **OpenVPN** i doble factor per fer servir la intranet. Cadascú arriba **només** al que li toca. Temps: 2 h.

Es fa sobre el [lab 1](lab1-zones.md) acabat. `remot` (`10.0.0.50`) és l'ordinador de casa.

## Què has de fer

1. WireGuard per al tècnic: [L9](../l09-wireguard.md).
2. Autoritat, certificats, usuària, codi i servidor d'OpenVPN: [L10](../l10-openvpn.md).
3. Les regles de *WireGuard (Group)* i d'*OpenVPN (Group)*.
4. Les proves.

Per al codi del mòbil, qualsevol aplicació lliure de TOTP: Aegis o FreeOTP. Sense mòbil, KeePassXC també en fa.

## Les proves

| # | Qui | Què | Ha de… |
| --- | --- | --- | --- |
| 1 | remot, sense VPN | `10.0.0.2:443` | **fallar** |
| 2 | Tècnic | `10.99.0.1:443`, l'administració | passar |
| 3 | Tècnic | `172.16.0.10:22` | passar |
| 4 | Anna, només amb la contrasenya | connectar | **fallar** |
| 5 | Anna, només amb el codi | connectar | **fallar** |
| 6 | Anna, amb un codi de fa deu minuts | connectar | **fallar** |
| 7 | Anna, codi i contrasenya | connectar | passar |
| 8 | Anna | `172.16.0.10:443` | passar |
| 9 | Anna | `172.16.0.10:22` | **fallar** |
| 10 | Anna | `192.168.10.20:445` | **fallar** |
| 11 | Anna | l'administració, `10.98.0.1:443` | **fallar** |

## L'incident

Divendres a les 18 h truca l'Anna: **li han robat el portàtil**. Encara té el mòbil. Fes-ho de debò, i cronometra't:

1. Que ningú pugui entrar amb aquell portàtil.
2. Que l'Anna pugui treballar dilluns amb un de nou.
3. Saber si ja hi ha entrat algú.

??? success "Una manera"
    1. Desactiva l'usuària, talla la sessió a *VPN ‣ OpenVPN ‣ Connection Status* i revoca el certificat `anna` a *System ‣ Trust ‣ Revocation*. Comprova que la instància fa servir aquesta
       llista, al camp *Certificate Revocation List*: si és buit, revocar no fa **res**.
    2. Certificat nou, contrasenya nova i llavor nova. La llavor no era al portàtil, però la contrasenya hi podia estar desada.
    3. *VPN ‣ OpenVPN ‣ Log File* i Live View amb `10.98.0.`: hores i adreces d'origen.

??? question "Al portàtil hi havia el certificat i potser la contrasenya. Per què no han pogut entrar?"
    Els falta el codi. El segon factor serveix per a aquest divendres.

## Entrega

1. La taula de proves, plena.
2. Una guia de **mitja pàgina** per a l'Anna, que no és informàtica: com es connecta i què fa si li roben el portàtil.
3. L'informe de l'incident, amb hores.
