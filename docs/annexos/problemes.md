# B · Resolució de problemes

## El mètode

Quan «no va», mira-ho **en aquest ordre** i no et saltis cap pas:

1. **El paquet arriba al tallafocs?** *Interfaces ‣ Diagnostics ‣ Packet Capture* a la zona d'entrada. Si no arriba, el problema és abans: cable, VLAN, passarel·la del client.
2. **El tallafocs el deixa passar?** *Live View*, filtrant per l'adreça. La columna *Label* diu quina regla decideix.
3. **Surt per l'altra banda?** Captura a la zona de sortida.
4. **Torna la resposta?** Si surt i no torna, el problema és del servidor: la seva passarel·la o el seu propi tallafocs.

## M'he quedat fora

| Situació | Sortida |
| --- | --- |
| Una regla teva et bloca | Consola, opció **13**: la configuració d'abans |
| Necessites entrar un moment | Consola, opció 8, `pfctl -d`. Entra, arregla-ho, i `pfctl -e`. Mentrestant **no hi ha tallafocs**: desconnecta la WAN |
| Contrasenya perduda | Consola, opció 3 |
| Adreça equivocada | Consola, opció 2 |
| Res no funciona | Opció 4, valors de fàbrica, i restaura la còpia |

## Els clàssics

| Símptoma | Causa |
| --- | --- |
| Va amb l'adreça i no amb el nom | DNS |
| Va el ping i no el web | La regla és només d'ICMP, o el servei no escolta |
| Els primers segons va i després es talla | Dos camins diferents per anar i per tornar (encaminament asimètric) |
| Va lent només pel tallafocs, en una màquina virtual | Acceleració de la targeta: *Interfaces ‣ Settings*, tot desactivat |
| Tot blocat amb *Default deny / state violation rule* | O no hi ha regla, o la connexió no va començar passant pel tallafocs |
| Una regla nova no fa res | No has premut *Apply*, o ja hi havia un estat |
| La DMZ no té internet | De sèrie no hi ha cap regla a les zones noves |
| `403` a l'API | Falta el permís a l'usuari |
| `certificate verify failed` a l'API | El certificat del tallafocs ha canviat. Esbrina per què abans de baixar-lo una altra vegada |
| La llista de bloqueig no bloca encara | Unbound la rellegeix un cop per minut |

## Demanar ajuda sense regalar el tallafocs

Al fòrum o a un company, **mai** el `config.xml`. Una captura de la regla i la línia del registre n'hi ha prou gairebé sempre. Tapa-hi l'adreça pública i els noms de les persones.
