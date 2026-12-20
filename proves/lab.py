"""Laboratori de proves: un OPNsense de debò amb KVM i equips en espais de noms de xarxa. Cal ser root."""
import json
import pathlib
import re
import subprocess
import sys
import time

import pexpect

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "exemples"))
from opn import Opn  # noqa: E402

LAB = pathlib.Path("/tmp/lab")
CLAU_ROOT = "Laboratori-2026-sense-valor"
XARXES = {"lan": "192.168.10.50/24", "wan": "10.0.0.1/24", "dmz": None, "sync": None}
EQUIPS = {  # nom: (xarxa, adreça, passarel·la)
    "pc01": ("lan", "192.168.10.20/24", "192.168.10.1"),
    "web01": ("dmz", "172.16.0.10/24", "172.16.0.1"),
    "remot": ("wan", "10.0.0.50/24", None),
    "kali": ("wan", "10.0.0.66/24", None),
}


def sh(ordre, ok=True, limit=120):
    r = subprocess.run(ordre, shell=True, executable="/bin/bash", capture_output=True, text=True, timeout=limit)
    if ok and r.returncode:
        raise RuntimeError(f"{ordre}\n{r.stdout}{r.stderr}")
    return (r.stdout + r.stderr).strip()


def a(equip, ordre, limit=60):
    """Executa una ordre en un equip del laboratori i en torna (codi, text)."""
    r = subprocess.run(["ip", "netns", "exec", equip, "bash", "-c", ordre], capture_output=True, text=True, timeout=limit)
    return r.returncode, (r.stdout + r.stderr).strip()


def xarxa():
    # Algunes màquines de GitHub tenen el DNS a 10.0.0.2, la nostra adreça de la WAN: es canvia abans de començar.
    if "10.0.0." in sh("ip route show proto dhcp", ok=False):
        targeta = sh("ip route show default").split(" dev ")[1].split()[0]
        sh(f"resolvectl dns {targeta} 1.1.1.1 9.9.9.9; ip route show proto dhcp | grep '^10\\.0\\.0\\.' | while read -r r _; do ip route del $r; done")
    for nom, ip in XARXES.items():
        sh(f"ip link add br-{nom} type bridge && ip link set br-{nom} up")
        if ip:
            sh(f"ip addr add {ip} dev br-{nom}")
    sh("sysctl -qw net.ipv4.ip_forward=1 net.bridge.bridge-nf-call-iptables=0", ok=False)
    sh("iptables -t nat -A POSTROUTING -s 10.0.0.0/24 ! -d 10.0.0.0/24 -j MASQUERADE; iptables -I FORWARD -j ACCEPT; "
       "iptables -I FORWARD -s 10.0.0.0/24 -d 192.168.0.0/16 -j REJECT; iptables -I FORWARD -s 10.0.0.0/24 -d 172.16.0.0/12 -j REJECT")
    for nom, (zona, ip, via) in EQUIPS.items():
        sh(f"ip netns add {nom}; ip link add v-{nom} type veth peer name eth0 netns {nom}; ip link set v-{nom} master br-{zona} up; "
           f"ip -n {nom} addr add {ip} dev eth0; ip -n {nom} link set eth0 up; ip -n {nom} link set lo up; "
           f"ethtool -K v-{nom} tx off >/dev/null; ip netns exec {nom} ethtool -K eth0 tx off >/dev/null")
        sh(f"ip -n {nom} route add default via {via or '10.0.0.1'}")
        pathlib.Path(f"/etc/netns/{nom}").mkdir(parents=True, exist_ok=True)
        pathlib.Path(f"/etc/netns/{nom}/resolv.conf").write_text(f"nameserver {via or '9.9.9.9'}\n")


def serveix():
    (LAB / "www").mkdir(exist_ok=True)
    subprocess.Popen([sys.executable, "-m", "http.server", "8000", "--bind", "192.168.10.50", "--directory", str(LAB / "www")],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class Maquina:
    """Una màquina virtual amb OPNsense i la seva consola sèrie."""

    def __init__(self, nom, disc, zones=("lan", "wan", "dmz"), mem=3072):
        self.nom, self.disc, self.zones, self.mem, self.q = nom, disc, zones, mem, None

    def engega(self):
        n = sum(self.nom.encode()) % 200
        xarxes = []
        for i, z in enumerate(self.zones):
            t = f"t-{self.nom}{i}"
            sh(f"ip tuntap add {t} mode tap 2>/dev/null; ip link set {t} master br-{z} up")
            xarxes += ["-nic", f"tap,ifname={t},script=no,downscript=no,model=virtio-net-pci,mac=52:54:00:{n:02x}:00:{i:02x}"]
        self.q = pexpect.spawn("qemu-system-x86_64", ["-enable-kvm", "-cpu", "host", "-m", str(self.mem), "-smp", "2", "-nographic",
                               "-drive", f"file={self.disc},if=virtio", *xarxes], encoding="utf-8", codec_errors="replace",
                               timeout=200, dimensions=(50, 160))
        self.q.logfile_read = open(LAB / f"consola-{self.nom}.txt", "a", encoding="utf-8")
        self.q.expect("login:")

    def entra(self, clau="opnsense"):
        self.q.sendline("root")
        self.q.expect("assword:")
        self.q.sendline(clau)
        self.q.expect("Enter an option: ")

    def atura(self):
        self.q.kill(9)
        self.q.wait()

    def respon(self, passos):
        """Contesta les preguntes del menú: [(text que s'espera, resposta)]."""
        for text, resposta in passos:
            self.q.expect(text)
            self.q.sendline(resposta)

    def ordre(self, text, limit=300):
        """Executa una ordre a la consola del sistema (opció 8) i torna al menú."""
        self.q.sendline("8")
        self.q.expect(r"root@[^\r\n]*[#%] ?")
        # La consola de root és csh i parteix les línies llargues: l'ordre es baixa sencera de l'equip de proves.
        (LAB / "www").mkdir(exist_ok=True)
        (LAB / "www" / "o").write_text(text + "\n")
        self.q.sendline("fetch -qo /tmp/o http://192.168.10.50:8000/o && sh /tmp/o ; echo @@FI-$?")
        self.q.expect(r"@@FI-(\d+)[\r\n]+", timeout=limit)
        codi, cos = self.q.match[1], self.q.before
        self.q.sendline("exit")
        self.q.expect("Enter an option: ")
        cos = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", cos).replace("\r", "")
        return int(codi), "\n".join(cos.split("\n")[1:]).strip()

    def adreca(self, numero, ip, bits, passarella=None, dhcp=None):
        """Opció 2 del menú: posa l'adreça d'una interfície, com ho faria una persona."""
        self.q.sendline("2")
        dialeg = [("number of the interface to configure: ", str(numero)), (r"via DHCP\? \[[yYnN/]+\] ", "n"),
                  (r"new \S+ IPv4 address\. Press <ENTER> for none:\s+> ", ip), (r"new \S+ IPv4 subnet bit count[^>]*> ", str(bits)),
                  (r"upstream gateway address\.[^>]*<ENTER> for none:\s+> ", passarella or ""),
                  (r"default IPv4 gateway\? \[[yYnN/]+\] ", "y"), (r"IPv4 name server, too\? \[[yYnN/]+\] ", "n"),
                  (r"name server or press <ENTER> for none:\s+> ", "9.9.9.9"),
                  (r"(?:via DHCP6|WAN tracking|via SLAAC)\? \[[yYnN/]+\] ", "n"), (r"new \S+ IPv6 address\. Press <ENTER> for none:\s+> ", ""),
                  (r"enable the DHCP server[^\[]*\[[yYnN/]+\] ", "y" if dhcp else "n"),
                  (r"start address of the IPv4 client address range: ", (dhcp or [""])[0]), (r"end address of the IPv4 client address range: ", (dhcp or [""])[-1]),
                  (r"(?:HTTPS to HTTP|web GUI certificate|access defaults)\? \[[yYnN/]+\] ", "n"), (r"to continue[^\n]*", ""),
                  ("Enter an option: ", None)]
        for _ in range(30):
            i = self.q.expect([d[0] for d in dialeg], timeout=90)
            if dialeg[i][1] is None:
                return
            self.q.sendline(dialeg[i][1])
        raise RuntimeError("El diàleg de l'opció 2 no s'acaba")

    def api(self, ip):
        """Crea una clau d'API per a root i torna el client, que només confia en el certificat d'aquest tallafocs."""
        php = ("require_once \"legacy_bindings.inc\"; $m = new OPNsense\\Auth\\User(); $u = $m->getUserByName(\"root\"); "
               "$k = $u->apikeys->add(); $m->serializeToConfig(); OPNsense\\Core\\Config::getInstance()->save(); "
               "echo \"@K\" . json_encode($k) . \"K@\";")
        _, text = self.ordre(f"php -r '{php}'")
        k = json.loads(re.search(r"@K(.*?)K@", text.replace("\n", ""))[1])
        clau = LAB / f"{self.nom}.clau"
        clau.touch(mode=0o600)
        clau.write_text(f"key={k['key']}\nsecret={k['secret']}\n")
        cert = LAB / f"{self.nom}.pem"
        # Al laboratori, la xarxa és nostra. En un cas real, el certificat es baixa des de la consola o la primera vegada per cable.
        cert.write_text(sh(f"openssl s_client -connect {ip}:443 </dev/null 2>/dev/null | openssl x509"))
        return Opn(f"https://{ip}", clau, cert)


fallades = []


def mira(que, be, detall=""):
    print(f"{'ok   ' if be else 'FALLA'} {que}" + ("" if be else f"\n        {detall}"), flush=True)
    if not be:
        fallades.append(que)


def arriba(origen, ip, port, proto="tcp"):
    return a(origen, f"timeout 4 bash -c ': </dev/{proto}/{ip}/{port}'")[0] == 0
