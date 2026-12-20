# L2 · El primer accés

!!! abstract "En 1 minut"
    Entres al web per primera vegada, passes l'assistent i decideixes **des d'on** es pot administrar. Qui pot entrar a l'administració del tallafocs pot entrar a tot.

## Entrar-hi

Des d'un equip de la LAN: `https://192.168.10.1`, usuari `root`. El navegador avisa que **no coneix el certificat**. És normal: se l'ha fet ell mateix. Però no acceptis l'avís sense
mirar: compara l'empremta amb la que surt a la **consola**.

```text
 HTTPS: SHA256 18 3F 66 63 44 34 F9 26 A0 19 94 4A 5B 54 F7 43
               AF 36 9E 54 6F 4B 5A 42 B9 6A 60 81 32 26 BD 3B
```

Si coincideixen, parles amb el teu tallafocs. Si no, hi ha algú al mig.

## L'assistent

![L'assistent inicial](assets/captures/assistent.png)

| Pantalla | Què hi poses |
| --- | --- |
| General | Nom `fw01`, domini `empresa.lab`. DNS `9.9.9.9`, i treu la marca de deixar que el DHCP de la WAN els canviï |
| Time | `Europe/Madrid`. Sense l'hora bona, els registres i el doble factor no serveixen |
| WAN | Ja la tens de la [L1](l01-instalar.md). Al laboratori, **desmarca** *Block private networks* i *Block bogon networks* |
| LAN | Ja la tens |
| Root password | Una de llarga, i al gestor de contrasenyes |

Al laboratori la WAN és `10.0.0.0/24`, una xarxa privada. Amb un internet de debò, aquestes dues marques es **deixen posades**: des d'internet no hi pot arribar mai res
amb una adreça privada.

![El tauler](assets/captures/tauler.png)

## Des d'on es pot administrar

De sèrie, hi entra tota la LAN. És massa: qualsevol PC amb un virus pot provar contrasenyes. L'objectiu és que **només hi entri l'equip d'administració**. Es fa amb una regla, i ho farem
a la [L4](l04-regles.md).

De sèrie també hi ha la regla **contra bloquejos** (*anti-lockout*), que deixa entrar la LAN al web encara que les teves regles diguin que no. Et protegeix de tu. Quan la teva regla
funcioni, es treu a *Firewall ‣ Settings ‣ Advanced*, marcant **Disable anti-lockout**.

!!! warning "L'ordre importa"
    Primer crea la regla que et deixa entrar a tu, la proves, i **després** treus l'altra. Si t'equivoques, encara tens la consola.

## Els ajustos d'administració

*System ‣ Settings ‣ Administration*

![Els ajustos d'administració](assets/captures/administracio.png)

| Ajust | Valor | Per què |
| --- | --- | --- |
| Protocol | HTTPS | Amb HTTP, la contrasenya va en clar |
| Session Timeout | 30 | De sèrie són 240 minuts: quatre hores amb la porta oberta |
| DNS Rebind Check i HTTP_REFERER | Sense tocar | Aturen webs que volen fer servir el **teu** navegador contra el tallafocs |
| Secure Shell | Apagat | S'engega quan cal, i amb clau: [L11](l11-bastionatge.md) |

!!! danger "🔒 Seguretat: mai des de la WAN"
    Molts tutorials ensenyen a obrir el port 443 a la WAN «per poder-lo administrar des de casa». És la manera més ràpida de perdre'l: els robots el troben en hores. Per administrar de
    lluny hi ha la [VPN](l09-wireguard.md).

## Errors típics

| Símptoma | Causa | Solució |
| --- | --- | --- |
| `The HTTP_REFERER … does not match` | Hi entres per un nom que no coneix | *Alternate Hostnames*. No desactivis la comprovació |
| M'he quedat fora | Una regla meva | Consola, opció **13**: torna a la configuració d'abans |
| He perdut la contrasenya de root | | Consola, opció **3** |

## Comprova què has après

??? question "L'opció 3 de la consola canvia la contrasenya sense demanar l'antiga. Quina conclusió en treus?"
    Que qui toca la màquina, o entra al Proxmox, entra al tallafocs. L'armari tancat i els permisos del Proxmox també són seguretat del tallafocs.
