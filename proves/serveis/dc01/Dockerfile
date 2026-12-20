# Un controlador de domini amb Samba: parla el mateix LDAP que un Windows Server.
FROM ubuntu:26.04
RUN apt-get update -q && DEBIAN_FRONTEND=noninteractive apt-get install -y -q samba samba-ad-dc winbind krb5-user ldap-utils >/dev/null && rm -f /etc/samba/smb.conf
COPY engega.sh /
CMD ["/engega.sh"]
