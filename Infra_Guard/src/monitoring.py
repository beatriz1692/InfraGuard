import random
import sqlite3
from datetime import datetime, timedelta

from src.alerts import cadastrar_alerta, existe_alerta_ativo
from src.database import listar_computadores, obter_conexao

# Limites configurados para geração automática de alertas
LIMITE_ARMAZENAMENTO = 90
LIMITE_CPU = 85

# Títulos padronizados usados para identificar cada condição monitorada
TITULO_DISPONIBILIDADE = "Computador offline"
TITULO_ARMAZENAMENTO = "Uso elevado de armazenamento"
TITULO_DESEMPENHO = "Uso elevado de CPU"


def simular_metricas():
    """Gera valores simulados de CPU e armazenamento entre 10% e 100%."""
    return {
        "cpu": random.randint(10, 100),
        "armazenamento": random.randint(10, 100),
    }


def avaliar_computador(computador, uso_cpu, uso_armazenamento):
    """Avalia disponibilidade, armazenamento e desempenho e retorna as condições identificadas."""
    condicoes = []

    # A. Disponibilidade: status Offline -> Disponibilidade / Alta
    if computador["Status"] == "Offline":
        condicoes.append(
            {
                "titulo": TITULO_DISPONIBILIDADE,
                "descricao": (
                    f"Verificação simulada identificou que o computador "
                    f"{computador['Nome']} ({computador['IP']}) está offline."
                ),
                "categoria": "Disponibilidade",
                "severidade": "Alta",
                "resumo": "Offline",
            }
        )

    # B. Armazenamento: acima de 90% -> Armazenamento / Alta
    if uso_armazenamento > LIMITE_ARMAZENAMENTO:
        condicoes.append(
            {
                "titulo": TITULO_ARMAZENAMENTO,
                "descricao": (
                    f"Verificação simulada identificou uso de armazenamento em "
                    f"{uso_armazenamento}% (acima do limite de {LIMITE_ARMAZENAMENTO}%)."
                ),
                "categoria": "Armazenamento",
                "severidade": "Alta",
                "resumo": f"Armazenamento {uso_armazenamento}%",
            }
        )

    # C. Desempenho: acima de 85% -> Desempenho / Média
    if uso_cpu > LIMITE_CPU:
        condicoes.append(
            {
                "titulo": TITULO_DESEMPENHO,
                "descricao": (
                    f"Verificação simulada identificou uso de CPU em "
                    f"{uso_cpu}% (acima do limite de {LIMITE_CPU}%)."
                ),
                "categoria": "Desempenho",
                "severidade": "Média",
                "resumo": f"CPU {uso_cpu}%",
            }
        )

    return condicoes


def registrar_historico_monitoramento(
    computadores_verificados,
    condicoes_identificadas,
    alertas_gerados,
    data_execucao=None,
):
    """Salva uma execução do monitoramento simulado na tabela historico_monitoramento."""
    data_registro = data_execucao or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()
        cursor.execute(
            """
            INSERT INTO historico_monitoramento (
                data_execucao,
                computadores_verificados,
                condicoes_identificadas,
                alertas_gerados
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                data_registro,
                computadores_verificados,
                condicoes_identificadas,
                alertas_gerados,
            ),
        )
        conexao.commit()
        return cursor.lastrowid, data_registro
    except sqlite3.Error:
        return None, data_registro
    finally:
        conexao.close()


def listar_historico_monitoramento(dias=None):
    """Retorna o histórico de execuções de monitoramento (mais recentes primeiro)."""
    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()
        parametros = []
        consulta = """
            SELECT
                id,
                data_execucao,
                computadores_verificados,
                condicoes_identificadas,
                alertas_gerados
            FROM historico_monitoramento
        """
        if dias is not None:
            data_limite = (datetime.now() - timedelta(days=dias)).strftime(
                "%Y-%m-%d %H:%M:%S"
            )
            consulta += " WHERE data_execucao >= ?"
            parametros.append(data_limite)

        consulta += " ORDER BY data_execucao DESC, id DESC"
        cursor.execute(consulta, parametros)
        linhas = cursor.fetchall()
    except sqlite3.Error:
        return []
    finally:
        conexao.close()

    historico = []
    for linha in linhas:
        historico.append(
            {
                "id": linha["id"],
                "Data e horário": linha["data_execucao"],
                "Computadores verificados": linha["computadores_verificados"],
                "Condições identificadas": linha["condicoes_identificadas"],
                "Novos alertas gerados": linha["alertas_gerados"],
            }
        )
    return historico


def executar_verificacao(metricas_por_computador=None):
    """
    Executa a verificação simulada em todos os computadores cadastrados
    e registra a execução no histórico persistente do SQLite.

    O parâmetro opcional `metricas_por_computador` permite injetar métricas
    específicas em testes automatizados no formato `{computador_id: {"cpu": int, "armazenamento": int}}`.
    """
    computadores = listar_computadores()
    resultados = []
    alertas_gerados = []
    condicoes_identificadas = 0
    novos_alertas = 0

    for pc in computadores:
        if metricas_por_computador and pc["id"] in metricas_por_computador:
            metricas = metricas_por_computador[pc["id"]]
        else:
            metricas = simular_metricas()

        uso_cpu = metricas["cpu"]
        uso_armazenamento = metricas["armazenamento"]

        condicoes = avaliar_computador(pc, uso_cpu, uso_armazenamento)
        condicoes_identificadas += len(condicoes)

        detalhes_resultado = []
        for condicao in condicoes:
            ja_ativo = existe_alerta_ativo(
                pc["id"],
                condicao["categoria"],
                condicao["titulo"],
            )
            if ja_ativo:
                detalhes_resultado.append(f"{condicao['resumo']} (alerta já ativo)")
            else:
                sucesso, _ = cadastrar_alerta(
                    pc["id"],
                    condicao["titulo"],
                    condicao["descricao"],
                    condicao["categoria"],
                    condicao["severidade"],
                )
                if sucesso:
                    novos_alertas += 1
                    detalhes_resultado.append(f"{condicao['resumo']} (novo alerta)")
                    alertas_gerados.append(
                        {
                            "Nome do computador": pc["Nome"],
                            "Título do alerta": condicao["titulo"],
                            "Categoria": condicao["categoria"],
                            "Severidade": condicao["severidade"],
                            "Status": "Aberto",
                            "Descrição": condicao["descricao"],
                        }
                    )
                else:
                    detalhes_resultado.append(
                        f"{condicao['resumo']} (erro ao registrar alerta)"
                    )

        resultado_texto = (
            "; ".join(detalhes_resultado) if detalhes_resultado else "Normal"
        )

        resultados.append(
            {
                "Nome do computador": pc["Nome"],
                "Status de disponibilidade": pc["Status"],
                "Uso simulado de CPU": f"{uso_cpu}%",
                "Uso simulado de armazenamento": f"{uso_armazenamento}%",
                "Resultado da verificação": resultado_texto,
            }
        )

    historico_id, data_execucao = registrar_historico_monitoramento(
        len(computadores),
        condicoes_identificadas,
        novos_alertas,
    )

    return {
        "historico_id": historico_id,
        "data_execucao": data_execucao,
        "computadores_verificados": len(computadores),
        "condicoes_identificadas": condicoes_identificadas,
        "novos_alertas": novos_alertas,
        "resultados": resultados,
        "alertas_gerados": alertas_gerados,
    }
