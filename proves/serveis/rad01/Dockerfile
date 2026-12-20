# FreeRADIUS d'AlmaLinux 10, amb la configuració que surt a la lliçó.
FROM almalinux:10
RUN dnf install -y -q freeradius freeradius-utils >/dev/null
COPY clients.conf /etc/raddb/clients.conf
COPY authorize /etc/raddb/mods-config/files/authorize
RUN chown root:radiusd /etc/raddb/clients.conf /etc/raddb/mods-config/files/authorize && chmod 640 /etc/raddb/clients.conf /etc/raddb/mods-config/files/authorize
CMD ["radiusd", "-X"]
