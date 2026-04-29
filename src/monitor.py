"""
Monitor de Diários Oficiais
Busca nome em DOU e DODF e salva ocorrências no SQLite.
"""

import sqlite3
import requests
import json
import re
import urllib.parse
from datetime import datetime, date
from pathlib import Path
import time
import logging
import sys
import os
import unicodedata

# ---------------------------------------------------------------------------
# Configuração
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).parent.parent
DB_PATH  = BASE_DIR / "data" / "monitor.db"
LOG_PATH = BASE_DIR / "logs" / "monitor.log"
CFG_PATH = BASE_DIR / "config.json"

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_PATH, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
def load_config() -> dict:
    if not CFG_PATH.exists():
        log.error(f"Arquivo de configuração não encontrado: {CFG_PATH}")
        log.error("Execute primeiro: python src/setup.py")
        sys.exit(1)
    with open(CFG_PATH, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# Banco de Dados
# ---------------------------------------------------------------------------
def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS ocorrencias (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            fonte        TEXT    NOT NULL,
            data_pub     TEXT    NOT NULL,
            secao        TEXT,
            titulo       TEXT,
            trecho       TEXT,
            link         TEXT,
            notificado   INTEGER DEFAULT 0,
            criado_em    TEXT    DEFAULT (datetime('now','localtime'))
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS execucoes (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            data_exec  TEXT,
            data_busca TEXT,
            fonte      TEXT,
            status     TEXT,
            total      INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()


def salvar_ocorrencia(fonte, data_pub, secao, titulo, trecho, link) -> int | None:
    """Salva apenas se ainda não existe (deduplicação por link+fonte)."""
    conn = sqlite3.connect(DB_PATH)
    cur  = conn.cursor()
    cur.execute(
        "SELECT id FROM ocorrencias WHERE fonte=? AND link=? AND data_pub=?",
        (fonte, link, data_pub),
    )
    if cur.fetchone():
        conn.close()
        return None
    cur.execute(
        """INSERT INTO ocorrencias (fonte, data_pub, secao, titulo, trecho, link)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (fonte, data_pub, secao, titulo, trecho, link),
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return new_id


def registrar_execucao(data_busca, fonte, status, total):
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO execucoes (data_exec, data_busca, fonte, status, total) VALUES (datetime('now','localtime'),?,?,?,?)",
        (data_busca, fonte, status, total),
    )
    conn.commit()
    conn.close()


def marcar_notificado(oc_id: int):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE ocorrencias SET notificado=1 WHERE id=?", (oc_id,))
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# WhatsApp via CallMeBot
# ---------------------------------------------------------------------------
def enviar_whatsapp(cfg: dict, mensagem: str):
    phone   = cfg.get("whatsapp_phone", "")
    api_key = cfg.get("whatsapp_apikey", "")
    if not phone or not api_key:
        log.warning("WhatsApp não configurado — pulando notificação.")
        return
    url = (
        f"https://api.callmebot.com/whatsapp.php"
        f"?phone={phone}&text={urllib.parse.quote(mensagem)}&apikey={api_key}"
    )
    try:
        r = requests.get(url, timeout=15)
        if r.status_code == 200:
            log.info("✅ WhatsApp enviado.")
        else:
            log.warning(f"WhatsApp retornou {r.status_code}: {r.text[:200]}")
    except Exception as e:
        log.error(f"Erro ao enviar WhatsApp: {e}")


# ---------------------------------------------------------------------------
# Scraper — Diário Oficial da União (DOU)
# ---------------------------------------------------------------------------
def buscar_dou(nome: str, data_busca: str) -> list[dict]:
    """
    Busca no DOU usando leitura direta das páginas HTML.
    Funciona mesmo quando a API muda.
    """
    resultados = []

    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    secoes = ["do1", "do2", "do3"]

    for secao in secoes:
        try:
            url = f"https://www.in.gov.br/leiturajornal?data={data_busca}&secao={secao}"

            r = requests.get(url, headers=headers, timeout=60)

            if r.status_code != 200:
                log.warning(f"DOU {secao} retornou {r.status_code}")
                continue

            texto = r.text.lower()

            if nome.lower() in texto:

                idx = texto.find(nome.lower())

                trecho = r.text[
                    max(0, idx-200):
                    idx+400
                ]

                trecho = re.sub(r"<[^>]+>", " ", trecho)

                resultados.append({
                    "fonte": "DOU",
                    "data_pub": data_busca,
                    "secao": secao.upper(),
                    "titulo": f"Encontrado em {secao.upper()}",
                    "trecho": trecho[:500],
                    "link": url
                })

        except Exception as e:
            log.error(f"Erro DOU {secao}: {e}")

    log.info(f"DOU HTML: {len(resultados)} resultado(s)")

    return resultados


def _buscar_dou_html(nome: str, data_busca: str, headers: dict) -> list[dict]:
    """Fallback: lê a página HTML do DOU."""
    resultados = []
    url = f"https://www.in.gov.br/leiturajornal?data={data_busca}&secao=do1"
    secoes = ["do1", "do2", "do3"]
    for secao in secoes:
        try:
            url_s = f"https://www.in.gov.br/leiturajornal?data={data_busca}&secao={secao}"
            r = requests.get(url_s, headers=headers, timeout=60)
            if nome.lower() in r.text.lower():
                # Extrai trechos ao redor do nome
                idx = r.text.lower().find(nome.lower())
                trecho = r.text[max(0, idx-150):idx+300]
                trecho = re.sub(r"<[^>]+>", " ", trecho).strip()
                resultados.append({
                    "fonte":    "DOU",
                    "data_pub": data_busca,
                    "secao":    secao.upper(),
                    "titulo":   f"Encontrado em {secao.upper()}",
                    "trecho":   trecho[:500],
                    "link":     url_s,
                })
        except Exception as e:
            log.error(f"DOU HTML fallback erro ({secao}): {e}")
    return resultados


# ---------------------------------------------------------------------------
# Scraper — Diário Oficial do Distrito Federal (DODF)
# ---------------------------------------------------------------------------

def normalizar_texto(txt: str) -> str:
    if not txt:
        return ""

    # Remove acentos
    txt = unicodedata.normalize("NFD", txt)
    txt = "".join(
        c for c in txt
        if unicodedata.category(c) != "Mn"
    )

    # Maiúsculo
    txt = txt.upper()

    # Remove espaços múltiplos
    txt = re.sub(r"\s+", " ", txt)

    return txt

import PyPDF2
from io import BytesIO


def buscar_dodf(nome: str, data_busca: str) -> list[dict]:

    resultados = []

    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    try:

        dt = datetime.strptime(data_busca, "%d-%m-%Y")

        ano = dt.strftime("%Y")
        mes = dt.strftime("%m")
        dia = dt.strftime("%d")

        nomes_meses = {
            "01": "01_Janeiro",
            "02": "02_Fevereiro",
            "03": "03_Março",
            "04": "04_Abril",
            "05": "05_Maio",
            "06": "06_Junho",
            "07": "07_Julho",
            "08": "08_Agosto",
            "09": "09_Setembro",
            "10": "10_Outubro",
            "11": "11_Novembro",
            "12": "12_Dezembro"
        }

        mes_nome = nomes_meses[mes]

        # Tentar vários números de DODF
        for numero in range(50, 150):

            numero_str = str(numero).zfill(3)

            pdf_url = (
                "https://dodf.df.gov.br/dodf/jornal/visualizar-pdf?"
                f"pasta={ano}|{mes_nome}|DODF%20{numero_str}%20{dia}-{mes}-{ano}|"
                f"&arquivo=DODF%20{numero_str}%20{dia}-{mes}-{ano}%20INTEGRA.pdf"
            )

            r_pdf = requests.get(pdf_url, headers=headers, timeout=20)

            if r_pdf.status_code == 200:

                log.info(f"PDF encontrado: DODF {numero_str}")

                pdf = BytesIO(r_pdf.content)

                reader = PyPDF2.PdfReader(pdf)

                texto_total = ""

                for pagina in reader.pages:
                    texto_total += pagina.extract_text() or ""
                
                # Normalizar texto
                texto_norm = normalizar_texto(texto_total)
                nome_norm = normalizar_texto(nome)

                # Remove TODOS espaços e quebras
                texto_continuo = re.sub(r"\s+", "", texto_norm)
                nome_continuo = re.sub(r"\s+", "", nome_norm)

                if nome_continuo in texto_continuo:

                    # Trecho seguro
                    trecho = texto_total[:500]

                    resultados.append({
                        "fonte": "DODF",
                        "data_pub": data_busca,
                        "secao": "PDF",
                        "titulo": f"DODF {numero_str}",
                        "trecho": trecho[:500],
                        "link": pdf_url
                    })

                break  # achou o PDF, parar loop

        if not resultados:
            log.info("DODF PDF: 0 resultado(s)")

    except Exception as e:
        log.error(f"Erro DODF PDF: {e}")

    return resultados

# ---------------------------------------------------------------------------
# Orquestrador principal
# ---------------------------------------------------------------------------
def executar(data_busca: str | None = None):
    cfg  = load_config()
    nome = cfg.get("nome_busca", "Adriel Antunes Simões de Lima")

    if not data_busca:
        hoje = date.today()
        data_busca = hoje.strftime("%d-%m-%Y")

    log.info(f"{'='*60}")
    log.info(f"Iniciando busca  |  Nome: {nome}  |  Data: {data_busca}")
    log.info(f"{'='*60}")

    init_db()
    novas = []

    # ---- DOU ----
    try:
        resultados_dou = buscar_dou(nome, data_busca)
        for r in resultados_dou:
            oc_id = salvar_ocorrencia(**r)
            if oc_id:
                log.info(f"[DOU] Nova ocorrência salva (id={oc_id}): {r['titulo'][:60]}")
                novas.append((oc_id, r))
        registrar_execucao(data_busca, "DOU", "ok", len(resultados_dou))
    except Exception as e:
        log.error(f"Falha DOU: {e}")
        registrar_execucao(data_busca, "DOU", f"erro: {e}", 0)

    time.sleep(2)  # respeito ao servidor

    # ---- DODF ----
    try:
        resultados_dodf = buscar_dodf(nome, data_busca)
        for r in resultados_dodf:
            oc_id = salvar_ocorrencia(**r)
            if oc_id:
                log.info(f"[DODF] Nova ocorrência salva (id={oc_id}): {r['titulo'][:60]}")
                novas.append((oc_id, r))
        registrar_execucao(data_busca, "DODF", "ok", len(resultados_dodf))
    except Exception as e:
        log.error(f"Falha DODF: {e}")
        registrar_execucao(data_busca, "DODF", f"erro: {e}", 0)

    # ---- Notificações ----
    if novas:
        log.info(f"🔔 {len(novas)} nova(s) ocorrência(s)! Enviando WhatsApp…")
        for oc_id, r in novas:
            msg = (
                f"🔍 *Diário Oficial — Alerta*\n\n"
                f"👤 Nome: {nome}\n"
                f"📰 Fonte: {r['fonte']}\n"
                f"📅 Data: {r['data_pub']}\n"
                f"📂 Seção: {r['secao']}\n"
                f"📌 Título: {r['titulo'][:80]}\n"
                f"📝 Trecho: {r['trecho'][:200]}\n"
                f"🔗 Link: {r['link']}"
            )
            enviar_whatsapp(cfg, msg)
            marcar_notificado(oc_id)
            time.sleep(3)  # evita flood
    else:
        log.info(f"Nenhuma nova ocorrência encontrada para {data_busca}.")

    log.info("Execução concluída.\n")


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    data_arg = sys.argv[1] if len(sys.argv) > 1 else None
    executar(data_arg)
