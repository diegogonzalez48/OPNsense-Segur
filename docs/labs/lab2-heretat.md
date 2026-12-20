# Lab 2 · El tallafocs heretat

!!! abstract "Objectiu"
    Arribes a una empresa i el tallafocs el va configurar algú que ja no hi és. Té **deu errors**. Els has de trobar, demostrar, ordenar per perill i arreglar sense tallar el servei. Temps: 2 h.

## L'escenari

Només tens la còpia de la configuració, `heretat.xml`. La web ha de continuar funcionant tot el dia.

!!! danger "Configuració insegura a propòsit"
    Carrega-la només en una màquina virtual nova, dins del laboratori aïllat. Totes les adreces, usuaris i contrasenyes són inventats.

## Part 1 · Llegir-la sense engegar res

Obre `heretat.xml` amb un editor. Són unes 280 línies. Busca: `<user>`, `<webgui>`, `<ssh>`, `<filter>`, `<rules>`, `<nat>`, `<syslog>`.

Apunta cada error amb el **número de línia** i què en faria un atacant. No facis servir encara l'auditor.

## Part 2 · Demostrar-los

Carrega-la: *System ‣ Configuration ‣ Backups ‣ Restore*. Es reinicia. Entra-hi amb `root` i `opnsense`.

Un error que no has demostrat és una opinió. Per a cadascun, una prova:

| Error | Una prova |
| --- | --- |
| SSH obert a internet | Des de kali, `ssh root@10.0.0.2` |
| La DMZ arriba a la LAN | Des de web01, `nc -zvw2 192.168.10.20 445` |
| … | … |

??? tip "Pistes, si en tens menys de deu"
    Quatre són d'**accés** (qui pot entrar i com), cinc són de **regles**, i un és que ningú no s'assabentaria de res.

## Part 3 · L'auditor

Ara sí:

<div class="demo" data-demo="lab2-auditor"></div>

??? example "La demo en text: la solució"
    ```text
    --8<-- "docs/demos/lab2-auditor.txt"
    ```

`audita.py` llegeix la còpia, no toca el tallafocs, no es connecta enlloc i no escriu mai cap contrasenya ni cap clau. Compara'l amb la teva llista. N'has trobat algun que ell no diu?

??? example "Com està fet"
    ```python
    --8<-- "exemples/auditor/audita.py"
    ```

## Part 4 · Arreglar-ho en ordre

Primer, el que es pot fer servir **des d'internet i ara mateix**:

| Ordre | Què | Per què primer |
| --- | --- | --- |
| 1 | Contrasenya de root | Amb l'SSH obert, ja poden ser a dins |
| 2 | La regla «TEMPORAL» i l'escriptori remot publicat | Tanquen la porta del carrer |
| 3 | SSH i HTTP | |
| 4 | El tècnic extern | Té les claus i no hi treballa |
| 5 | El registre del que es bloca | Abans de tocar les regles, per veure què trenquem |
| 6 | La DMZ i la LAN | Amb temps i provant. Primer les regles bones, **després** s'esborren les dolentes |

!!! warning "I si ja hi havia algú?"
    L'SSH era obert amb la contrasenya de fàbrica. No n'hi ha prou amb tancar-lo: cal mirar l'historial, els usuaris i els registres, i **canviar totes les claus**. Si hi ha cap dubte, s'instal·la de
    nou i es copien les regles a mà.

??? success "La part que es pot fer per l'API"
    ```python
    --8<-- "exemples/lab2-heretat/soluciona.py"
    ```
    La resta es fa al web: HTTPS i SSH a *System ‣ Settings ‣ Administration*, el registre a *Firewall ‣ Settings ‣ Advanced*, i la contrasenya a *Lobby ‣ Password*.

Al final, baixa una còpia nova i torna a passar l'auditor. Ha de dir **0 avisos**, i la web ha de continuar oberta.

??? question "L'auditor diu zero avisos. Ja és segur?"
    No. Només vol dir que no hi ha els errors **que coneix**. No sap si l'àlies `SERVIDORS_WEB` apunta al servidor bo, ni si la contrasenya nova és `opnsense1`.

## Entrega

1. La taula dels deu errors: línia, perill, prova i solució.
2. L'auditor, abans i després.
3. Un missatge de mitja pàgina per a la direcció, **sense cap paraula tècnica**: què passava, què s'ha fet i què s'ha de decidir.
