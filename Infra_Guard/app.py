import streamlit as st

from src.alerts import (
    CATEGORIAS_ALERTA,
    SEVERIDADES_ALERTA,
    STATUS_ALERTA,
    atualizar_status_alerta,
    cadastrar_alerta,
    listar_alertas,
    obter_indicadores_alertas,
)
from src.database import (
    atualizar_computador,
    excluir_computador,
    inicializar_banco,
    inserir_computador,
    listar_computadores,
)
from src.monitoring import (
    executar_verificacao,
    listar_historico_monitoramento,
)
from src.reports import (
    COLUNAS_EXPORTACAO_ALERTAS,
    COLUNAS_EXPORTACAO_HISTORICO,
    PERIODOS_RELATORIO,
    contar_alertas_por_categoria,
    contar_alertas_por_severidade,
    contar_alertas_por_status,
    gerar_csv_utf8,
    obter_alertas_por_dia,
    obter_resumo_alertas_periodo,
)

# Configuração global da aplicação Streamlit
st.set_page_config(
    page_title="InfraGuard — Monitoramento de Infraestrutura",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Garante que o banco SQLite e todas as tabelas estejam prontos
inicializar_banco()

# Inicialização de estados de interface (somente estados temporários de UI)
if "mensagem_sucesso" not in st.session_state:
    st.session_state["mensagem_sucesso"] = ""

if "ultimo_monitoramento" not in st.session_state:
    st.session_state["ultimo_monitoramento"] = None

if "filtros_alertas_ativos" not in st.session_state:
    st.session_state["filtros_alertas_ativos"] = {
        "termo_busca": "",
        "categoria": "Todas",
        "severidade": "Todas",
        "status": "Todos",
    }


def exibir_mensagem_sucesso():
    """Exibe e limpa a mensagem temporária de sucesso após uma ação concluída."""
    if st.session_state["mensagem_sucesso"]:
        st.success(st.session_state["mensagem_sucesso"])
        st.session_state["mensagem_sucesso"] = ""


def formatar_tabela_alertas(alertas):
    """Formata uma lista de alertas com as colunas padronizadas para exibição e CSV."""
    return [
        {
            "Título do alerta": alerta["Título do alerta"],
            "Nome do computador": alerta["Nome do computador"],
            "Categoria": alerta["Categoria"],
            "Severidade": alerta["Severidade"],
            "Status": alerta["Status"],
            "Descrição": alerta["Descrição"],
            "Data de criação": alerta["Data de criação"],
            "Data de atualização": alerta["Data de atualização"],
        }
        for alerta in alertas
    ]


def contar_status_computadores(computadores):
    """Calcula totais de computadores online e offline a partir da lista carregada."""
    online = sum(1 for pc in computadores if pc["Status"] == "Online")
    offline = len(computadores) - online
    return online, offline


# ============================================================
# PÁGINA 1 — DASHBOARD
# ============================================================
def pagina_dashboard():
    st.title("📊 Dashboard")
    st.caption(
        "Visão geral da infraestrutura monitorada, disponibilidade dos equipamentos e situação dos alertas."
    )
    exibir_mensagem_sucesso()

    todos_computadores = listar_computadores()
    todos_alertas = listar_alertas()
    indicadores_alertas = obter_indicadores_alertas()

    total_pcs = len(todos_computadores)
    pcs_online, pcs_offline = contar_status_computadores(todos_computadores)
    alertas_ativos = indicadores_alertas["abertos"] + indicadores_alertas["em_analise"]

    # Indicadores gerais
    st.subheader("Indicadores gerais")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total de computadores", total_pcs)
    col2.metric("Computadores online", pcs_online)
    col3.metric("Computadores offline", pcs_offline)
    col4.metric("Alertas ativos", alertas_ativos)

    st.divider()

    # Resumo dos alertas
    st.subheader("Resumo dos alertas")
    col_a1, col_a2, col_a3, col_a4 = st.columns(4)
    col_a1.metric("Total de alertas", indicadores_alertas["total"])
    col_a2.metric("Alertas abertos", indicadores_alertas["abertos"])
    col_a3.metric("Alertas em análise", indicadores_alertas["em_analise"])
    col_a4.metric(
        "Alertas críticos não resolvidos",
        indicadores_alertas["criticos_nao_resolvidos"],
    )

    st.divider()

    # Gráficos gerais já existentes
    st.subheader("Distribuição de alertas")
    if indicadores_alertas["total"] == 0:
        st.info("Ainda não há alertas cadastrados para exibir gráficos.")
    else:
        col_g1, col_g2 = st.columns(2)
        with col_g1:
            st.caption("Alertas por severidade")
            st.bar_chart(
                contar_alertas_por_severidade(),
                x="Severidade",
                y="Quantidade",
            )
        with col_g2:
            st.caption("Alertas por status")
            st.bar_chart(
                contar_alertas_por_status(),
                x="Status",
                y="Quantidade",
            )

    st.divider()

    # Resumo dos computadores e alertas recentes lado a lado
    col_res_pc, col_res_al = st.columns(2)

    with col_res_pc:
        st.subheader("Resumo dos computadores")
        if todos_computadores:
            resumo_pcs = [
                {
                    "Nome": pc["Nome"],
                    "IP": pc["IP"],
                    "Sistema operacional": pc["Sistema operacional"],
                    "Status": pc["Status"],
                }
                for pc in todos_computadores
            ]
            st.dataframe(resumo_pcs, hide_index=True)
        else:
            st.info("Nenhum computador cadastrado até o momento.")

    with col_res_al:
        st.subheader("Alertas mais recentes")
        if todos_alertas:
            recentes = [
                {
                    "Título do alerta": alerta["Título do alerta"],
                    "Computador": alerta["Nome do computador"],
                    "Severidade": alerta["Severidade"],
                    "Status": alerta["Status"],
                }
                for alerta in todos_alertas[:5]
            ]
            st.dataframe(recentes, hide_index=True)
        else:
            st.info("Nenhum alerta registrado até o momento.")


# ============================================================
# PÁGINA 2 — COMPUTADORES
# ============================================================
def pagina_computadores():
    st.title("💻 Computadores")
    st.caption(
        "Gerencie o inventário de equipamentos: consulte, filtre, cadastre, edite ou remova computadores."
    )
    exibir_mensagem_sucesso()

    todos_computadores = listar_computadores()
    pcs_online, pcs_offline = contar_status_computadores(todos_computadores)

    col1, col2, col3 = st.columns(3)
    col1.metric("Total de computadores", len(todos_computadores))
    col2.metric("Online", pcs_online)
    col3.metric("Offline", pcs_offline)

    st.divider()

    # Pesquisa, filtros e listagem
    st.subheader("Computadores cadastrados")

    col_busca, col_filtro = st.columns([2, 1])
    termo_busca = col_busca.text_input(
        "Pesquisar por nome ou IP",
        placeholder="Ex: PC-RH ou 192.168.1.10",
        key="busca_computadores",
    )
    status_filtro = col_filtro.selectbox(
        "Filtrar por status",
        ["Todos", "Online", "Offline"],
        key="filtro_status_computadores",
    )

    computadores_filtrados = listar_computadores(
        termo_busca=termo_busca,
        status_filtro=status_filtro,
    )

    if computadores_filtrados:
        dados_tabela = [
            {
                "Nome": pc["Nome"],
                "IP": pc["IP"],
                "Sistema operacional": pc["Sistema operacional"],
                "Status": pc["Status"],
            }
            for pc in computadores_filtrados
        ]
        st.dataframe(dados_tabela, hide_index=True)
    else:
        st.info("Nenhum computador encontrado com os critérios informados.")

    st.divider()

    # Cadastro, edição e exclusão organizados em abas
    st.subheader("Gerenciar computadores")

    aba_cadastrar, aba_editar, aba_excluir = st.tabs(
        ["Cadastrar computador", "Editar computador", "Excluir computador"]
    )

    with aba_cadastrar:
        with st.form("form_cadastro_computador"):
            nome = st.text_input("Nome do computador")
            ip = st.text_input("Endereço IP")
            sistema_operacional = st.text_input("Sistema operacional")
            status = st.selectbox("Status", ["Online", "Offline"])

            enviado = st.form_submit_button("Cadastrar", type="primary")

        if enviado:
            nome_limpo = nome.strip()
            ip_limpo = ip.strip()
            so_limpo = sistema_operacional.strip()

            if not nome_limpo or not ip_limpo or not so_limpo:
                st.error(
                    "Por favor, preencha todos os campos obrigatórios antes de cadastrar."
                )
            else:
                sucesso, mensagem = inserir_computador(
                    nome_limpo, ip_limpo, so_limpo, status
                )
                if sucesso:
                    st.session_state["mensagem_sucesso"] = mensagem
                    st.rerun()
                else:
                    st.error(mensagem)

    with aba_editar:
        if not todos_computadores:
            st.info("Não há computadores cadastrados para editar.")
        else:
            pc_para_editar = st.selectbox(
                "Selecione o computador para editar",
                options=todos_computadores,
                format_func=lambda pc: f"{pc['Nome']} ({pc['IP']})",
                key="select_editar_computador",
            )

            # Usar o ID no nome do formulário garante que os campos atualizem ao trocar de computador
            with st.form(f"form_editar_computador_{pc_para_editar['id']}"):
                novo_nome = st.text_input(
                    "Nome do computador",
                    value=pc_para_editar["Nome"],
                )
                novo_ip = st.text_input(
                    "Endereço IP",
                    value=pc_para_editar["IP"],
                )
                novo_so = st.text_input(
                    "Sistema operacional",
                    value=pc_para_editar["Sistema operacional"],
                )
                indice_status = 0 if pc_para_editar["Status"] == "Online" else 1
                novo_status = st.selectbox(
                    "Status",
                    ["Online", "Offline"],
                    index=indice_status,
                )

                salvar_edicao = st.form_submit_button(
                    "Salvar alterações", type="primary"
                )

            if salvar_edicao:
                novo_nome_limpo = novo_nome.strip()
                novo_ip_limpo = novo_ip.strip()
                novo_so_limpo = novo_so.strip()

                if not novo_nome_limpo or not novo_ip_limpo or not novo_so_limpo:
                    st.error(
                        "Por favor, preencha todos os campos obrigatórios antes de salvar."
                    )
                else:
                    sucesso, mensagem = atualizar_computador(
                        pc_para_editar["id"],
                        novo_nome_limpo,
                        novo_ip_limpo,
                        novo_so_limpo,
                        novo_status,
                    )
                    if sucesso:
                        st.session_state["mensagem_sucesso"] = mensagem
                        st.rerun()
                    else:
                        st.error(mensagem)

    with aba_excluir:
        if not todos_computadores:
            st.info("Não há computadores cadastrados para excluir.")
        else:
            pc_para_excluir = st.selectbox(
                "Selecione o computador para excluir",
                options=todos_computadores,
                format_func=lambda pc: f"{pc['Nome']} ({pc['IP']})",
                key="select_excluir_computador",
            )

            st.warning(
                f"Atenção: você selecionou **{pc_para_excluir['Nome']}** "
                f"(IP `{pc_para_excluir['IP']}`). Esta ação remove o equipamento do banco "
                f"e preserva os alertas vinculados no histórico."
            )

            # A chave com ID desmarca automaticamente a confirmação ao trocar de computador
            confirmar_exclusao = st.checkbox(
                f"Confirmo que desejo excluir '{pc_para_excluir['Nome']}'",
                key=f"confirmar_exclusao_{pc_para_excluir['id']}",
            )

            if st.button(
                "Excluir computador",
                type="primary",
                disabled=not confirmar_exclusao,
            ):
                sucesso, mensagem = excluir_computador(pc_para_excluir["id"])
                if sucesso:
                    st.session_state["mensagem_sucesso"] = (
                        f"Computador '{pc_para_excluir['Nome']}' excluído com sucesso!"
                    )
                    st.rerun()
                else:
                    st.error(mensagem)


# ============================================================
# PÁGINA 3 — CENTRAL DE ALERTAS
# ============================================================
def pagina_central_alertas():
    st.title("🚨 Central de Alertas")
    st.caption(
        "Registre, pesquise, classifique e acompanhe o ciclo de vida dos alertas da infraestrutura."
    )
    exibir_mensagem_sucesso()

    todos_computadores = listar_computadores()
    todos_alertas = listar_alertas()
    indicadores_alertas = obter_indicadores_alertas()

    # Quatro indicadores calculados diretamente do SQLite
    col_a1, col_a2, col_a3, col_a4 = st.columns(4)
    col_a1.metric("Total de alertas", indicadores_alertas["total"])
    col_a2.metric("Alertas abertos", indicadores_alertas["abertos"])
    col_a3.metric("Alertas em análise", indicadores_alertas["em_analise"])
    col_a4.metric(
        "Alertas críticos não resolvidos",
        indicadores_alertas["criticos_nao_resolvidos"],
    )

    st.divider()

    # Pesquisa e filtros combinados
    st.subheader("Consultar alertas")

    filtros_salvos = st.session_state["filtros_alertas_ativos"]
    opcoes_categoria = ["Todas"] + CATEGORIAS_ALERTA
    opcoes_severidade = ["Todas"] + SEVERIDADES_ALERTA
    opcoes_status = ["Todos"] + STATUS_ALERTA

    col_pesq_alerta, col_cat, col_sev, col_stat = st.columns([2, 1, 1, 1])
    busca_alerta = col_pesq_alerta.text_input(
        "Pesquisar por título ou computador",
        value=filtros_salvos["termo_busca"],
        placeholder="Ex: disco cheio ou SRV-BACKUP",
        key="busca_alerta",
    )
    filtro_categoria = col_cat.selectbox(
        "Categoria",
        opcoes_categoria,
        index=opcoes_categoria.index(filtros_salvos["categoria"]),
        key="filtro_categoria_alerta",
    )
    filtro_severidade = col_sev.selectbox(
        "Severidade",
        opcoes_severidade,
        index=opcoes_severidade.index(filtros_salvos["severidade"]),
        key="filtro_severidade_alerta",
    )
    filtro_status_alerta = col_stat.selectbox(
        "Status",
        opcoes_status,
        index=opcoes_status.index(filtros_salvos["status"]),
        key="filtro_status_alerta",
    )

    # Mantém os filtros sincronizados para exportação também na página Relatórios
    st.session_state["filtros_alertas_ativos"] = {
        "termo_busca": busca_alerta,
        "categoria": filtro_categoria,
        "severidade": filtro_severidade,
        "status": filtro_status_alerta,
    }

    alertas_filtrados = listar_alertas(
        termo_busca=busca_alerta,
        categoria_filtro=filtro_categoria,
        severidade_filtro=filtro_severidade,
        status_filtro=filtro_status_alerta,
    )

    if alertas_filtrados:
        tabela_alertas = formatar_tabela_alertas(alertas_filtrados)
        st.dataframe(tabela_alertas, hide_index=True)
        st.download_button(
            label="Exportar alertas filtrados (CSV)",
            data=gerar_csv_utf8(tabela_alertas, COLUNAS_EXPORTACAO_ALERTAS),
            file_name="alertas_filtrados.csv",
            mime="text/csv; charset=utf-8",
            key="download_alertas_filtrados_central",
        )
    else:
        st.info("Nenhum alerta encontrado com os filtros aplicados.")

    st.divider()

    # Abas para cadastro, alteração de status e histórico completo
    aba_cad_alerta, aba_ger_alerta, aba_hist_alerta = st.tabs(
        ["Cadastrar alerta", "Alterar status", "Histórico de alertas"]
    )

    with aba_cad_alerta:
        if not todos_computadores:
            st.info(
                "É necessário cadastrar um computador primeiro antes de registrar um alerta."
            )
        else:
            with st.form("form_cadastro_alerta"):
                pc_alerta = st.selectbox(
                    "Computador",
                    options=todos_computadores,
                    format_func=lambda pc: f"{pc['Nome']} ({pc['IP']})",
                )
                titulo_alerta = st.text_input(
                    "Título do alerta",
                    placeholder="Ex: Uso elevado de armazenamento",
                )
                descricao_alerta = st.text_area(
                    "Descrição",
                    placeholder="Descreva o evento observado no equipamento...",
                )
                categoria_alerta = st.selectbox("Categoria", CATEGORIAS_ALERTA)
                severidade_alerta = st.selectbox("Severidade", SEVERIDADES_ALERTA)

                enviar_alerta = st.form_submit_button(
                    "Cadastrar alerta", type="primary"
                )

            if enviar_alerta:
                sucesso, mensagem = cadastrar_alerta(
                    pc_alerta["id"],
                    titulo_alerta,
                    descricao_alerta,
                    categoria_alerta,
                    severidade_alerta,
                )
                if sucesso:
                    st.session_state["mensagem_sucesso"] = mensagem
                    st.rerun()
                else:
                    st.error(mensagem)

    with aba_ger_alerta:
        if not todos_alertas:
            st.info("Não há alertas cadastrados para gerenciar.")
        else:
            alerta_selecionado = st.selectbox(
                "Selecione um alerta para alterar o status",
                options=todos_alertas,
                format_func=lambda a: (
                    f"#{a['id']} — {a['Título do alerta']} "
                    f"({a['Nome do computador']}) [{a['Status']}]"
                ),
                key="select_gerenciar_alerta",
            )

            st.caption(
                f"**Computador:** {alerta_selecionado['Nome do computador']} | "
                f"**Categoria:** {alerta_selecionado['Categoria']} | "
                f"**Severidade:** {alerta_selecionado['Severidade']} | "
                f"**Criado em:** {alerta_selecionado['Data de criação']}"
            )
            st.write(f"**Descrição:** {alerta_selecionado['Descrição']}")

            with st.form(f"form_status_alerta_{alerta_selecionado['id']}"):
                indice_status_alerta = STATUS_ALERTA.index(alerta_selecionado["Status"])
                novo_status_alerta = st.selectbox(
                    "Novo status",
                    STATUS_ALERTA,
                    index=indice_status_alerta,
                )
                salvar_status = st.form_submit_button("Salvar status", type="primary")

            if salvar_status:
                sucesso, mensagem = atualizar_status_alerta(
                    alerta_selecionado["id"],
                    novo_status_alerta,
                )
                if sucesso:
                    st.session_state["mensagem_sucesso"] = mensagem
                    st.rerun()
                else:
                    st.error(mensagem)

    with aba_hist_alerta:
        if not todos_alertas:
            st.info("Ainda não há registros no histórico de alertas.")
        else:
            historico_tabela = [
                {
                    "Título do alerta": alerta["Título do alerta"],
                    "Nome do computador": alerta["Nome do computador"],
                    "Categoria": alerta["Categoria"],
                    "Severidade": alerta["Severidade"],
                    "Status": alerta["Status"],
                    "Data de criação": alerta["Data de criação"],
                    "Data de atualização": alerta["Data de atualização"],
                }
                for alerta in todos_alertas
            ]
            st.dataframe(historico_tabela, hide_index=True)


# ============================================================
# PÁGINA 4 — MONITORAMENTO
# ============================================================
def pagina_monitoramento():
    st.title("🩺 Monitoramento Simulado")
    st.caption(
        "Simula uso de CPU (alerta acima de 85%) e armazenamento (alerta acima de 90%), "
        "além de verificar computadores Offline, gerando alertas automaticamente sem duplicidade."
    )
    exibir_mensagem_sucesso()

    todos_computadores = listar_computadores()

    # Execução sob demanda — nunca roda automaticamente ao abrir ou recarregar a página
    if st.button("Executar verificação", type="primary"):
        if not todos_computadores:
            st.info(
                "É necessário cadastrar ao menos um computador antes de executar a verificação."
            )
        else:
            resultado_monitoramento = executar_verificacao()
            st.session_state["ultimo_monitoramento"] = resultado_monitoramento
            st.session_state["mensagem_sucesso"] = (
                f"Verificação concluída: {resultado_monitoramento['computadores_verificados']} "
                f"computadores verificados, {resultado_monitoramento['condicoes_identificadas']} "
                f"condições identificadas e {resultado_monitoramento['novos_alertas']} "
                f"novos alertas gerados."
            )
            st.rerun()

    st.divider()

    ultimo_monitoramento = st.session_state["ultimo_monitoramento"]
    if ultimo_monitoramento is not None:
        if ultimo_monitoramento.get("data_execucao"):
            st.caption(
                f"Última verificação executada em: **{ultimo_monitoramento['data_execucao']}**"
            )

        col_m1, col_m2, col_m3 = st.columns(3)
        col_m1.metric(
            "Computadores verificados",
            ultimo_monitoramento["computadores_verificados"],
        )
        col_m2.metric(
            "Condições identificadas",
            ultimo_monitoramento["condicoes_identificadas"],
        )
        col_m3.metric(
            "Novos alertas gerados",
            ultimo_monitoramento["novos_alertas"],
        )

        st.subheader("Resultados da verificação")
        if ultimo_monitoramento["resultados"]:
            st.dataframe(ultimo_monitoramento["resultados"], hide_index=True)

        st.divider()

        st.subheader("Alertas gerados nesta verificação")
        alertas_gerados = ultimo_monitoramento.get("alertas_gerados", [])
        if alertas_gerados:
            st.dataframe(alertas_gerados, hide_index=True)
        else:
            st.info(
                "Nenhum novo alerta foi gerado nesta execução (todos os equipamentos estão normais "
                "ou as condições identificadas já possuíam alertas ativos)."
            )
    else:
        st.info(
            "Clique em **Executar verificação** para realizar o monitoramento simulado "
            "dos computadores cadastrados."
        )


# ============================================================
# PÁGINA 5 — RELATÓRIOS
# ============================================================
def pagina_relatorios():
    st.title("📈 Relatórios")
    st.caption(
        "Analise indicadores por período, visualize gráficos, consulte o histórico de monitoramento e exporte dados em CSV."
    )
    exibir_mensagem_sucesso()

    periodo_escolhido = st.radio(
        "Filtrar por período",
        options=list(PERIODOS_RELATORIO.keys()),
        index=2,
        horizontal=True,
        key="filtro_periodo_relatorios",
    )
    dias_periodo = PERIODOS_RELATORIO[periodo_escolhido]
    st.caption(f"Período selecionado: **{periodo_escolhido}**")

    # Indicadores de alertas filtrados pelo período selecionado
    resumo_relatorio = obter_resumo_alertas_periodo(dias=dias_periodo)
    col_r1, col_r2, col_r3, col_r4 = st.columns(4)
    col_r1.metric("Total de alertas", resumo_relatorio["total"])
    col_r2.metric("Alertas abertos", resumo_relatorio["abertos"])
    col_r3.metric("Alertas em análise", resumo_relatorio["em_analise"])
    col_r4.metric("Alertas resolvidos", resumo_relatorio["resolvidos"])

    st.divider()

    # Gráficos construídos com os dados reais do SQLite
    st.subheader("Gráficos de alertas")
    if resumo_relatorio["total"] == 0:
        st.info("Não há alertas registrados no período selecionado para exibir gráficos.")
    else:
        dados_categoria = contar_alertas_por_categoria(dias=dias_periodo)
        dados_severidade = contar_alertas_por_severidade(dias=dias_periodo)
        dados_status = contar_alertas_por_status(dias=dias_periodo)
        dados_tempo = obter_alertas_por_dia(dias=dias_periodo)

        col_g1, col_g2 = st.columns(2)
        with col_g1:
            st.caption("Alertas por categoria")
            st.bar_chart(dados_categoria, x="Categoria", y="Quantidade")
        with col_g2:
            st.caption("Alertas por severidade")
            st.bar_chart(dados_severidade, x="Severidade", y="Quantidade")

        col_g3, col_g4 = st.columns(2)
        with col_g3:
            st.caption("Alertas por status")
            st.bar_chart(dados_status, x="Status", y="Quantidade")
        with col_g4:
            st.caption("Histórico de alertas ao longo do tempo")
            if len(dados_tempo) >= 2:
                st.line_chart(dados_tempo, x="Data", y="Alertas")
            else:
                st.info(
                    "São necessários alertas em pelo menos 2 datas diferentes no período "
                    "para exibir a evolução ao longo do tempo."
                )

    st.divider()

    # Tabela de relatório de alertas filtrada pelo período selecionado
    st.subheader("Relatório de alertas")
    alertas_periodo = listar_alertas(dias=dias_periodo)
    if alertas_periodo:
        tabela_relatorio_alertas = formatar_tabela_alertas(alertas_periodo)
        st.dataframe(tabela_relatorio_alertas, hide_index=True)
    else:
        tabela_relatorio_alertas = []
        st.info("Nenhum alerta registrado no período selecionado.")

    st.divider()

    # Tabela visual do histórico persistente de execuções de monitoramento
    st.subheader("Histórico de monitoramento")
    historico_monitoramento = listar_historico_monitoramento(dias=dias_periodo)
    if historico_monitoramento:
        tabela_historico_mon = [
            {
                "Data e horário": item["Data e horário"],
                "Computadores verificados": item["Computadores verificados"],
                "Condições identificadas": item["Condições identificadas"],
                "Novos alertas gerados": item["Novos alertas gerados"],
            }
            for item in historico_monitoramento
        ]
        st.dataframe(tabela_historico_mon, hide_index=True)
    else:
        tabela_historico_mon = []
        st.info("Nenhuma execução de monitoramento registrada no período selecionado.")

    st.divider()

    # Exportação dos três tipos de CSV (UTF-8 com BOM e delimitador ';' para Excel em português)
    st.subheader("Exportação CSV")

    filtros_ativos = st.session_state["filtros_alertas_ativos"]
    alertas_filtrados_ativos = listar_alertas(
        termo_busca=filtros_ativos["termo_busca"],
        categoria_filtro=filtros_ativos["categoria"],
        severidade_filtro=filtros_ativos["severidade"],
        status_filtro=filtros_ativos["status"],
    )
    tabela_alertas_filtrados = formatar_tabela_alertas(alertas_filtrados_ativos)

    col_exp1, col_exp2, col_exp3 = st.columns(3)

    with col_exp1:
        st.download_button(
            label="Exportar relatório de alertas (CSV)",
            data=gerar_csv_utf8(tabela_relatorio_alertas, COLUNAS_EXPORTACAO_ALERTAS),
            file_name="relatorio_alertas.csv",
            mime="text/csv; charset=utf-8",
            disabled=not tabela_relatorio_alertas,
            key="download_relatorio_alertas",
        )

    with col_exp2:
        st.download_button(
            label="Exportar histórico de monitoramento (CSV)",
            data=gerar_csv_utf8(tabela_historico_mon, COLUNAS_EXPORTACAO_HISTORICO),
            file_name="historico_monitoramento.csv",
            mime="text/csv; charset=utf-8",
            disabled=not tabela_historico_mon,
            key="download_historico_monitoramento",
        )

    with col_exp3:
        st.download_button(
            label="Exportar alertas filtrados (CSV)",
            data=gerar_csv_utf8(tabela_alertas_filtrados, COLUNAS_EXPORTACAO_ALERTAS),
            file_name="alertas_filtrados.csv",
            mime="text/csv; charset=utf-8",
            disabled=not tabela_alertas_filtrados,
            key="download_alertas_filtrados_relatorios",
        )

    st.caption(
        "Os arquivos CSV usam ponto e vírgula (`;`) e codificação UTF-8 com BOM para abrir em colunas no Excel. "
        f"Alertas filtrados utilizam os filtros da Central de Alertas "
        f"(busca: '{filtros_ativos['termo_busca'] or 'nenhuma'}', "
        f"categoria: {filtros_ativos['categoria']}, "
        f"severidade: {filtros_ativos['severidade']}, "
        f"status: {filtros_ativos['status']})."
    )


# ============================================================
# NAVEGAÇÃO LATERAL (SIDEBAR)
# ============================================================
with st.sidebar:
    st.markdown("## 🛡️ InfraGuard")
    st.caption("Monitoramento de Infraestrutura e Segurança de TI")

paginas = [
    st.Page(
        pagina_dashboard,
        title="Dashboard",
        icon="📊",
        url_path="dashboard",
        default=True,
    ),
    st.Page(
        pagina_computadores,
        title="Computadores",
        icon="💻",
        url_path="computadores",
    ),
    st.Page(
        pagina_central_alertas,
        title="Central de Alertas",
        icon="🚨",
        url_path="alertas",
    ),
    st.Page(
        pagina_monitoramento,
        title="Monitoramento",
        icon="🩺",
        url_path="monitoramento",
    ),
    st.Page(
        pagina_relatorios,
        title="Relatórios",
        icon="📈",
        url_path="relatorios",
    ),
]

pagina_atual = st.navigation(paginas, position="sidebar")

with st.sidebar:
    st.divider()
    pcs_sidebar = listar_computadores()
    online_sidebar, _ = contar_status_computadores(pcs_sidebar)
    ind_sidebar = obter_indicadores_alertas()
    ativos_sidebar = ind_sidebar["abertos"] + ind_sidebar["em_analise"]
    st.caption(
        f"**Resumo rápido**\n\n"
        f"💻 {len(pcs_sidebar)} computadores ({online_sidebar} online)\n\n"
        f"🚨 {ativos_sidebar} alertas ativos"
    )
    st.divider()
    st.caption("InfraGuard v1.0 • SQLite local")

pagina_atual.run()
