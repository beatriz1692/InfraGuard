import sqlite3
from pathlib import Path

# Caminho do arquivo do banco de dados: InfraGuard/data/infraguard.db
CAMINHO_BANCO = Path(__file__).resolve().parent.parent / "data" / "infraguard.db"

# Computadores fictícios iniciais (inseridos apenas se a tabela estiver vazia)
COMPUTADORES_INICIAIS = [
    ("PC-FINANCEIRO", "192.168.1.10", "Windows 11", "Online"),
    ("PC-RH", "192.168.1.11", "Windows 11", "Online"),
    ("SRV-ARQUIVOS", "192.168.1.20", "Windows Server", "Online"),
    ("PC-SUPORTE", "192.168.1.12", "Windows 10", "Offline"),
    ("SRV-BACKUP", "192.168.1.30", "Ubuntu Server", "Online"),
]


def obter_conexao():
    """Abre e retorna uma conexão com o banco SQLite com chaves estrangeiras ativadas."""
    # Garante que a pasta 'data/' exista antes de criar o arquivo do banco
    CAMINHO_BANCO.parent.mkdir(parents=True, exist_ok=True)
    conexao = sqlite3.connect(CAMINHO_BANCO)
    # Permite acessar os campos pelo nome da coluna (ex: linha["nome"])
    conexao.row_factory = sqlite3.Row
    # Ativa a verificação de chaves estrangeiras nesta conexão SQLite
    conexao.execute("PRAGMA foreign_keys = ON;")
    return conexao


def inicializar_banco():
    """Cria as tabelas necessárias se não existirem e popula os computadores iniciais se a tabela estiver vazia."""
    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()

        # Cria a tabela de computadores somente se ainda não existir
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS computadores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                ip TEXT NOT NULL UNIQUE,
                sistema_operacional TEXT NOT NULL,
                status TEXT NOT NULL
            )
            """
        )

        # Cria a tabela de alertas com chave estrangeira opcional para computadores
        # ON DELETE SET NULL preserva o alerta caso o computador seja excluído
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS alertas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                computador_id INTEGER,
                nome_computador TEXT NOT NULL,
                titulo TEXT NOT NULL,
                descricao TEXT NOT NULL,
                categoria TEXT NOT NULL,
                severidade TEXT NOT NULL,
                status TEXT NOT NULL,
                data_criacao TEXT NOT NULL,
                data_atualizacao TEXT NOT NULL,
                FOREIGN KEY (computador_id) REFERENCES computadores (id) ON DELETE SET NULL
            )
            """
        )

        # Cria a tabela de histórico das execuções do monitoramento simulado
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS historico_monitoramento (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                data_execucao TEXT NOT NULL,
                computadores_verificados INTEGER NOT NULL,
                condicoes_identificadas INTEGER NOT NULL,
                alertas_gerados INTEGER NOT NULL
            )
            """
        )

        # Verifica quantos computadores já existem na tabela
        cursor.execute("SELECT COUNT(*) FROM computadores")
        quantidade = cursor.fetchone()[0]

        # Se a tabela estiver vazia, insere os computadores fictícios iniciais
        if quantidade == 0:
            cursor.executemany(
                """
                INSERT INTO computadores (nome, ip, sistema_operacional, status)
                VALUES (?, ?, ?, ?)
                """,
                COMPUTADORES_INICIAIS,
            )

        conexao.commit()
    finally:
        conexao.close()


def listar_computadores(termo_busca="", status_filtro="Todos"):
    """Consulta os computadores no banco, aplicando pesquisa por nome/IP e filtro de status."""
    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()

        condicoes = []
        parametros = []

        termo_limpo = termo_busca.strip()
        if termo_limpo:
            # LIKE com % busca qualquer texto que contenha o termo digitado
            condicoes.append("(nome LIKE ? OR ip LIKE ?)")
            padrao = f"%{termo_limpo}%"
            parametros.extend([padrao, padrao])

        if status_filtro in ("Online", "Offline"):
            condicoes.append("status = ?")
            parametros.append(status_filtro)

        consulta = """
            SELECT id, nome, ip, sistema_operacional, status
            FROM computadores
        """
        if condicoes:
            consulta += " WHERE " + " AND ".join(condicoes)
        consulta += " ORDER BY id ASC"

        cursor.execute(consulta, parametros)
        linhas = cursor.fetchall()
    except sqlite3.Error:
        return []
    finally:
        conexao.close()

    # Converte cada linha do banco em um dicionário para uso na interface
    computadores = []
    for linha in linhas:
        computadores.append(
            {
                "id": linha["id"],
                "Nome": linha["nome"],
                "IP": linha["ip"],
                "Sistema operacional": linha["sistema_operacional"],
                "Status": linha["status"],
            }
        )
    return computadores


def inserir_computador(nome, ip, sistema_operacional, status):
    """Insere um novo computador no banco. Retorna (sucesso, mensagem)."""
    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()
        cursor.execute(
            """
            INSERT INTO computadores (nome, ip, sistema_operacional, status)
            VALUES (?, ?, ?, ?)
            """,
            (nome, ip, sistema_operacional, status),
        )
        conexao.commit()
        return True, f"Computador '{nome}' cadastrado com sucesso!"
    except sqlite3.IntegrityError:
        # Ocorre quando o IP já existe na tabela (regra UNIQUE na coluna ip)
        return False, f"Já existe um computador cadastrado com o IP '{ip}'."
    except sqlite3.Error as erro:
        return False, f"Erro ao cadastrar computador no banco de dados: {erro}"
    finally:
        conexao.close()


def atualizar_computador(computador_id, nome, ip, sistema_operacional, status):
    """Atualiza os dados de um computador existente. Retorna (sucesso, mensagem)."""
    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()

        # Verifica se o IP informado já pertence a outro computador (id diferente)
        cursor.execute(
            "SELECT id FROM computadores WHERE ip = ? AND id != ?",
            (ip, computador_id),
        )
        if cursor.fetchone() is not None:
            return (
                False,
                f"O endereço IP '{ip}' já está sendo utilizado por outro computador.",
            )

        cursor.execute(
            """
            UPDATE computadores
            SET nome = ?, ip = ?, sistema_operacional = ?, status = ?
            WHERE id = ?
            """,
            (nome, ip, sistema_operacional, status, computador_id),
        )
        conexao.commit()

        if cursor.rowcount == 0:
            return False, "Computador não encontrado para atualização."
        return True, f"Computador '{nome}' atualizado com sucesso!"
    except sqlite3.IntegrityError:
        return (
            False,
            f"O endereço IP '{ip}' já está sendo utilizado por outro computador.",
        )
    except sqlite3.Error as erro:
        return False, f"Erro ao atualizar computador no banco de dados: {erro}"
    finally:
        conexao.close()


def excluir_computador(computador_id):
    """Remove um computador do banco pelo seu ID. Retorna (sucesso, mensagem)."""
    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()
        cursor.execute("DELETE FROM computadores WHERE id = ?", (computador_id,))
        conexao.commit()

        if cursor.rowcount == 0:
            return False, "Computador não encontrado para exclusão."
        return True, "Computador excluído com sucesso!"
    except sqlite3.Error as erro:
        return False, f"Erro ao excluir computador no banco de dados: {erro}"
    finally:
        conexao.close()
