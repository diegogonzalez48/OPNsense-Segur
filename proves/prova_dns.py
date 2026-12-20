import time
from instal import EX, api, laboratori, tallafocs
from lab import a, sh
laboratori(); fw = tallafocs(); o = api(fw)
print(sh(f"python3 {EX}/dns.py", limit=300))
for i in range(12):
    time.sleep(15)
    print(i, a("pc01", "dig +short example.net; dig +short bank.example.net; dig +short opnsense.org")[1].replace("\n", " "))
print(o.post("unbound/diagnostics/test_blocklist", {"domain": "example.net", "src": "192.168.10.20"}))
print(fw.ordre("grep -o '.example.net.:[^]]*]' /var/unbound/data/dnsbl.json | head; tail -c 900 /var/unbound/data/dnsbl.json; echo; cat /usr/local/etc/unbound/unbound-blocklists.conf; grep -i 'module-config\\|num-threads' /var/unbound/unbound.conf; grep -i dnsbl /var/log/resolver/latest.log /var/log/system/latest.log | tail; ls -la /var/unbound/data /var/unbound/unbound-dnsbl")[1])
