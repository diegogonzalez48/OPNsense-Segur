#!/bin/bash
set -e
samba-tool domain provision --realm=EMPRESA.LAB --domain=EMPRESA --adminpass="$CLAU" --server-role=dc --use-rfc2307 --option="tls enabled = yes" \
  --option="tls certfile = /certs/dc01.crt" --option="tls keyfile = /certs/dc01.key" --option="tls cafile = /certs/ca.crt" >/dev/null 2>&1
install -m 600 /certs/dc01.key /var/lib/samba/private/tls.key
sed -i 's#^\(\s*tls keyfile = \).*#\1/var/lib/samba/private/tls.key#' /etc/samba/smb.conf
samba-tool ou create "OU=Persones" >/dev/null
for u in anna pere svc-opnsense; do samba-tool user create "$u" "$CLAU" --userou="OU=Persones" >/dev/null; done
samba-tool group add wifi >/dev/null && samba-tool group addmembers wifi anna >/dev/null
echo LLEST
exec samba -F --no-process-group
