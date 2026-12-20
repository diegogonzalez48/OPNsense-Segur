# D · En un equip de debò

!!! note "No s'ha provat"
    Aquesta pàgina són criteris i comprovacions. Les proves del curs s'han fet en màquines virtuals.

## Què ha de tenir

| Peça | Mínim raonable | Compte |
| --- | --- | --- |
| Processador | x86 de 64 bits, 2 nuclis, amb **AES-NI** | OPNsense no en té versió per a ARM |
| RAM | 4 GB; 8 amb Suricata | |
| Disc | SSD de 32 GB | Les targetes SD duren poc amb els registres |
| Xarxa | **Dues** targetes o més, Intel si pot ser | Les Realtek i les USB donen problemes |

Mira la llista de compatibilitat de FreeBSD 15.1 abans de comprar res.

## Reaprofitar un tallafocs retirat

Molts tallafocs comercials antics són PC per dins. Alguns, com un Cisco **ASA 5508-X**, es poden convertir. Val la pena com a pràctica de maquinari, però abans:

1. **Permís per escrit** de qui n'és propietari. Es perd la llicència, la garantia i el suport, i tornar enrere pot ser impossible.
2. Esborra la configuració antiga: hi ha claus i contrasenyes.
3. Baixa la imatge **serial** i connecta el cable de consola. Sovint cal entrar a la BIOS per engegar des d'un USB.
4. Apunta quin port físic és cada targeta, connectant-los d'un en un.
5. Mira si el processador té algun **defecte conegut**. Els Intel Atom C2000 d'aquella època en tenen un de rellotge que els pot deixar sense engegar de cop.

Serveix per aprendre. Per protegir una empresa, compra'n un de nou.

!!! danger "🔒 Seguretat: en producció"
    - L'armari, **tancat**. La consola obre el tallafocs.
    - Contrasenya a la BIOS i arrencada només des del disc.
    - Un SAI, i la còpia de la configuració **en un altre lloc**.
    - Un segon equip igual, encara que estigui en una caixa.
