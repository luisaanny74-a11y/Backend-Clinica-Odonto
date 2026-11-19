# Prontuário Odontológico — API

API REST em Python com Flask para a clínica odontológica universitária. Usa SQLAlchemy, MySQL ou SQLite, autenticação JWT e documentação OpenAPI.

## Requisitos

- Python 3.10 ou superior
- MySQL 8 / MariaDB 10.6, ou SQLite para desenvolvimento local

## Executar no Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

Configure o `.env`. Para MySQL, ajuste `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_HOST`, `MYSQL_PORT` e `MYSQL_DB`, e deixe o serviço MySQL ligado. Para desenvolvimento sem MySQL, defina:

```dotenv
DATABASE_URL=sqlite:///clinica_odonto_dev.db
```

Inicie a API:

```powershell
python run.py
```

A API ficará em `http://127.0.0.1:8000`; documentação em `/docs` e diagnóstico em `/health`. Em desenvolvimento, `AUTO_BOOTSTRAP=true` prepara o banco e carrega os dados iniciais automaticamente. Também é possível executar esse preparo manualmente:

```powershell
python -m flask --app run bootstrap
```

## Dependências e testes

`requirements.txt` contém as dependências da API e `requirements-dev.txt` adiciona as ferramentas de desenvolvimento. Os testes usam SQLite em memória:

```powershell
pytest
```

Para usar um banco MySQL nos testes, configure `TEST_DATABASE_URL` antes de executar o pytest. O schema do banco de teste é recriado.
