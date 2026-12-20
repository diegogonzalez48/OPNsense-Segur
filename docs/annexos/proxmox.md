# C · Muntar-lo a Proxmox

!!! note "Què s'ha provat"
    Les proves automàtiques del curs fan servir **KVM**, el mateix motor de Proxmox, amb disc i xarxa VirtIO. Les pantalles de Proxmox d'aquesta pàgina no s'hi han pogut executar.

## Els ponts

Cada zona és un pont (*Linux Bridge*) **sense cap port físic**: així el laboratori queda aïllat del centre.

| Pont | Zona | Targeta física |
| --- | --- | --- |
| `vmbr10` | LAN | cap |
| `vmbr11` | WAN del laboratori | cap |
| `vmbr12` | DMZ | cap |
| `vmbr13` | SYNC, només per a [A1](../ampliacio/a1-ha.md) | cap |

Per als [convidats](../l07-convidats.md), a `vmbr10` marca **VLAN aware**.

!!! warning "I internet?"
    La WAN del laboratori (`10.0.0.0/24`) necessita algú que faci de `10.0.0.1` i que tregui a internet. Una màquina petita amb Linux, amb una pota a `vmbr11` i una altra a la xarxa del centre, i NAT. **No
    connectis** `vmbr11` a la xarxa del centre: els atacs del lab 4 hi sortirien.

    ```bash
    # a la màquina que fa d'internet: eth0 és el centre i eth1 és vmbr11
    ip addr add 10.0.0.1/24 dev eth1
    sysctl -w net.ipv4.ip_forward=1
    nft add table ip nat
    nft add chain ip nat surt '{ type nat hook postrouting priority 100; }'
    nft add rule ip nat surt oifname eth0 masquerade
    ```

    Perquè kali no pugui atacar el centre, en aquesta màquina **bloqueja totes les adreces privades** cap a fora i deixa sortir només els ports 80, 443, 53 i 853.

## La màquina

| Opció | Valor | Per què |
| --- | --- | --- |
| Guest OS | Other | És FreeBSD |
| Machine | q35 | |
| BIOS | OVMF (UEFI), **sense** *Pre-Enroll keys* | Secure Boot no el deixaria engegar |
| Disc | VirtIO SCSI single o VirtIO Block, 16 GB, *Discard* | |
| CPU | 2 nuclis, tipus **host** | Dona AES a la VPN i les instruccions que vol Suricata |
| RAM | 3 GB. 4 amb Suricata i llistes grosses | *Ballooning* desactivat |
| Xarxa | 3 targetes **VirtIO**: `net0` LAN, `net1` WAN, `net2` DMZ | Seran `vtnet0`, `vtnet1`, `vtnet2` |
| **Firewall** de cada targeta | **Desmarcat** | El de Proxmox es barreja amb el teu, i trenca CARP |

```bash
qm create 901 --name fw01 --ostype other --machine q35 --bios ovmf --efidisk0 local-lvm:1,efitype=4m \
  --cores 2 --cpu host --memory 4096 --balloon 0 --scsihw virtio-scsi-single --scsi0 local-lvm:16,discard=on \
  --net0 virtio,bridge=vmbr10 --net1 virtio,bridge=vmbr11 --net2 virtio,bridge=vmbr12 \
  --cdrom local:iso/OPNsense-26.7-dvd-amd64.iso --boot 'order=scsi0;ide2'
```

Canvia `local-lvm` i el número pels teus.

## Un cop instal·lat

1. *Interfaces ‣ Settings*: *CRC*, *TSO* i *LRO* desactivats. Amb VirtIO, deixar-los fa que tot sembli lent o que la VPN es pengi.
2. *System ‣ Firmware ‣ Plugins*: `os-qemu-guest-agent`, marcant abans que ensenyi els de la comunitat. A Proxmox, *Options ‣ QEMU Guest Agent*.
3. Apaga-la i fes-ne una **plantilla**. Cada grup en clona una amb *Linked Clone*.

!!! danger "🔒 Seguretat: qui entra al Proxmox entra al tallafocs"
    La consola permet canviar la contrasenya de root sense saber la d'abans. A l'aula, cada grup amb el seu compte de Proxmox i permisos només sobre la seva *pool*.

## Quants n'hi caben

Un grup són 4 GB del tallafocs i uns 5 més per a pc01, web01 i kali. Amb **128 GB** de RAM, deixant-ne 8 per a Proxmox, hi caben uns **12 grups** alhora. És un càlcul de memòria: els discos i la CPU
poden dir una altra cosa.

| Memòria del PC, si no hi ha Proxmox | Es pot fer |
| --- | --- |
| 8 GB | El tallafocs i un client. Els atacs, des del mateix PC |
| 16 GB | El curs sencer amb màquines petites |
| 32 GB | També l'alta disponibilitat |
