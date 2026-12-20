# F · Les demos a classe

Totes són execucions **reals** contra un OPNsense 26.7.11, gravades per les mateixes proves del repositori. Si una prova falla, no hi ha demo.

| Demo | Lliçó | Què ensenya |
| --- | --- | --- |
| `l01-consola` | [L1](../l01-instalar.md) | Contrasenya, targetes i adreces |
| `l04-regles` | [L4](../l04-regles.md) | Què passa, què no i on queda escrit |
| `l06-dns` | [L6](../l06-dns.md) | Filtrar, DNSSEC i DNS xifrat |
| `l07-portal` | [L7](../l07-convidats.md) | Un convidat amb val |
| `l08-suricata` | [L8](../l08-suricata.md) | Mirar i després aturar |
| `l09-wireguard` | [L9](../l09-wireguard.md) | Amb clau i sense |
| `l10-openvpn` | [L10](../l10-openvpn.md) | Tres coses alhora |
| `l12-certificat` | [L12](../l12-certificat.md) | El certificat públic del tallafocs |
| `lab2-auditor` | [Lab 2](../labs/lab2-heretat.md) | Els deu errors. **És la solució** |
| `lab4-porpra` | [Lab 4](../labs/lab4-porpra.md) | Vuit atacs, abans i després |
| `a1-ha` | [A1](../ampliacio/a1-ha.md) | El relleu entre dos tallafocs |

Es poden aturar amb la barra d'espai, avançar amb les fletxes i **copiar-ne el text**. No fan cap petició a fora: el reproductor és al mateix web.

## Com fer-les servir

- **Atura-la abans del resultat** i pregunta què sortirà. Les de «passa / NO passa» hi van molt bé.
- La del lab 4 és una bona primera classe: ensenya on vols arribar.
- La del lab 2, després que hagin buscat els errors, no abans.

## Tornar-les a gravar

Les proves s'executen a GitHub l'1 de cada mes. Per gravar-les en un Linux amb KVM:

```bash
proves/baixa.sh
sudo GRAVA=1 python3 proves/prova.py
```
