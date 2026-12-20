"""Canvis que al web es fan en pàgines sense API. Aquí, amb el PHP del mateix OPNsense."""

CAPCALERA = ('<?php require_once("config.inc"); require_once("util.inc"); require_once("interfaces.inc"); require_once("filter.inc"); '
             'require_once("system.inc"); global $config;\n')


def php(fw, cos, despres=""):
    codi, text = fw.ordre(f"cat > /tmp/c.php <<'FIPHP'\n{CAPCALERA}{cos}\nwrite_config('laboratori');\necho \"FET\\n\";\nFIPHP\n"
                          f"php /tmp/c.php && {{ {despres or 'true'}; }}")
    if "FET" not in text:
        raise RuntimeError(text)
    return text
