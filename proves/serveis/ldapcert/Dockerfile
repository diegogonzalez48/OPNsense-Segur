# Un LDAP que, com el de Google, només parla amb qui té un certificat de client.
FROM ubuntu:26.04
RUN apt-get update -q && DEBIAN_FRONTEND=noninteractive apt-get install -y -q slapd ldap-utils >/dev/null
COPY engega.sh slapd.conf /
CMD ["/engega.sh"]
