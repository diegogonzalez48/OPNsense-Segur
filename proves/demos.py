"""Grava demos en format asciicast v2 amb el que passa de debò al laboratori, i la seva transcripció."""
import json
import os
import pathlib
import re
import selectors
import subprocess
import time

from lab import CLAU_ROOT

SORTIDA = pathlib.Path(__file__).resolve().parent.parent / "docs" / "demos"
ACTIU = os.environ.get("GRAVA") == "1"


class Demo:
    def __init__(self, nom, titol, files=28, columnes=110):
        self.nom, self.titol, self.mida, self.t, self.e = nom, titol, (columnes, files), 0.5, []

    def surt(self, text, espera=0.0):
        self.e.append([round(self.t, 3), "o", text.replace("\r\n", "\n").replace("\n", "\r\n")])
        self.t += espera

    def nota(self, text):
        self.surt(f"\x1b[1;36m# {text}\x1b[0m\n", 1.6)

    def tecleja(self, qui, ordre):
        self.surt(f"\x1b[1;32m{qui}\x1b[0m$ ", 0.5)
        for lletra in ordre:
            self.surt(lletra, 0.03)
        self.surt("\n", 0.2)

    def a(self, equip, ordre, real=None, limit=200, qui=None):
        """Escriu l'ordre i l'executa en un equip del laboratori (None: l'equip d'administració). Es grava amb el seu ritme."""
        self.tecleja(qui or equip or "admin", ordre)
        base = ["ip", "netns", "exec", equip] if equip else []
        p = subprocess.Popen([*base, "bash", "-c", real or ordre], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        s = selectors.DefaultSelector()
        s.register(p.stdout, selectors.EVENT_READ)
        inici, tot, marca = time.time(), "", self.t
        while time.time() - inici < limit:
            if s.select(0.2):
                b = os.read(p.stdout.fileno(), 4096)
                if not b:
                    break
                tros = b.decode(errors="replace")
                tot += tros
                self.t = max(self.t, marca + time.time() - inici)
                self.surt(tros)
        p.wait()
        self.t += 1.5
        return tot

    def mostra(self, qui, ordre, text):
        self.tecleja(qui, ordre)
        self.surt(text.rstrip() + "\n", 1.5)

    def desa(self):
        if not ACTIU:
            return
        SORTIDA.mkdir(parents=True, exist_ok=True)
        cap = {"version": 2, "width": self.mida[0], "height": self.mida[1], "title": self.titol, "env": {"TERM": "xterm-256color"}}
        self.surt("", 2)
        cos = "\n".join([json.dumps(cap, ensure_ascii=False)] + [json.dumps(x, ensure_ascii=False) for x in self.e]) + "\n"
        text = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", "".join(x[2] for x in self.e)).replace("\r\n", "\n").replace("\r", "")
        for secret in (CLAU_ROOT,):
            assert secret not in text, f"{self.nom}: la demo ensenya una contrasenya"
        (SORTIDA / f"{self.nom}.cast").write_text(cos, encoding="utf-8")
        (SORTIDA / f"{self.nom}.txt").write_text(re.sub(r"\n{3,}", "\n\n", "\n".join(l.rstrip() for l in text.split("\n"))).strip() + "\n", encoding="utf-8")


class Cinta:
    """Fa de registre de la consola sèrie i, mentre grava, apunta cada tros amb la seva hora."""

    def __init__(self, fitxer):
        self.f, self.trossos, self.grava = fitxer, [], False

    def write(self, s):
        self.f.write(s)
        if self.grava:
            self.trossos.append((time.time(), s))

    def flush(self):
        self.f.flush()

    def a_demo(self, demo, pausa=1.2):
        darrer = self.trossos[0][0]
        for t, s in self.trossos:
            demo.t += min(t - darrer, pausa)
            darrer = t
            demo.e.append([round(demo.t, 3), "o", s])
