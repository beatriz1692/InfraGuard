import csv
import io
import sqlite3
from datetime import datetime, timedelta

from src.alerts import (
    CATEGORIAS_ALERTA,
    SEVERIDADES_ALERTA,
    STATUS_ALERTA,
)
from src.database import obter_conexao

# Períodos disponíveis nos filtros de relatórios
PERIODOS_RELATORIO = {
    "Últimos 7 dias": 7,
    "Últimos 30 dias": 30,
    "Todo o período": None,
}

# Colunas padronizadas para exportação CSV
COLUNAS_EXPORTACAO_ALERTAS = [
    "Título do alerta",
    "Nome do computador",
    "Categoria",
    "Severidade",
    "Status",
    "Descrição",
    "Data de criação",
    "Data de atualização",
]

COLUNAS_EXPORTACAO_HISTORICO = [
    "Data e horário",
    "Computadores verificados",
    "Condições identificadas",
    "Novos alertas gerados",
]

# Mapa seguro de colunas permitidas para agrupamento (evita interpolação arbitrária no SQL)
_COLUNAS_AGRUPAMENTO = {
    "categoria": ("Categoria", CATEGORIAS_ALERTA),
    "severidade": ("Severidade", SEVERIDADES_ALERTA),
    "status": ("Status", STATUS_ALERTA),
}


def _calcular_data_limite(dias):
    """Calcula o carimbo de data/hora inicial para um período em dias."""
    if dias is None:
        return None
    return (datetime.now() - timedelta(days=dias)).strftime("%Y-%m-%d %H:%M:%S")


def obter_resumo_alertas_periodo(dias=None):
    """Retorna total, abertos, em análise e resolvidos para o período escolhido."""
    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()
        data_limite = _calcular_data_limite(dias)
        parametros = []

        consulta = """
            SELECT
                COUNT(*) AS total,
                COALESCE(SUM(CASE WHEN status = 'Aberto' THEN 1 ELSE 0 END), 0) AS abertos,
                COALESCE(SUM(CASE WHEN status = 'Em análise' THEN 1 ELSE 0 END), 0) AS em_analise,
                COALESCE(SUM(CASE WHEN status = 'Resolvido' THEN 1 ELSE 0 END), 0) AS resolvidos
            FROM alertas
        """
        if data_limite is not None:
            consulta += " WHERE data_criacao >= ?"
            parametros.append(data_limite)

        cursor.execute(consulta, parametros)
        linha = cursor.fetchone()
        return {
            "total": linha["total"],
            "abertos": linha["abertos"],
            "em_analise": linha["em_analise"],
            "resolvidos": linha["resolvidos"],
        }
    except sqlite3.Error:
        return {
            "total": 0,
            "abertos": 0,
            "em_analise": 0,
            "resolvidos": 0,
        }
    finally:
        conexao.close()


def _contar_por_coluna(nome_coluna, dias=None):
    """Agrupa alertas por categoria, severidade ou status respeitando o período."""
    if nome_coluna not in _COLUNAS_AGRUPAMENTO:
        return []

    rotulo_coluna, opcoes_padrao = _COLUNAS_AGRUPAMENTO[nome_coluna]
    contagens = {opcao: 0 for opcao in opcoes_padrao}

    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()
        data_limite = _calcular_data_limite(dias)
        parametros = []

        consulta = f"SELECT {nome_coluna} AS item, COUNT(*) AS quantidade FROM alertas"
        if data_limite is not None:
            consulta += " WHERE data_criacao >= ?"
            parametros.append(data_limite)
        consulta += f" GROUP BY {nome_coluna}"

        cursor.execute(consulta, parametros)
        for linha in cursor.fetchall():
            contagens[linha["item"]] = linha["quantidade"]
    except sqlite3.Error:
        pass
    finally:
        conexao.close()

    return [
        {rotulo_coluna: item, "Quantidade": quantidade}
        for item, quantidade in contagens.items()
    ]


def contar_alertas_por_categoria(dias=None):
    """Retorna a contagem de alertas por categoria para o período."""
    return _contar_por_coluna("categoria", dias=dias)


def contar_alertas_por_severidade(dias=None):
    """Retorna a contagem de alertas por severidade para o período."""
    return _contar_por_coluna("severidade", dias=dias)


def contar_alertas_por_status(dias=None):
    """Retorna a contagem de alertas por status para o período."""
    return _contar_por_coluna("status", dias=dias)


def obter_alertas_por_dia(dias=None):
    """Retorna a evolução diária de alertas criados (ordenados da data mais antiga à mais recente)."""
    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()
        data_limite = _calcular_data_limite(dias)
        parametros = []

        consulta = """
            SELECT SUBSTR(data_criacao, 1, 10) AS dia, COUNT(*) AS quantidade
            FROM alertas
        """
        if data_limite is not None:
            consulta += " WHERE data_criacao >= ?"
            parametros.append(data_limite)
        consulta += " GROUP BY SUBSTR(data_criacao, 1, 10) ORDER BY dia ASC"

        cursor.execute(consulta, parametros)
        linhas = cursor.fetchall()
        return [
            {"Data": linha["dia"], "Alertas": linha["quantidade"]}
            for linha in linhas
        ]
    except sqlite3.Error:
        return []
    finally:
        conexao.close()


def gerar_csv_utf8(registros, colunas):
    """Converte uma lista de dicionários em CSV (delimitador ';', UTF-8 com BOM para Excel em português)."""
    buffer = io.StringIO(newline="")
    escritor = csv.DictWriter(
        buffer,
        fieldnames=colunas,
        delimiter=";",
        lineterminator="\r\n",
        extrasaction="ignore",
    )
    escritor.writeheader()
    for registro in registros:
        escritor.writerow(registro)
    return buffer.getvalue().encode("utf-8-sig")
