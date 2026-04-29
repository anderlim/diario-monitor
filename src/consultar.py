"""
Consulta o banco de dados e exibe ocorrências encontradas.
Uso:
    python src/consultar.py              ← todas as ocorrências
    python src/consultar.py 23-04-2026  ← filtra por data
    python src/consultar.py DOU         ← filtra por fonte
"""

import sqlite3
import sys
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).parent.parent
DB_PATH  = BASE_DIR / "data" / "monitor.db"

RESET  = "\033[0m"
BOLD   = "\033[1m"
CYAN   = "\033[96m"
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
GREY   = "\033[90m"


def conectar():
    if not DB_PATH.exists():
        print(f"{RED}Banco de dados não encontrado.{RESET}")
        print("Execute primeiro: python src/monitor.py")
        sys.exit(1)
    return sqlite3.connect(DB_PATH)


def listar_ocorrencias(filtro: str | None = None):
    conn = conectar()
    conn.row_factory = sqlite3.Row

    query = "SELECT * FROM ocorrencias"
    params = []

    if filtro:
        filtro_up = filtro.upper()
        if filtro_up in ("DOU", "DODF"):
            query  += " WHERE fonte = ?"
            params  = [filtro_up]
        else:
            # assume que é uma data DD-MM-YYYY
            query  += " WHERE data_pub = ?"
            params  = [filtro]

    query += " ORDER BY criado_em DESC"

    cur  = conn.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def resumo():
    conn = conectar()
    conn.row_factory = sqlite3.Row
    total     = conn.execute("SELECT COUNT(*) FROM ocorrencias").fetchone()[0]
    dou_c     = conn.execute("SELECT COUNT(*) FROM ocorrencias WHERE fonte='DOU'").fetchone()[0]
    dodf_c    = conn.execute("SELECT COUNT(*) FROM ocorrencias WHERE fonte='DODF'").fetchone()[0]
    execucoes = conn.execute("SELECT COUNT(*) FROM execucoes").fetchone()[0]
    ultima    = conn.execute("SELECT MAX(data_exec) FROM execucoes").fetchone()[0]
    conn.close()
    print(f"\n{BOLD}{'─'*58}{RESET}")
    print(f"{BOLD}  📊 Resumo do banco de dados{RESET}")
    print(f"{'─'*58}")
    print(f"  Total de ocorrências : {CYAN}{total}{RESET}")
    print(f"  DOU                  : {dou_c}")
    print(f"  DODF                 : {dodf_c}")
    print(f"  Execuções realizadas : {execucoes}")
    print(f"  Última execução      : {GREY}{ultima or 'nenhuma'}{RESET}")
    print(f"{'─'*58}\n")


def exibir(rows):
    if not rows:
        print(f"\n{YELLOW}Nenhuma ocorrência encontrada.{RESET}\n")
        return

    print(f"\n{BOLD}{'─'*58}{RESET}")
    print(f"{BOLD}  Ocorrências encontradas: {len(rows)}{RESET}")
    print(f"{'─'*58}\n")

    for row in rows:
        notif = f"{GREEN}✅ notificado{RESET}" if row["notificado"] else f"{YELLOW}⏳ pendente{RESET}"
        print(f"{BOLD}[{row['fonte']}]{RESET}  {CYAN}{row['data_pub']}{RESET}  •  {notif}")
        print(f"  Seção    : {row['secao'] or 'N/D'}")
        print(f"  Título   : {row['titulo'] or 'N/D'}")
        print(f"  Trecho   : {GREY}{(row['trecho'] or '')[:180]}…{RESET}")
        print(f"  Link     : {row['link']}")
        print(f"  Salvo em : {row['criado_em']}")
        print()


def main():
    filtro = sys.argv[1] if len(sys.argv) > 1 else None
    resumo()
    rows = listar_ocorrencias(filtro)
    exibir(rows)


if __name__ == "__main__":
    main()
