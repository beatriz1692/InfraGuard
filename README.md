# InfraGuard
IT Infrastructure Monitoring and Alert Management System - Sistema de Monitoramento de Infraestrutura de TI e Gerenciamento de Alertas

# 🛡️ InfraGuard

Sistema web para gerenciamento de ativos, acompanhamento de incidentes e monitoramento simulado de infraestrutura de TI, desenvolvido com **Python**, **Streamlit** e **SQLite** para fins de aprendizado e portfólio.

---

## 🎯 Apresentação

### Objetivo
Construir uma aplicação completa, organizada e de fácil manutenção que demonstre na prática conceitos essenciais de desenvolvimento em Python: interface web interativa, arquitetura modular, banco de dados relacional com chaves estrangeiras, regras de negócio, relatórios analíticos e exportação de dados.

### Problema que busca resolver
Em ambientes de TI — especialmente equipes pequenas ou ambientes de estudo —, controlar equipamentos cadastrados, acompanhar incidentes por severidade e manter histórico de verificações em planilhas soltas dificulta a visibilidade operacional. O **InfraGuard** centraliza o inventário de computadores, a gestão de alertas e a geração de relatórios em uma única interface simples.

---

## ✨ Funcionalidades

- **Navegação lateral organizada (Sidebar):** acesso rápido às 5 seções dedicadas (`Dashboard`, `Computadores`, `Central de Alertas`, `Monitoramento` e `Relatórios`) com ícones e destaque da página ativa via `st.navigation` e `st.Page`.
- **Dashboard principal:** indicadores gerais, resumo dos computadores, resumo dos alertas, gráficos gerais e alertas mais recentes.
- **Gerenciamento de computadores (CRUD completo):** cadastro com validação e bloqueio de IP duplicado, pesquisa por nome ou IP, filtro por status (`Todos`, `Online`, `Offline`), edição e exclusão com confirmação obrigatória para evitar remoções acidentais.
- **Central de Alertas:** cadastro de eventos associados a computadores com 5 categorias (`Disponibilidade`, `Desempenho`, `Armazenamento`, `Segurança`, `Sistema operacional`), 4 severidades (`Baixa`, `Média`, `Alta`, `Crítica`), 3 status (`Aberto`, `Em análise`, `Resolvido`), pesquisa combinada, atualização de status com carimbo de data/hora e histórico preservado mesmo após exclusão do equipamento.
- **Monitoramento simulado:** verificação sob demanda (acionada exclusivamente por botão) que avalia disponibilidade (`Offline`), uso simulado de CPU (`> 85%`) e armazenamento (`> 90%`), gerando alertas automaticamente sem duplicar alertas já ativos (`Aberto` ou `Em análise`).
- **Relatórios analíticos:** filtro por período (`Últimos 7 dias`, `Últimos 30 dias`, `Todo o período`), indicadores resumidos, gráficos de alertas por categoria, severidade, status e evolução ao longo do tempo, além da tabela de relatório de alertas do período.
- **Histórico de monitoramento:** registro persistente no SQLite de todas as execuções manuais de verificação, exibido da mais recente para a mais antiga.
- **Exportação CSV compatível com Excel em português:** download de alertas filtrados, relatório de alertas por período e histórico de monitoramento utilizando delimitador `;` e codificação UTF-8 com BOM (preservando acentuação).

---

## 🧰 Tecnologias

- **Python** (biblioteca padrão: `sqlite3`, `datetime`, `random`, `csv`, `io`, `pathlib`)
- **Streamlit** (interface web, formulários, métricas, gráficos e exportação)
- **SQLite** (banco de dados relacional em arquivo local)
- **Git e GitHub** (versionamento e publicação de portfólio)

---

## 🏗️ Arquitetura

O projeto separa a interface das regras de negócio e do acesso a dados:

| Arquivo | Responsabilidade |
|---|---|
| `app.py` | Camada de interface Streamlit com barra lateral (`st.navigation` / `st.Page`) dividida em 5 páginas (`Dashboard`, `Computadores`, `Central de Alertas`, `Monitoramento` e `Relatórios`). |
| `src/database.py` | Conexão com o SQLite (com `PRAGMA foreign_keys = ON`), inicialização automática das tabelas e operações CRUD de computadores. |
| `src/alerts.py` | Regras da Central de Alertas: cadastro, validação, consulta com filtros combinados, atualização de status, indicadores e controle de duplicidade. |
| `src/monitoring.py` | Simulação de métricas de CPU e armazenamento, avaliação das regras de alerta, integração sem duplicidade e persistência do histórico de execuções. |
| `src/reports.py` | Consultas agregadas por período (indicadores, agrupamentos para gráficos, série temporal) e geração de arquivos CSV em UTF-8 com BOM e delimitador `;`. |

---

## 📁 Estrutura de Pastas

```text
InfraGuard/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
├── src/
│   ├── database.py
│   ├── alerts.py
│   ├── monitoring.py
│   └── reports.py
├── data/
│   └── .gitkeep
└── screenshots/
    └── .gitkeep
```

> **Nota:** o arquivo `data/infraguard.db` não é versionado no repositório público; ele é criado e inicializado automaticamente na primeira execução da aplicação.

---

## 🚀 Instalação e Execução

### Pré-requisitos
- **Python 3.10+** instalado e disponível no terminal.

### Passo a passo (Windows PowerShell)

1. **Clone o repositório e acesse a pasta do projeto:**
   ```powershell
   git clone https://github.com/SEU-USUARIO/InfraGuard.git
   cd InfraGuard
   ```

2. **Crie o ambiente virtual:**
   ```powershell
   python -m venv .venv
   ```

3. **Ative o ambiente virtual no Windows:**
   ```powershell
   .venv\Scripts\Activate.ps1
   ```
   > Se o PowerShell bloquear a execução de scripts, libere para o usuário atual com:
   > `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`

4. **Instale as dependências:**
   ```powershell
   pip install -r requirements.txt
   ```

5. **Inicie a aplicação:**
   ```powershell
   python -m streamlit run app.py
   ```

O Streamlit abrirá a interface automaticamente no navegador (por padrão em `http://localhost:8501`).

---

## 🗄️ Banco de Dados

O InfraGuard utiliza **SQLite** através do módulo nativo `sqlite3`, armazenando os dados localmente em `data/infraguard.db`. Todas as consultas são parametrizadas (`?`) e todas as conexões ativam verificação de chaves estrangeiras (`PRAGMA foreign_keys = ON`).

Na primeira execução, `inicializar_banco()` cria automaticamente as tabelas e popula cinco computadores fictícios de demonstração caso a tabela `computadores` esteja vazia:

- **`computadores`**: armazena `id` (chave primária autoincrementável), `nome`, `ip` (único), `sistema_operacional` e `status`.
- **`alertas`**: armazena `id`, `computador_id` (chave estrangeira para `computadores.id` com `ON DELETE SET NULL`), `nome_computador` (preserva o nome do equipamento no histórico mesmo após exclusão), `titulo`, `descricao`, `categoria`, `severidade`, `status`, `data_criacao` e `data_atualizacao`.
- **`historico_monitoramento`**: armazena `id`, `data_execucao`, `computadores_verificados`, `condicoes_identificadas` e `alertas_gerados` para cada execução manual do monitoramento simulado.

---

## 🖼️ Capturas de Tela

A pasta `screenshots/` está preparada para armazenar as capturas reais da interface:

- Dashboard principal: Visão geral dos computadores cadastrados, indicadores operacionais e alertas recentes. (`dashboard.png`)
- Gerenciamento de computadores: Cadastro, consulta, edição, filtros e exclusão de equipamentos. (`gerenciamento_computadores.png`)
- Central de alertas: Visualização, filtragem e gerenciamento dos incidentes registrados. (`central_alertas.png`)
- Monitoramento simulado: Execução manual das verificações e geração automática de alertas. (`monitoramento_simulado.png`)
- Relatórios e histórico: Indicadores, gráficos analíticos e histórico das execuções de monitoramento. (`relatorios.png`)

<img width="1535" height="716" alt="image" src="https://github.com/user-attachments/assets/c7c2c3fb-6de1-40fd-ac93-13b2eaa45353" />
<img width="1535" height="695" alt="image" src="https://github.com/user-attachments/assets/07d5c5fd-986a-4db3-85bd-d463d90bdef2" />
<img width="1532" height="724" alt="image" src="https://github.com/user-attachments/assets/905a1a5e-0779-488c-975b-393a9e7257f1" />
<img width="1534" height="714" alt="image" src="https://github.com/user-attachments/assets/ad113dc8-f2e5-4956-8151-11f0a43d4118" />


---

## ⚠️ Limitações

- **Monitoramento totalmente simulado:** os percentuais de uso de CPU e armazenamento são gerados aleatoriamente (`10%` a `100%`) apenas para fins educacionais e de demonstração.
- **Sem coleta real ou varredura de rede:** o projeto não executa ping, SNMP, SSH, agentes locais nem acessa máquinas reais da rede.
- **Ambiente local:** destinado a uso individual, estudo e demonstração de portfólio; não possui autenticação de usuários nem controle de permissões.

---

## 🔮 Melhorias Futuras

Possíveis evoluções planejadas para versões futuras (ainda não implementadas):

- Autenticação de usuários e perfis de acesso.
- Notificações simuladas ou integração opcional por e-mail/webhook.
- Configuração de limites personalizados de CPU e armazenamento pela interface.
- Agendamento opcional de verificações simuladas.
- Suíte automatizada de testes com `pytest`.
