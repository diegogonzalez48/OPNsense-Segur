#!/bin/bash
set -e
slapadd -f /slapd.conf <<L
dn: dc=escola,dc=example
objectClass: dcObject
objectClass: organization
o: escola
dc: escola

dn: ou=Users,dc=escola,dc=example
objectClass: organizationalUnit
ou: Users

dn: uid=opnsense,dc=escola,dc=example
objectClass: inetOrgPerson
uid: opnsense
cn: opnsense
sn: opnsense
userPassword: Sense-Valor-2026

dn: uid=laia,ou=Users,dc=escola,dc=example
objectClass: inetOrgPerson
uid: laia
cn: Laia
sn: Laia
mail: laia@escola.example
userPassword: Sense-Valor-2026
L
exec slapd -f /slapd.conf -h ldaps:/// -d stats
