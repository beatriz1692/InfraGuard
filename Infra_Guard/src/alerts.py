import sqlite3
from datetime import datetime, timedelta

from src.database import obter_conexao

# Opções padronizadas da Central de Alertas
CATEGORIAS_ALERTA = [
    "Disponibilidade",
    "Desempenho",
    "Armazenamento",
    "Segurança",
    "Sistema operacional",
]

SEVERIDADES_ALERTA = [
    "Baixa",
    "Média",
    "Alta",
    "Crítica",
]

STATUS_ALERTA = [
    "Aberto",
    "Em análise",
    "Resolvido",
]


def _agora_formatado():
    """Retorna a data e hora atual no formato YYYY-MM-DD HH:MM:SS (facilita ordenação)."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def existe_alerta_ativo(computador_id, categoria, titulo):
    """Verifica se já existe um alerta 'Aberto' ou 'Em análise' para o mesmo computador e condição."""
    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()
        cursor.execute(
            """
            SELECT 1
            FROM alertas
            WHERE computador_id = ?
              AND categoria = ?
              AND titulo = ?
              AND status IN ('Aberto', 'Em análise')
            LIMIT 1
            """,
            (computador_id, categoria, titulo),
        )
        return cursor.fetchone() is not None
    except sqlite3.Error:
        return False
    finally:
        conexao.close()


def cadastrar_alerta(computador_id, titulo, descricao, categoria, severidade):
    """Cadastra um novo alerta vinculado a um computador existente. Retorna (sucesso, mensagem)."""
    if computador_id is None:
        return False, "Selecione um computador para associar ao alerta."

    titulo_limpo = titulo.strip()
    descricao_limpa = descricao.strip()

    if not titulo_limpo or not descricao_limpa:
        return False, "Preencha todos os campos obrigatórios (título e descrição)."

    if categoria not in CATEGORIAS_ALERTA:
        return False, "Categoria de alerta inválida."

    if severidade not in SEVERIDADES_ALERTA:
        return False, "Severidade de alerta inválida."

    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()

        # Busca o nome do computador no momento da criação para preservar no histórico
        cursor.execute(
            "SELECT nome FROM computadores WHERE id = ?",
            (computador_id,),
        )
        computador = cursor.fetchone()
        if computador is None:
            return False, "O computador selecionado não foi encontrado no banco."

        nome_computador = computador["nome"]
        agora = _agora_formatado()

        cursor.execute(
            """
            INSERT INTO alertas (
                computador_id,
                nome_computador,
                titulo,
                descricao,
                categoria,
                severidade,
                status,
                data_criacao,
                data_atualizacao
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                computador_id,
                nome_computador,
                titulo_limpo,
                descricao_limpa,
                categoria,
                severidade,
                "Aberto",
                agora,
                agora,
            ),
        )
        conexao.commit()
        return True, f"Alerta '{titulo_limpo}' cadastrado com sucesso!"
    except sqlite3.Error as erro:
        return False, f"Erro ao cadastrar alerta no banco de dados: {erro}"
    finally:
        conexao.close()


def listar_alertas(
    termo_busca="",
    categoria_filtro="Todas",
    severidade_filtro="Todas",
    status_filtro="Todos",
    dias=None,
):
    """Consulta alertas com filtros combinados, pesquisa por título/computador e período opcional."""
    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()

        condicoes = []
        parametros = []

        termo_limpo = termo_busca.strip()
        if termo_limpo:
            # Pesquisa tanto no título quanto no nome salvo no alerta ou nome atual do PC
            condicoes.append(
                "(a.titulo LIKE ? OR a.nome_computador LIKE ? OR COALESCE(c.nome, '') LIKE ?)"
            )
            padrao = f"%{termo_limpo}%"
            parametros.extend([padrao, padrao, padrao])

        if categoria_filtro in CATEGORIAS_ALERTA:
            condicoes.append("a.categoria = ?")
            parametros.append(categoria_filtro)

        if severidade_filtro in SEVERIDADES_ALERTA:
            condicoes.append("a.severidade = ?")
            parametros.append(severidade_filtro)

        if status_filtro in STATUS_ALERTA:
            condicoes.append("a.status = ?")
            parametros.append(status_filtro)

        if dias is not None:
            data_limite = (datetime.now() - timedelta(days=dias)).strftime(
                "%Y-%m-%d %H:%M:%S"
            )
            condicoes.append("a.data_criacao >= ?")
            parametros.append(data_limite)

        consulta = """
            SELECT
                a.id,
                a.computador_id,
                a.nome_computador,
                c.nome AS nome_atual_computador,
                a.titulo,
                a.descricao,
                a.categoria,
                a.severidade,
                a.status,
                a.data_criacao,
                a.data_atualizacao
            FROM alertas a
            LEFT JOIN computadores c ON a.computador_id = c.id
        """
        if condicoes:
            consulta += " WHERE " + " AND ".join(condicoes)
        consulta += " ORDER BY a.data_criacao DESC, a.id DESC"

        cursor.execute(consulta, parametros)
        linhas = cursor.fetchall()
    except sqlite3.Error:
        return []
    finally:
        conexao.close()

    alertas = []
    for linha in linhas:
        # Se o computador foi excluído, computador_id fica NULL e mostramos o nome preservado
        if linha["computador_id"] is None:
            nome_exibicao = f"{linha['nome_computador']} (excluído)"
        else:
            nome_exibicao = linha["nome_atual_computador"] or linha["nome_computador"]

        alertas.append(
            {
                "id": linha["id"],
                "computador_id": linha["computador_id"],
                "Título do alerta": linha["titulo"],
                "Nome do computador": nome_exibicao,
                "Descrição": linha["descricao"],
                "Categoria": linha["categoria"],
                "Severidade": linha["severidade"],
                "Status": linha["status"],
                "Data de criação": linha["data_criacao"],
                "Data de atualização": linha["data_atualizacao"],
            }
        )
    return alertas


def atualizar_status_alerta(alerta_id, novo_status):
    """Atualiza o status e a data de atualização de um alerta. Retorna (sucesso, mensagem)."""
    if novo_status not in STATUS_ALERTA:
        return False, "Status de alerta inválido."

    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()
        agora = _agora_formatado()

        cursor.execute(
            """
            UPDATE alertas
            SET status = ?, data_atualizacao = ?
            WHERE id = ?
            """,
            (novo_status, agora, alerta_id),
        )
        conexao.commit()

        if cursor.rowcount == 0:
            return False, "Alerta não encontrado para atualização."
        return True, f"Status do alerta atualizado para '{novo_status}'!"
    except sqlite3.Error as erro:
        return False, f"Erro ao atualizar status do alerta: {erro}"
    finally:
        conexao.close()


def obter_indicadores_alertas():
    """Calcula os quatro indicadores da Central de Alertas diretamente no SQLite."""
    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()
        cursor.execute(
            """
            SELECT
                COUNT(*) AS total,
                COALESCE(SUM(CASE WHEN status = 'Aberto' THEN 1 ELSE 0 END), 0) AS abertos,
                COALESCE(SUM(CASE WHEN status = 'Em análise' THEN 1 ELSE 0 END), 0) AS em_analise,
                COALESCE(
                    SUM(CASE WHEN severidade = 'Crítica' AND status != 'Resolvido' THEN 1 ELSE 0 END),
                    0
                ) AS criticos_nao_resolvidos
            FROM alertas
            """
        )
        linha = cursor.fetchone()
        return {
            "total": linha["total"],
            "abertos": linha["abertos"],
            "em_analise": linha["em_analise"],
            "criticos_nao_resolvidos": linha["criticos_nao_resolvidos"],
        }
    except sqlite3.Error:
        return {
            "total": 0,
            "abertos": 0,
            "em_analise": 0,
            "criticos_nao_resolvidos": 0,
        }
    finally:
        conexao.close()
