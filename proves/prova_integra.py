#!/usr/bin/env python3
"""Bloc 7: usuaris remots, certificat d'ACME, DNS dinàmic, registres, NetFlow i Grafana. Cal Docker."""
import base64
import hashlib
import hmac
import json
import os
import pathlib
import shutil
import ssl
import struct
import subprocess
import sys
import time
import traceback
import urllib.parse
import urllib.request

from demos import ACTIU, Demo
from instal import EX, api, laboratori, tallafocs, titol
from lab import LAB, a, arriba, fallades, mira, sh
from lab_php import php
from opn import Opn

AQUI = pathlib.Path(__file__).resolve().parent
CLAU = "Sense-Valor-2026"
C = LAB / "certs"
CONNECTORS = ["os-acme-client", "os-ddclient", "os-node_exporter", "os-stunnel"]


def etapa(f):
    titol(f.__doc__)
    try:
        f()
    except Exception:  # noqa: BLE001  una etapa que peta no ha d'amagar les altres
        mira(f.__name__, False, traceback.format_exc()[-2500:])


def certifica(nom, *noms, us="serverAuth"):
    alt = ",".join(f"DNS:{n}" for n in noms) or f"DNS:{nom}"
    sh(f"cd {C} && openssl req -x509 -newkey rsa:2048 -nodes -days 397 -subj '/CN={noms[0] if noms else nom}' -CA ca.crt -CAkey ca.key -addext basicConstraints=critical,CA:FALSE "
       f"-addext subjectAltName={alt} -addext extendedKeyUsage={us} -keyout {nom}.key -out {nom}.crt 2>/dev/null; chmod 644 {nom}.*")


def importa(tipus, nom, crt, clau=None):
    camps = {"action": "import" if clau else "existing", "descr": nom, "crt_payload": pathlib.Path(crt).read_text()}
    if clau:
        camps["prv_payload"] = pathlib.Path(clau).read_text()
    o.afegeix(f"trust/{tipus}/add", tipus, **camps)
    return next(f["refid"] for f in o.post(f"trust/{tipus}/search", {"current": 1, "rowCount": -1})["rows"] if f["descr"] == nom)


def contenidor(nom, imatge, ip, *mes, ordre=""):
    sh(f"docker run -d --name {nom} --hostname {nom}.empresa.lab --network lan --ip {ip} -v {C}:/certs:ro {' '.join(mes)} {imatge} {ordre}")


def noms(**equips):
    for nom, ip in equips.items():
        equip, domini = nom.replace("_", ".").split(".", 1)
        o.afegeix("unbound/settings/add_host_override", "host", enabled="1", hostname=equip, domain=domini, rr="A", server=ip)
    o.post("unbound/service/reconfigure")
    time.sleep(4)


def servidor(**camps):
    cos = ", ".join(f"'{k}' => {json.dumps(str(v))}".replace("$", "\\$") for k, v in camps.items())
    php(fw, f"$config['system']['authserver'][] = ['refid' => uniqid(), {cos}];")


def valida(nom, usuari, clau=CLAU):
    """El mateix que fa System ‣ Access ‣ Tester."""
    t = fw.ordre("cat > /tmp/v.php <<'FI'\n<?php require_once('script/load_phalcon.php'); $s = (new OPNsense\\Auth\\AuthenticationFactory())->get($argv[1]); "
                 "echo $s->authenticate($argv[2], $argv[3]) ? 'ENTRA' : 'NO', ' ', json_encode($s->getLastAuthProperties(), JSON_PARTIAL_OUTPUT_ON_ERROR), ' ', json_encode($s->getLastAuthErrors());\nFI\n"
                 f"php /tmp/v.php '{nom}' '{usuari}' '{clau}'")[1]
    if "Fatal error" in t:
        raise RuntimeError(t)
    print(f"  {nom} / {usuari}: {t[:60]} … {t[-160:]}")
    return "ENTRA" in t


def espera(que, f, segons=180):
    inici = time.time()
    while time.time() - inici < segons:
        try:
            r = f()
            if r:
                print(f"  {que}: {time.time() - inici:.0f} s")
                return r
        except Exception:  # noqa: BLE001
            pass
        time.sleep(4)
    return None


def registre(nom):
    return subprocess.run(["docker", "logs", "--tail", "40", nom], capture_output=True, text=True)


laboratori()
fw = tallafocs()
o = api(fw)
php(fw, "unset($config['interfaces']['wan']['blockpriv'], $config['interfaces']['wan']['blockbogons']); $config['interfaces']['opt1']['descr'] = 'DMZ'; "
        "$config['system']['hostname'] = 'fw01'; $config['system']['domain'] = 'empresa.lab';", "configctl filter reload")
sh(f"rm -rf {C}; mkdir -p {C}; cd {C}; openssl req -x509 -newkey rsa:2048 -nodes -days 1825 -subj '/CN=CA empresa' -addext basicConstraints=critical,CA:TRUE "
   "-addext keyUsage=critical,keyCertSign,cRLSign -keyout ca.key -out ca.crt 2>/dev/null")
for n in ("dc01", "ipa01", "ldapcert", "ddns", "acme"):
    certifica(n, f"{n}.empresa.lab")
certifica("client", us="clientAuth")
sh("docker network create -d bridge --subnet 192.168.10.0/24 --gateway 192.168.10.50 --ip-range 192.168.10.8/29 -o com.docker.network.bridge.name=br-lan lan; ip addr show br-lan; iptables -I FORWARD -j ACCEPT")
for n in ("dc01", "rad01", "ldapcert"):
    print(sh(f"docker build -q -t {n} {AQUI}/serveis/{n}", limit=600))
importa("ca", "CA empresa", C / "ca.crt")
noms(dc01_empresa_lab="192.168.10.10", ldapcert_empresa_lab="192.168.10.13", ddns_empresa_lab="10.0.0.1", acme_empresa_lab="10.0.0.1")


def connectors():
    """Connectors"""
    for c in CONNECTORS:
        t = fw.ordre(f"pkg install -y {c} >/tmp/p.txt 2>&1; tail -2 /tmp/p.txt; pkg query '%n %v' {c}", 600)
        mira(f"connector {c}", c in t[1], t[1])
    fw.ordre("configctl webgui restart")
    time.sleep(10)


def directori():
    """LDAP: un domini d'Active Directory (Samba)"""
    contenidor("dc01", "dc01", "192.168.10.10", "--privileged", f"-e CLAU={CLAU}")
    mira("dc01 engega", espera("dc01", lambda: "LLEST" in registre("dc01").stdout and arriba("pc01", "192.168.10.10", 636)), registre("dc01").stderr[-1500:])
    time.sleep(8)
    comuns = dict(type="ldap", host="dc01.empresa.lab", ldap_protver="3", ldap_scope="subtree", ldap_basedn="DC=empresa,DC=lab", ldap_authcn="OU=Persones,DC=empresa,DC=lab",
                  ldap_attr_user="sAMAccountName", ldap_binddn="CN=svc-opnsense,OU=Persones,DC=empresa,DC=lab", ldap_bindpw=CLAU)
    fw.ordre("pw groupshow wifi")
    o.afegeix("auth/group/add", "group", name="wifi", description="Poden fer servir la Wi-Fi")
    servidor(name="Domini", ldap_port="636", ldap_urltype="SSL - Encrypted", ldap_read_properties="1", ldap_sync_memberof="1", ldap_sync_create_local_users="1", ldap_sync_memberof_groups='wifi',
             ldap_extended_query="&(objectClass=user)(!(userAccountControl:1.2.840.113556.1.4.803:=2))", **comuns)
    servidor(name="Domini sense xifrar", ldap_port="389", ldap_urltype="TCP - Standard", **comuns)
    servidor(name="Domini StartTLS", ldap_port="389", ldap_urltype="StartTLS", **comuns)
    servidor(name="Domini per IP", ldap_port="636", ldap_urltype="SSL - Encrypted", **{**comuns, "host": "192.168.10.10"})
    mira("anna entra amb LDAPS", valida("Domini", "anna"))
    mira("amb una clau dolenta, no", not valida("Domini", "anna", "dolenta"))
    mira("amb la clau buida, tampoc", not valida("Domini", "anna", ""))
    mira("StartTLS també va", valida("Domini StartTLS", "anna"))
    mira("sense xifrar, el domini no ho accepta", not valida("Domini sense xifrar", "anna"))
    mira("per adreça, el certificat no quadra", not valida("Domini per IP", "anna"))
    mira("pere també és del domini", valida("Domini", "pere"))
    us = {u["name"]: u for u in o.post("auth/user/search", {"current": 1, "rowCount": -1})["rows"]}
    print({k: v.get("group_memberships") for k, v in us.items()})
    grup = next(g for g in o.post("auth/group/search", {"current": 1, "rowCount": -1})["rows"] if g["name"] == "wifi")
    print(grup)
    mira("anna té compte local i és del grup wifi", "anna" in us and "anna" in str(grup), str(us.keys()))
    mira("pere, que no és del grup, no en té", "pere" not in us)
    sh("docker exec dc01 samba-tool user disable pere")
    mira("pere es desactiva al domini i ja no entra", not valida("Domini", "pere"))
    sh("docker exec dc01 samba-tool user enable pere")
    # doble factor: la contrasenya és del domini i el codi, del tallafocs
    servidor(name="Domini TOTP", ldap_port="636", ldap_urltype="SSL - Encrypted", otpLength="6", **{**comuns, "type": "ldap-totp"})
    llavor = o.get("auth/user/new_otp_seed")["seed"]
    o.post(f"auth/user/set/{us['anna']['uuid']}", {"user": {"otp_seed": llavor}})
    k = base64.b32decode(llavor + "=" * (-len(llavor) % 8))
    h = hmac.new(k, struct.pack(">Q", int(time.time()) // 30), hashlib.sha1).digest()
    codi = f"{(struct.unpack('>I', h[h[-1] & 15:(h[-1] & 15) + 4])[0] & 0x7FFFFFFF) % 10**6:06d}"
    mira("domini i codi: entra", valida("Domini TOTP", "anna", codi + CLAU))
    mira("domini sense codi: no", not valida("Domini TOTP", "anna"))


def freeipa():
    """LDAP: FreeIPA sobre AlmaLinux 10"""
    imatge = next((i for i in ("quay.io/freeipa/freeipa-server:almalinux-10", "docker.io/freeipa/freeipa-server:almalinux-10") if subprocess.run(["docker", "pull", "-q", i], capture_output=True).returncode == 0), None)
    mira("hi ha imatge", imatge)
    print(imatge)
    contenidor("ipa01", imatge, "192.168.10.11", "--privileged", "--cgroupns=host", "-v /sys/fs/cgroup:/sys/fs/cgroup:rw", "--tmpfs /run", "--tmpfs /tmp", "--sysctl net.ipv6.conf.all.disable_ipv6=0",
               "-v ipa:/data", f"-e PASSWORD={CLAU}", ordre="ipa-server-install -U -r IPA.EMPRESA.LAB -n ipa.empresa.lab --no-ntp --no-host-dns --skip-mem-check")
    mira("FreeIPA s'instal·la", espera("ipa01", lambda: "FreeIPA server configured" in registre("ipa01").stdout + registre("ipa01").stderr, 900), (registre("ipa01").stdout + registre("ipa01").stderr)[-2500:])
    e = f"docker exec ipa01 bash -c \"echo {CLAU} | kinit admin >/dev/null && "
    print(sh("docker exec ipa01 cat /etc/almalinux-release /etc/ipa/ca.crt | head -3; docker exec ipa01 rpm -q ipa-server 389-ds-base"))
    sh(e + f"ipa group-add wifi; echo Primera-Clau-2026 | ipa user-add joan --first=Joan --last=Puig --password; ipa group-add-member wifi --users=joan\"")
    sh(f"docker exec ipa01 bash -c \"printf 'Primera-Clau-2026\\n{CLAU}\\n{CLAU}\\n' | kinit joan; ipa user-show joan | grep -i group\"")     # la primera vegada, l'usuari canvia la clau
    sh(f"docker exec ipa01 bash -c \"printf 'dn: uid=opnsense,cn=sysaccounts,cn=etc,dc=ipa,dc=empresa,dc=lab\\nobjectClass: account\\nobjectClass: simplesecurityobject\\nuid: opnsense\\nuserPassword: {CLAU}\\n"
       f"passwordExpirationTime: 20380119031407Z\\nnsIdleTimeout: 0\\n' | ldapadd -H ldap://localhost -x -D 'cn=Directory Manager' -w {CLAU}\"")
    (C / "ipa.crt").write_text(sh("docker exec ipa01 cat /etc/ipa/ca.crt"))
    importa("ca", "CA FreeIPA", C / "ipa.crt")
    noms(ipa01_empresa_lab="192.168.10.11")
    servidor(name="FreeIPA", type="ldap", host="ipa01.empresa.lab", ldap_port="636", ldap_urltype="SSL - Encrypted", ldap_protver="3", ldap_scope="subtree", ldap_basedn="dc=ipa,dc=empresa,dc=lab",
             ldap_authcn="cn=users,cn=accounts,dc=ipa,dc=empresa,dc=lab", ldap_attr_user="uid", ldap_binddn="uid=opnsense,cn=sysaccounts,cn=etc,dc=ipa,dc=empresa,dc=lab", ldap_bindpw=CLAU,
             ldap_read_properties="1", ldap_sync_memberof="1", ldap_sync_create_local_users="1", ldap_sync_memberof_groups='wifi')
    mira("joan entra amb FreeIPA", valida("FreeIPA", "joan"))
    mira("amb una clau dolenta, no", not valida("FreeIPA", "joan", "dolenta"))
    us = {u["name"]: u for u in o.post("auth/user/search", {"current": 1, "rowCount": -1})["rows"]}
    mira("joan té compte local, del grup wifi", "joan" in us, str(us.keys()))
    sh("docker rm -f ipa01")


def radius():
    """RADIUS: FreeRADIUS sobre AlmaLinux 10"""
    contenidor("rad01", "rad01", "192.168.10.12")
    mira("rad01 engega", espera("rad01", lambda: "Ready to process requests" in registre("rad01").stdout, 60), registre("rad01").stdout[-1500:])
    servidor(name="RADIUS", type="radius", host="192.168.10.12", radius_secret="Secret-del-laboratori-sense-valor", radius_auth_port="1812", radius_timeout="5", radius_protocol="PAP")
    mira("marta entra per RADIUS amb Message-Authenticator obligatori", valida("RADIUS", "marta"), registre("rad01").stdout[-1500:])
    mira("amb una clau dolenta, no", not valida("RADIUS", "marta", "dolenta"))


def google():
    """LDAP amb certificat de client, com el de Google Workspace"""
    contenidor("ldapcert", "ldapcert", "192.168.10.13")
    mira("ldapcert engega", espera("ldapcert", lambda: arriba("pc01", "192.168.10.13", 636), 60), registre("ldapcert").stderr[-1500:])
    ca = next(f["refid"] for f in o.post("trust/ca/search", {"current": 1, "rowCount": -1})["rows"] if f["descr"] == "CA empresa")
    cert = importa("cert", "client LDAP de Google", C / "client.crt", C / "client.key")
    dades = dict(type="ldap", ldap_urltype="SSL - Encrypted", ldap_protver="3", ldap_scope="subtree", ldap_basedn="dc=escola,dc=example", ldap_authcn="ou=Users,dc=escola,dc=example",
                 ldap_attr_user="mail", ldap_binddn="uid=opnsense,dc=escola,dc=example", ldap_bindpw=CLAU)
    servidor(name="Google directe", host="ldapcert.empresa.lab", ldap_port="636", **dades)
    mira("sense certificat de client, no es pot", not valida("Google directe", "laia@escola.example"))
    o.post("stunnel/services/add_item", {"service": {"enabled": "1", "accept_address": "127.0.0.1", "accept_port": "1636", "connect_address": "ldapcert.empresa.lab", "connect_port": "636", "cacert": ca,
                                                     "clientmode": "1", "servercert": cert, "description": "LDAP de Google"}})
    o.post("stunnel/service/reconfigure")
    time.sleep(4)
    servidor(name="Google", host="127.0.0.1", ldap_port="1636", **{**dades, "ldap_urltype": "TCP - Standard"})
    mira("per l'stunnel, laia entra amb el correu", valida("Google", "laia@escola.example"), fw.ordre("cat /usr/local/etc/stunnel/stunnel.conf; sockstat -l4 | grep 1636; tail -20 /var/log/stunnel/latest.log")[1])
    mira("amb una clau dolenta, no", not valida("Google", "laia@escola.example", "dolenta"))
    mira("l'stunnel només escolta dins del tallafocs", not arriba("pc01", "192.168.10.1", 1636))


def certificat():
    """Certificat per ACME amb validació per DNS"""
    global o
    sh("apt-get install -y -q bind9 bind9-dnsutils >/dev/null 2>&1; systemctl stop named apparmor; aa-teardown", ok=False)
    for k in ("acme", "ddns"):
        (LAB / f"{k}.tsig").write_text(sh(f"tsig-keygen -a hmac-sha256 {k}"))
    z = LAB / "bind"
    shutil.rmtree(z, ignore_errors=True)
    z.mkdir()
    (z / "zona").write_text("$TTL 60\n@ IN SOA ns.empresa.test. admin.empresa.test. 1 60 60 600 60\n@ IN NS ns.empresa.test.\nns IN A 10.0.0.1\nfw01 IN A 198.51.100.1\n")
    (z / "named.conf").write_text((LAB / "acme.tsig").read_text() + (LAB / "ddns.tsig").read_text() + f"""
options {{ directory "{z}"; pid-file "{z}/pid"; session-keyfile "{z}/s.key"; listen-on {{ 10.0.0.1; 127.0.0.1; }}; listen-on-v6 {{ none; }}; recursion no; dnssec-validation no; }};
controls {{ }};
zone "empresa.test" {{ type primary; file "{z}/zona";
  update-policy {{ grant acme name _acme-challenge.fw01.empresa.test. TXT; grant ddns name fw01.empresa.test. A; }}; }};
""")
    subprocess.Popen(["named", "-g", "-u", "root", "-c", str(z / "named.conf")], stdout=(z / "log").open("w"), stderr=subprocess.STDOUT)
    (C / "pebble.json").write_text(json.dumps({"pebble": {"listenAddress": "0.0.0.0:14000", "managementListenAddress": "0.0.0.0:15000", "certificate": "/certs/acme.crt", "privateKey": "/certs/acme.key",
                                                          "httpPort": 80, "tlsPort": 443, "profiles": {"default": {"description": "com Let's Encrypt", "validityPeriod": 5529600}}}}))
    sh(f"docker run -d --name pebble --network host -v {C}:/certs:ro -e PEBBLE_VA_NOSLEEP=1 -e PEBBLE_WFE_NONCEREJECT=0 ghcr.io/letsencrypt/pebble:2.10.3 -config /certs/pebble.json -dnsserver 10.0.0.1:53")
    time.sleep(5)
    f = LAB / "acme.camps"
    f.touch(mode=0o600)
    f.write_text("dns_service=dns_nsupdate\ndns_sleep=5\ndns_nsupdate_server=10.0.0.1\ndns_nsupdate_zone=empresa.test\ndns_nsupdate_key=" + (LAB / "acme.tsig").read_text().strip().replace("\n", "\\n") + "\n")
    f.chmod(0o600)
    os.environ["ACME_DNS"] = str(f)
    import certificat_acme
    detall = lambda: fw.ordre("ls -la /var/log/acmeclient /var/log/acme.sh.log; tail -25 /var/log/acmeclient/*; tail -c 6000 /var/log/acme.sh.log | tr -d '\\r' | cut -c1-300")[1] + registre("pebble").stdout[-1200:]  # noqa: E731
    try:
        cert = certificat_acme.main(["fw01.empresa.test"], "custom", custom_ca="https://acme.empresa.lab:14000/dir")
    except SystemExit:
        mira("certificat fet", False, detall())
        return
    mira("certificat fet", True)
    d = ssl._create_unverified_context()
    (LAB / "pebble-arrel.pem").write_bytes(urllib.request.urlopen("https://127.0.0.1:15000/roots/0", context=d).read())
    ref = next(x["refid"] for x in o.post("trust/cert/search", {"current": 1, "rowCount": -1})["rows"] if "fw01.empresa.test" in x["descr"] + x.get("commonname", ""))
    php(fw, f"$config['system']['webgui']['ssl-certref'] = '{ref}'; $config['system']['webgui']['althostnames'] = 'fw01.empresa.test';", "configctl webgui restart")
    time.sleep(12)
    web = f"curl -sS --cacert {LAB}/pebble-arrel.pem --resolve fw01.empresa.test:443:192.168.10.1 -o /dev/null -w '%{{http_code}} %{{ssl_verify_result}}' https://fw01.empresa.test/"
    serie = "echo | openssl s_client -connect 192.168.10.1:443 -servername fw01.empresa.test 2>/dev/null | openssl x509 -noout -serial -issuer -dates -ext subjectAltName"
    t = sh(web, ok=False)
    mira("el navegador se'n refia, sense avisos", t == "200 0", t)
    un = sh(serie)
    print(un)
    # A partir d'ara els guions hi parlen pel nom i comproven el certificat com un navegador: així, quan es renova, res no es trenca.
    sh(f"echo '192.168.10.1 fw01.empresa.test' >> /etc/hosts; cat /etc/ssl/certs/ca-certificates.crt {LAB}/pebble-arrel.pem > {LAB}/autoritats.pem")
    os.environ.pop("OPN_CERT", None)
    os.environ.update(OPN_URL="https://fw01.empresa.test", SSL_CERT_FILE=str(LAB / "autoritats.pem"))
    o = Opn()
    mira("l'API, pel nom i amb el certificat públic", "system" in str(o.get("core/system/status")).lower())
    try:
        Opn("https://192.168.10.1").get("core/system/status")
        be = False
    except OSError as e:
        be = "CERTIFICATE_VERIFY_FAILED" in str(e)
    mira("per l'adreça, el client es nega a parlar-hi", be)
    d1 = Demo("l12-certificat", "El certificat del tallafocs, de debò i sense obrir cap port")
    d1.a("pc01", "curl -sI https://fw01.empresa.test | head -1", f"curl -sI --cacert {LAB}/pebble-arrel.pem --resolve fw01.empresa.test:443:192.168.10.1 https://fw01.empresa.test | head -1")
    d1.a("pc01", "openssl s_client -connect fw01.empresa.test:443 </dev/null 2>/dev/null | openssl x509 -noout -issuer -dates", serie.replace("-serial -issuer -dates -ext subjectAltName", "-issuer -dates"))
    d1.desa()
    # renovar: el web ha de canviar de certificat tot sol
    fw.ordre(f"configctl acmeclient sign-cert {cert} || /usr/local/opnsense/scripts/OPNsense/AcmeClient/lecert.php --mode issue --cert {cert} --force", 300)
    dos = espera("renovació", lambda: (lambda x: x if x.split("\n")[0] != un.split("\n")[0] else None)(sh(serie)), 120)
    mira("en renovar-lo, el web agafa el nou", dos, detall())
    r = subprocess.run(f"printf 'server 10.0.0.1\\nzone empresa.test\\nupdate add www.empresa.test. 60 A 1.2.3.4\\nsend\\n' | nsupdate -k {LAB}/acme.tsig", shell=True, capture_output=True, text=True)
    mira("la clau d'ACME no pot canviar cap altre nom", r.returncode != 0 and "REFUSED" in r.stderr, r.stderr)


def dinamic():
    """DNS dinàmic"""
    codi = f'''
import base64, http.server, ssl, subprocess, urllib.parse
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query))
        be = self.headers.get("Authorization") == "Basic " + base64.b64encode(b"fw01:{CLAU}").decode()
        if be:
            subprocess.run(["nsupdate", "-k", "{LAB}/ddns.tsig"], input=f"server 10.0.0.1\\nzone empresa.test\\nupdate delete {{q['hostname']}}. A\\nupdate add {{q['hostname']}}. 60 A {{q['myip']}}\\nsend\\n", text=True)
        print(self.path, be, flush=True)
        self.send_response(200 if be else 401); self.end_headers(); self.wfile.write(b"good" if be else b"badauth")
s = http.server.HTTPServer(("10.0.0.1", 443), H)
c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); c.load_cert_chain("{C}/ddns.crt", "{C}/ddns.key"); s.socket = c.wrap_socket(s.socket, server_side=True); s.serve_forever()
'''
    subprocess.Popen([sys.executable, "-u", "-c", codi], stdout=(LAB / "ddns.log").open("w"), stderr=subprocess.STDOUT)
    fw.ordre("ifconfig vtnet1 alias 1.2.3.4/32")      # ddclient només publica adreces públiques de debò
    f = LAB / "ddns.clau"
    f.touch(mode=0o600)
    f.write_text(CLAU)
    print(sh(f"DDNS_CLAU={f} python3 {EX}/ddns.py custom ddns.empresa.lab fw01 fw01.empresa.test"))
    quina = lambda: sh("dig +short @10.0.0.1 fw01.empresa.test")  # noqa: E731
    detall = lambda: (LAB / "ddns.log").read_text()[-800:] + fw.ordre("tail -20 /var/log/ddclient/latest.log; ps ax | grep ddclient; cat /usr/local/etc/ddclient.json | sed 's/Sense-Valor[^\"]*/…/g'")[1]  # noqa: E731
    mira("el nom apunta a l'adreça de la WAN", espera("ddns", lambda: quina() == "1.2.3.4", 150), quina() + detall())
    fw.ordre("ifconfig vtnet1 -alias 1.2.3.4; ifconfig vtnet1 alias 1.2.3.5/32")
    mira("canvia l'adreça i el nom la segueix", espera("ddns, canvi", lambda: quina() == "1.2.3.5", 150), quina() + detall())


def portal():
    """Portal captiu amb els usuaris del domini"""
    php(fw, "$config['system']['authserver'][] = ['refid' => uniqid(), 'type' => 'voucher', 'name' => 'Vals', 'usernameLength' => '6', 'passwordLength' => '8'];")
    sh(f"python3 {EX}/zones.py && python3 {EX}/convidats.py")
    z = o.post("captiveportal/settings/search_zones", {"current": 1, "rowCount": -1})["rows"][0]["uuid"]
    gid = next(g["gid"] for g in o.post("auth/group/search", {"current": 1, "rowCount": -1})["rows"] if g["name"] == "wifi")
    cert = next((x["refid"] for x in o.post("trust/cert/search", {"current": 1, "rowCount": -1})["rows"] if "fw01.empresa.test" in x["descr"] + x.get("commonname", "")), "")
    print(o.post(f"captiveportal/settings/set_zone/{z}", {"zone": {"authservers": "Domini", "authEnforceGroup": gid, "certificate": cert, "servername": "fw01.empresa.test"}}))
    print(o.post("captiveportal/service/reconfigure"))
    sh("ip addr replace 203.0.113.10/32 dev lo; mkdir -p /tmp/internet; echo internet > /tmp/internet/index.html; cd /tmp/internet; (python3 -m http.server 80 --bind 203.0.113.10 >/dev/null 2>&1 &)")
    sh("ip netns add convidat; ip link add v-convidat type veth peer name eth0 netns convidat; ip link set v-convidat master br-lan up; ethtool -K v-convidat tx off >/dev/null; ip netns exec convidat ethtool -K eth0 tx off; "
       "ip -n convidat link set lo up; ip -n convidat link set eth0 up; ip -n convidat link add link eth0 name eth0.20 type vlan id 20; ip -n convidat link set eth0.20 up; ip -n convidat addr add 192.168.20.150/24 dev eth0.20; ip -n convidat route add default via 192.168.20.1")
    time.sleep(4)
    t = a("convidat", "curl -sm 8 -i http://203.0.113.10/")[1]
    print(t[:400])
    mira("el portal és HTTPS i amb nom", "https://fw01.empresa.test" in t, t[:400])
    base = f"--cacert {LAB}/pebble-arrel.pem --resolve fw01.empresa.test:8000:192.168.20.1 https://fw01.empresa.test:8000"
    entra = lambda u, c=CLAU: a("convidat", f"curl -sSm 15 {base}/api/captiveportal/access/logon/0/ --data-urlencode user={u} --data-urlencode password={c}")[1]  # noqa: E731
    r = entra("pere")
    mira("pere, que no és del grup wifi, no entra", '"AUTHORIZED"' not in r and "NOT" in r, r)
    r = entra("anna")
    mira("anna entra amb la contrasenya del domini", '"AUTHORIZED"' in r, r)
    time.sleep(3)
    mira("i navega", a("convidat", "curl -sm 8 http://203.0.113.10/")[1] == "internet")


def registres():
    """Registres, NetFlow i Grafana"""
    d = LAB / "registres"
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(EX / "registres", d)
    sh(f"cd {d} && ./certificat.sh log01.empresa.lab && echo GRAFANA_CLAU={CLAU} > .env && chmod 600 .env && docker compose up -d --quiet-pull 2>&1 | tail -3", limit=600)
    importa("ca", "CA registres", d / "certs" / "ca.crt")
    importa("cert", "fw01 registres", d / "certs" / "fw01.crt", d / "certs" / "fw01.key")
    sh(f"python3 {EX}/zones.py && python3 {EX}/registres.py log01.empresa.lab 192.168.10.50")
    for _ in range(3):
        a("kali", "nmap -Pn -n -T4 -p 21-25,443,445,3306,3389,5432,8006 10.0.0.2", limit=60)
        a("web01", "timeout 2 nc -zw1 192.168.10.20 445; timeout 2 nc -zw1 172.16.0.1 22")
        a("pc01", "for i in 1 2 3; do curl -so /dev/null -m 20 https://speed.cloudflare.com/__down?bytes=3000000; done")
    g = "http://127.0.0.1:3000"
    cap = {"Authorization": "Basic " + base64.b64encode(f"admin:{CLAU}".encode()).decode()}

    def demana(cami, **q):
        return json.load(urllib.request.urlopen(urllib.request.Request(f"{g}{cami}?{urllib.parse.urlencode(q)}", headers=cap), timeout=10))

    def loki(expr):
        r = demana("/api/datasources/proxy/uid/loki/loki/api/v1/query", query=expr)["data"]["result"]
        return [(x["metric"], float(x["value"][1])) for x in r]

    detall = lambda: sh(f"cd {d} && docker compose ps; docker compose logs --tail 12", ok=False)[-5000:] + fw.ordre("cat /usr/local/etc/syslog-ng.conf.d/*dest*; tail -8 /var/log/system/latest.log; sockstat -4 | grep -E '6514|9100'")[1][-2500:]  # noqa: E731
    r = espera("registres a Loki", lambda: loki('sum by (accio) (count_over_time({origen="opnsense", programa="filterlog"}[30m]))'), 120)
    print(r)
    mira("els registres arriben xifrats a Loki", r and any(x[0].get("accio") == "block" for x in r), detall())
    r = loki('topk(5, sum by (src) (count_over_time({origen="opnsense", accio="block"}[30m])))')
    print(r)
    mira("kali surt entre els que més proven", any(x[0].get("src") == "10.0.0.66" for x in r), str(r))
    consulta = 'topk(5, sum by (dst_addr) (sum_over_time({origen="netflow"} | json dst_addr="dst_addr", bytes="bytes" | unwrap bytes [30m])))'

    def fluxos():
        a("pc01", "curl -so /dev/null -m 20 https://speed.cloudflare.com/__down?bytes=3000000")
        time.sleep(16)
        return next((r for r in [loki(consulta)] if any(x[0].get("dst_addr") == "192.168.10.20" and x[1] > 1e6 for x in r)), None)

    r = espera("fluxos", fluxos, 300)
    print(r, loki(consulta), sh(f"cd {d} && docker compose exec -T goflow2 sh -c 'wc -l /fluxos/fluxos.json; tail -n 3 /fluxos/fluxos.json'; timeout 20 tcpdump -ni br-lan -c 3 udp port 2055 2>&1 | tail -4", ok=False)[:2500])
    mira("el NetFlow arriba i diu qui gasta", r, detall())
    r = espera("mètriques", lambda: demana("/api/datasources/proxy/uid/prometheus/api/v1/query", query='up{job="opnsense"}')["data"]["result"][0]["value"][1] == "1", 90)
    mira("Prometheus llegeix el tallafocs", r, detall())
    mira("pc01 no pot llegir les mètriques", not arriba("pc01", "192.168.10.1", 9100))
    mira("OPNsense també guarda fluxos (Insight)", "ok" in str(o.get("diagnostics/netflow/status")) or o.get("diagnostics/netflow/status"), str(o.get("diagnostics/netflow/status")))
    r = subprocess.run("echo hola | openssl s_client -connect 192.168.10.50:6514 -ign_eof 2>&1 | grep -i alert", shell=True, capture_output=True, text=True, timeout=20)
    mira("qui no té certificat no pot escriure registres falsos", "certificate required" in r.stdout.lower(), r.stdout)
    sh(f"cd {d} && docker compose stop alloy")
    fw.ordre("logger -p auth.notice prova-mentre-log01-cau")
    sh(f"cd {d} && docker compose start alloy")
    fw.ordre("sleep 5; logger -p auth.notice prova-quan-log01-torna")
    torna = espera("torna a enviar", lambda: demana("/api/datasources/proxy/uid/loki/loki/api/v1/query", query='sum(count_over_time({origen="opnsense"} |= "prova-quan-log01-torna" [10m]))')["data"]["result"], 180)
    mira("si log01 cau i torna, els registres continuen", torna, detall())
    r = demana("/api/datasources/proxy/uid/loki/loki/api/v1/query", query='sum(count_over_time({origen="opnsense"} |= "prova-mentre-log01-cau" [10m]))')["data"]["result"]
    print("el que es va enviar mentre era apagat:", "ha arribat" if r else "s'ha PERDUT")
    if ACTIU:
        time.sleep(30)
        t = sh(f"{sys.executable} {AQUI}/captures.py grafana", ok=False, limit=200)
        mira("tots els gràfics tenen dades", "sense dades: 0" in t, t + fw.ordre("ps axww | grep node_exp; cat /etc/rc.conf.d/node_exporter; fetch -qo - http://192.168.10.1:9100/metrics | grep -E '^node_(cpu|mem|netw)' | head")[1])


ETAPES = (connectors, directori, radius, google, certificat, dinamic, portal, registres, freeipa)
for f in ETAPES:
    if len(sys.argv) > 1 and f.__name__ not in sys.argv[1:]:
        continue
    etapa(f)
if ACTIU:
    print(sh(f"{sys.executable} {AQUI}/captures.py integra", ok=False, limit=400))
fw.atura()
print(f"\n{len(fallades)} fallades")
sys.exit(len(fallades) > 0)
