# Prontuário Odontológico — API

API REST em **Python / Flask** da clínica odontológica universitária (UNINASSAU). Usa SQLAlchemy (MySQL ou SQLite), autenticação JWT por perfil, e-mails transacionais e documentação OpenAPI em `/docs`.

Front-end: repositório [Frontend-Clinica-Odonto](https://github.com/marizabelkk/Frontend-Clinica-Odonto) (Flutter).

## O que a API faz

| Área | Descrição |
|---|---|
| Autenticação | Login/logout com JWT; recuperação de senha por código de 6 dígitos enviado por e-mail. |
| E-mail institucional | Recuperação, convite e ativação aceitam somente os domínios do grupo Ser Educacional / UNINASSAU (`INSTITUTIONAL_EMAIL_DOMAINS`, subdomínios incluídos). |
| Onboarding | A Coordenação cadastra Aluno/Professor; o usuário recebe um link exclusivo, define a própria senha e recebe o e-mail "Conta ativada com sucesso". |
| Clínico | Pacientes, prontuário, atendimentos, ficha de Semiologia (rascunho → aprovação do professor), sinais vitais e odontograma. |
| Dashboard | Indicadores da atuação de cada aluno e de cada professor nas consultas (somente Coordenação). |

**Perfis:** `ALUNO`, `PROFESSOR`, `RECEPCAO` e `ADMIN` (Coordenação). As permissões ficam em `app/security/permissions.py`.

## Arquitetura

Cada requisição atravessa as camadas abaixo, sempre nesta direção; uma camada só conhece a de baixo.

```text
app/
├── api/v1/         # Rotas: recebem a requisição, validam (schemas) e chamam um serviço. Sem regra de negócio.
├── schemas/        # Pydantic: formato e validação de entrada/saída (ex.: e-mail institucional, senha).
├── services/       # Regras de negócio, um caso de uso por método. Quem confirma a transação.
├── repositories/   # Acesso ao banco (SQLAlchemy): só consultam e preparam mudanças.
├── models/         # Tabelas e enums.
├── security/       # JWT, senhas (bcrypt) e permissões por perfil.
├── integrations/   # E-mail (console / SMTP / Resend / Mailjet) e os textos dos e-mails.
├── config.py       # Variáveis do .env por ambiente: development, production, testing.
└── bootstrap.py    # Prepara o banco: cria, migra e carrega dados iniciais.
migrations/         # Alembic: histórico versionado do banco (0001 … 0004).
tests/              # pytest, um arquivo por área.
```

## Executar localmente (Windows / PowerShell)

Requisitos: Python 3.10+ e, opcionalmente, MySQL 8 / MariaDB 10.6 (ou SQLite).

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
copy .env.example .env
```

No `.env`, para rodar sem MySQL:

```dotenv
DATABASE_URL=sqlite:///clinica_odonto_dev.db
```

Para MySQL, deixe `DATABASE_URL` vazio e preencha `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_HOST`, `MYSQL_PORT` e `MYSQL_DB`.

```powershell
python run.py
```

A API sobe em `http://127.0.0.1:8000` (documentação em `/docs`, diagnóstico em `/health`). Em desenvolvimento, `AUTO_BOOTSTRAP=true` cria o banco, aplica as migrações e carrega os dados iniciais. Para fazer isso manualmente:

```powershell
python -m flask --app run bootstrap
```

### Conta inicial

Com `SEED_TEST_USERS=true` (somente desenvolvimento), é criada apenas a Coordenação: `coordenadora@uninassau.edu.br` / `admin123`. Os demais perfis são cadastrados por ela na tela **Usuários**.

Sem contas de teste (`SEED_TEST_USERS=false`), crie o primeiro administrador:

```powershell
python -m flask --app run bootstrap --no-test-users
python -m flask --app run create-admin
```

## Testes

```powershell
pytest
```

Usam SQLite em memória. Para testar em MySQL, defina `TEST_DATABASE_URL` (o schema do banco de teste é recriado).

## E-mails

`MAIL_PROVIDER` define como os e-mails saem:

| Valor | Uso |
|---|---|
| `console` | Imprime o e-mail (e o link do convite) no terminal da API. |
| `smtp` | Qualquer servidor SMTP (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_USE_TLS`). |
| `resend` | API HTTPS do Resend (`RESEND_API_KEY`). |
| `mailjet` | API HTTPS do Mailjet (`MAILJET_API_KEY`, `MAILJET_SECRET_KEY`); o plano gratuito aceita verificar só um e-mail remetente, sem domínio próprio. |

### Testar offline com Mailpit

Não precisa de internet. Instale o [Mailpit](https://mailpit.axllent.org) (`winget install axllent.mailpit`) e deixe-o rodando:

```powershell
mailpit --smtp 127.0.0.1:1025 --listen 127.0.0.1:8025
```

No `.env`:

```dotenv
MAIL_PROVIDER=smtp
SMTP_HOST=127.0.0.1
SMTP_PORT=1025
SMTP_USE_TLS=false
SMTP_USER=
SMTP_PASSWORD=
```

A caixa de entrada fica em http://localhost:8025. Offline não há entrega real para `@sempreuninassau.com.br`.

## Fluxos principais

- **Convite:** `POST /api/v1/usuarios/convites` (Coordenação) cria o usuário *inativo* e envia o link `FRONTEND_BASE_URL/?convite=<token>` (válido por `ACTIVATION_INVITE_HOURS`, uso único). Se o e-mail falhar, o cadastro não é criado.
- **Ativação:** `POST /api/v1/auth/ativar-conta` (`token`, `email`, `senha`).
- **Recuperação de senha:** `POST /api/v1/auth/recuperar-senha` e `/auth/redefinir-senha`.
- **Dashboard:** `GET /api/v1/dashboard/coordenacao` (opcional: `?desde=2026-12-01T03:00:00Z`).

## Publicar online (teste real)

Os planos gratuitos mudam com frequência: confirme limites e preços em cada serviço.

| Parte | Sugestão |
|---|---|
| Front (Flutter Web) | Firebase Hosting, Netlify, Cloudflare Pages ou GitHub Pages |
| API | Render (dorme após inatividade) ou PythonAnywhere |
| Banco | Aiven ou TiDB Cloud (MySQL) |
| E-mail real | Mailjet ou Resend (API HTTPS), Brevo (SMTP) ou Gmail com senha de app |

Passos para a API (exemplo no Render):

- **Build:** `pip install -r requirements.txt`
- **Start:** `python -m flask --app wsgi bootstrap --no-test-users && gunicorn wsgi:app`
- **Variáveis:**

```dotenv
APP_ENV=production
SECRET_KEY=<aleatória, 32+ caracteres>
DATABASE_URL=mysql+pymysql://USUARIO:SENHA@HOST:PORTA/BANCO?charset=utf8mb4&ssl_ca=/etc/ssl/certs/ca-certificates.crt
SEED_TEST_USERS=false
AUTO_BOOTSTRAP=false
SELF_REGISTRATION_ENABLED=false
CORS_ORIGINS=https://seu-front
FRONTEND_BASE_URL=https://seu-front
MAIL_PROVIDER=resend
RESEND_API_KEY=<chave>
MAIL_FROM=Odonto UNINASSAU <onboarding@resend.dev>
```

Para usar o Mailjet no lugar do Resend, troque as três últimas linhas por:

```dotenv
MAIL_PROVIDER=mailjet
MAILJET_API_KEY=<chave pública>
MAILJET_SECRET_KEY=<chave secreta>
MAIL_FROM=Odonto UNINASSAU <seu-remetente-verificado@exemplo.com>
```

Observações:

- Planos gratuitos de hospedagem costumam bloquear portas SMTP; prefira `mailjet` ou `resend` (HTTPS).
- Mailjet: verifique o remetente em *Account Settings → Sender domains & addresses* e use exatamente esse endereço em `MAIL_FROM`; o e-mail pode cair no spam enquanto não houver domínio próprio autenticado.
- Sem domínio próprio verificado, o Resend só entrega para o e-mail da sua conta. Para testar com outro domínio, acrescente-o temporariamente em `INSTITUTIONAL_EMAIL_DOMAINS` e remova depois.
- Crie o primeiro administrador uma vez, com `create-admin` apontando `DATABASE_URL` para o banco online.
- Confira o deploy em `/health` (deve mostrar `"database": "ok"`).
