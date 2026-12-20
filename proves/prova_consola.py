#!/usr/bin/env python3
"""Instal·la i actualitza des de zero, encara que hi hagi una còpia preparada."""
from instal import PREPARAT, laboratori, matriu, tallafocs

PREPARAT.unlink(missing_ok=True)
laboratori()
fw = tallafocs()
matriu("Què passa de sèrie", [("pc01", "172.16.0.10", 80, True), ("web01", "192.168.10.20", 445, False), ("web01", "1.1.1.1", 443, False), ("kali", "10.0.0.2", 443, False)])
fw.q.close(force=True)
