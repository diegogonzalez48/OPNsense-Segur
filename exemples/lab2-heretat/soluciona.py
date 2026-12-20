#!/usr/bin/env python3
"""Lab 2, solució: la part que es pot fer per l'API. Abans, al web, posa HTTPS; després, SSH, el registre i la contrasenya de root."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import zones  # noqa: E402
from convidats import busca  # noqa: E402
from opn import Opn  # noqa: E402

o = Opn()
zones.main()                                            # primer entra la política bona…
zones.treu(o, ("la LAN no pot entrar", "la DMZ necessita", "TEMPORAL", "escriptori del cap", "web publicat"))     # …i després surt la dolenta
o.post("firewall/filter/apply")
tecnic = busca(o, "auth/user/search", "name", "tecnic.extern")
if tecnic:
    o.post(f"auth/user/del/{tecnic['uuid']}")
