# FreeRADIUS d'AlmaLinux 10, amb la configuració que surt a la lliçó.
FROM almalinux:10
RUN dnf install -y -q freeradius freeradius-utils openssl make >/dev/null && cd /etc/raddb/certs && ./bootstrap >/dev/null 2>&1 && chown -R root:radiusd . && chmod 640 *.pem *.key
COPY clients.conf /etc/raddb/clients.conf
COPY authorize /etc/raddb/mods-config/files/authorize
RUN chown root:radiusd /etc/raddb/clients.conf /etc/raddb/mods-config/files/authorize && chmod 640 /etc/raddb/clients.conf /etc/raddb/mods-config/files/authorize
CMD ["radiusd", "-X"]
