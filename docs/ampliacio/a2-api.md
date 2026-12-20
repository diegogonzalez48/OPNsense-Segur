# A2 · API i Ansible

!!! abstract "En 1 minut"
    Tot el que has fet amb el ratolí es pot fer amb un guió. Serveix per repetir-ho, per revisar-ho abans d'aplicar-ho i per comprovar que ningú no ho ha canviat.

## La clau

1. *System ‣ Access ‣ Users*: un usuari només per al guió, amb els permisos que li calen.
2. A la seva fila, la icona de crear clau d'API. Es baixa un fitxer amb `key=` i `secret=`. **Només es veu un cop.**
3. `chmod 600`, i al [`.gitignore`](https://github.com/diegogonzalez48/OPNsense-Segur/blob/main/.gitignore).

## El certificat

El tallafocs fa servir un certificat propi. La solució d'internet és `curl -k`, que **accepta qualsevol**: qui es posi al mig es queda la clau. El client d'aquest curs només parla amb el certificat que
li has donat.

```bash
openssl s_client -connect 192.168.10.1:443 </dev/null 2>/dev/null | openssl x509 > fw01.pem
openssl x509 -in fw01.pem -noout -fingerprint -sha256     # compara-la amb la de la consola
```

```bash
export OPN_URL=https://192.168.10.1 OPN_CLAU=~/fw01.clau OPN_CERT=~/fw01.pem
python3 opn.py GET core/system/status
python3 mira.py blocats
```

Si el web ja té un certificat de [Let's Encrypt](../l12-certificat.md), no facis servir `OPN_CERT`: cada renovació el canviaria. Posa el **nom** a `OPN_URL`, i el client el comprova com un navegador.

??? example "`opn.py`, el client"
    ```python
    --8<-- "exemples/opn.py"
    ```

Cada pàgina del web nou és una crida. Per saber quina, obre les eines de desenvolupador del navegador (F12), pestanya *Network*, i fes l'acció amb el ratolí. Res no canvia fins a l'`apply` o el
`reconfigure` del final.

!!! warning "Comprova el resultat, no la resposta"
    L'API pot dir `saved` i no fer el que esperaves. Ho vam viure amb el [DNS xifrat](../l06-dns.md): es va desar bé, en un altre lloc.

## Amb Ansible

La col·lecció `oxlorg.opnsense` és de la comunitat, no d'OPNsense, i **numera les versions igual**: la 26.7.11 és per a la 26.7.11.

```yaml
--8<-- "exemples/ansible/requirements.yml"
```

??? example "`dmz.yml`"
    ```yaml
    --8<-- "exemples/ansible/dmz.yml"
    ```

```bash
pip install ansible-core 'httpx[http2]'
ansible-galaxy collection install -r requirements.yml
echo '192.168.10.1 OPNsense.internal' | sudo tee -a /etc/hosts    # el nom que porta el certificat
ansible-playbook dmz.yml -e clau_api=$OPN_CLAU -e cert=$OPN_CERT
```

!!! warning "«changed» no vol dir «aplicat»"
    La primera versió d'aquest playbook deia `changed=2` i `failed=0`, les regles sortien al web i **no filtraven res**. Faltaven els *handlers* del final, que són el botó *Apply*. Ho va trobar la taula de
    proves, no Ansible.

La segona execució ha de dir `changed=0`. Si un dia en diu més, algú ha tocat el tallafocs a mà. Per aprendre'n: [Ansible segur](https://diegogonzalez48.github.io/Ansible-Segur/).

!!! danger "🔒 Seguretat: qui té el guió té el tallafocs"
    La clau, el repositori i l'ordinador que l'executa passen a ser tan importants com el tallafocs. Una clau de **només lectura** per als guions que miren, i una altra per als que canvien.

## Repte

Fes un guió que cada matí baixi la configuració, hi passi l'[auditor](../labs/lab2-heretat.md) i avisi només si hi ha algun avís nou.

??? success "Pista"
    ```python
    from opn import Opn
    xml = Opn().get("core/backup/download/this")
    ```
    El fitxer porta secrets: en un directori `700`, i esborra'l quan acabis. Per avisar, l'[annex de Telegram](https://diegogonzalez48.github.io/Ansible-Segur/annexos/telegram/) d'Ansible segur.
