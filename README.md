## 📰 Monitor Automatizado de Diários Oficiais (DOU e DODF)s

Projeto desenvolvido em Python para monitorar automaticamente
publicações no Diário Oficial da União (DOU) e Diário Oficial
do Distrito Federal (DODF), com busca por nome, leitura de PDF,
armazenamento em banco SQLite e notificação via WhatsApp.

## 🧠 Como funciona

- 🔎 Scraping do DOU via HTML
- 📄 Leitura de PDFs do DODF com PyPDF2
- 💾 Armazenamento em SQLite
- 🔁 Deduplicação de registros
- 📲 Envio de alertas via API (CallMeBot)
- ⏰ Suporte a agendamento automático (Windows Task Scheduler)

## 🧾 Como funciona a leitura dos diários
# 📘 DOU (Diário Oficial da União)

O sistema acessa diretamente as páginas oficiais do DOU e busca o nome informado nas seções:

DO1
DO2
DO3
## 📄 DODF (Diário Oficial do Distrito Federal)

O DODF é analisado diretamente a partir do PDF oficial diário (versão certificada).

O sistema:

Localiza automaticamente o PDF correto do dia
Baixa o arquivo
Lê todo o conteúdo
Procura o nome configurado
Salva a ocorrência se encontrar

Esse método é mais confiável que APIs públicas, que podem mudar ou sair do ar.

## 📁 Estrutura do Projeto
```
diario-monitor/
├── src/
│   ├── monitor.py      ← script principal (busca + salva + notifica)
│   ├── setup.py        ← configuração inicial (roda só uma vez)
│   └── consultar.py    ← consulta o banco de dados via terminal
├── data/
│   └── monitor.db      ← banco SQLite (criado automaticamente)
├── logs/
│   └── monitor.log     ← log de todas as execuções
├── agendar_windows.xml ← agendamento automático (Task Scheduler)
├── requirements.txt
└── README.md
```
## 🚀 Instalação (Windows)
1. Pré-requisitos
Python 3.10+ instalado
Download: https://www.python.org/downloads/

Durante a instalação:

✅ Marque "Add Python to PATH"

2. Instalar dependências

Abra o Prompt de Comando na pasta do projeto e execute:

pip install -r requirements.txt
Dependências utilizadas
requests
PyPDF2

(sqlite3 já vem com o Python)

3. Configuração inicial (só uma vez)
python src/setup.py

O assistente irá pedir:

Nome a monitorar
(ex: Adriel Antunes Simões de Lima)
Número de WhatsApp
(com código do país)

Exemplo:

556199999999 (não coloque o 9 padrão quem vem após o DDD)
API Key do WhatsApp

Veja abaixo como obter.

## 📱 Configurar WhatsApp (CallMeBot — gratuito)

Usamos o serviço CallMeBot

Passos:

Adicione o número:
+34 644 61 65 60 ou +34 644 78 13 70

Envie a mensagem:
I allow callmebot to send me messages

Você receberá:
Your API key is: XXXXX
Use essa chave no setup.py.

Mais informações:

https://www.callmebot.com/blog/free-api-whatsapp-messages/

## ▶️ Uso Manual

Buscar o dia atual:

python src/monitor.py

Buscar uma data específica:

python src/monitor.py 23-04-2026

Formato:

DD-MM-YYYY

## 🔍 Consultar o Banco de Dados

Ver todas as ocorrências:

python src/consultar.py

Filtrar por data:

python src/consultar.py 23-04-2026

Filtrar por fonte:

python src/consultar.py DOU
python src/consultar.py DODF

## ⏰ Agendamento Automático (Windows)

Para rodar automaticamente todo dia útil às 09:00:

Opção A — Importar via interface
Pressione:
Win + R

Digite:
taskschd.msc

Clique em:
Importar Tarefa…

Selecione:
agendar_windows.xml

Edite:
caminho do Python
caminho da pasta do projeto
Salve.

Opção B — Via terminal (Administrador)

Edite:
agendar_windows.xml

Execute:
schtasks /Create /XML "agendar_windows.xml" /TN "MonitorDiarioOficial"

Verificar se foi criado:
schtasks /Query /TN "MonitorDiarioOficial"

## 🗂️ Banco de Dados (SQLite)

Arquivo:

data/monitor.db
Tabela ocorrencias
Coluna	Descrição
id	ID único
fonte	DOU ou DODF
data_pub	Data da publicação
secao	Seção do diário
titulo	Título da publicação
trecho	Trecho encontrado
link	URL da publicação
notificado	1 se WhatsApp enviado
criado_em	Data do registro

Para visualizar diretamente o banco:

Recomendado usar:

DB Browser for SQLite

Download:

https://sqlitebrowser.org/

## 📋 Logs

Todos os registros ficam em:

logs/monitor.log

Exemplo real:

2026-04-28 09:00:01 [INFO] Iniciando busca | Nome: Adriel...
2026-04-28 09:00:03 [INFO] DOU HTML: 0 resultado(s)
2026-04-28 09:00:17 [INFO] PDF encontrado: DODF 076
2026-04-28 09:00:31 [INFO] DODF PDF: 0 resultado(s)
2026-04-28 09:00:31 [INFO] Execução concluída.

## ❓ Problemas comuns
Problema	Solução
python não reconhecido	Reinstale o Python marcando "Add to PATH"
WhatsApp não chega	Verifique se enviou a mensagem ao CallMeBot
Nenhum resultado encontrado	Pode não haver publicação naquele dia
Execução demora alguns segundos	Normal — o sistema testa múltiplos PDFs do DODF
Erro SSL	Execute: pip install --upgrade certifi

## ⚡ Observações importantes
O DODF pode levar 10 a 30 segundos para ser processado
Isso é normal, pois o sistema procura automaticamente o PDF correto
O DOU normalmente é mais rápido
