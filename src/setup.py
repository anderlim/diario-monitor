"""
Setup inicial — cria config.json interativamente.
Execute uma única vez antes de usar o monitor.
"""

import json
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent
CFG_PATH = BASE_DIR / "config.json"


def banner():
    print("""
╔══════════════════════════════════════════════════════════╗
║          Monitor de Diários Oficiais — Setup             ║
╚══════════════════════════════════════════════════════════╝
""")


def main():
    banner()

    print("Vamos configurar o monitor. Pressione ENTER para aceitar o padrão.\n")

    nome = input("Nome a monitorar [Adriel Antunes Simões de Lima]: ").strip()
    if not nome:
        nome = "Adriel Antunes Simões de Lima"

    print("""
── WhatsApp via CallMeBot (gratuito) ──────────────────────
  1. Adicione o número +34 644 61 65 60 nos seus contatos.
  2. Envie a mensagem: I allow callmebot to send me messages
  3. Você receberá sua API KEY por WhatsApp em segundos.
  Mais info: https://www.callmebot.com/blog/free-api-whatsapp-messages/
───────────────────────────────────────────────────────────
""")

    phone   = input("Seu número WhatsApp (com código do país, ex: 556199999999): ", "⚠️ IMPORTANTE: Não inclua o 9 após o DDD.").strip()
    api_key = input("Sua API KEY do CallMeBot: ").strip()

    cfg = {
        "nome_busca":       nome,
        "whatsapp_phone":   phone,
        "whatsapp_apikey":  api_key,
    }

    with open(CFG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)

    print(f"\n✅ Configuração salva em: {CFG_PATH}")
    print("\nAgora você pode rodar:")
    print("   python src/monitor.py                  ← busca o dia de hoje")
    print("   python src/monitor.py 23-04-2026       ← busca uma data específica")
    print("\nPara agendar automaticamente, use o Agendador de Tarefas do Windows.")
    print("Consulte o README.md para o passo a passo.\n")


if __name__ == "__main__":
    main()
