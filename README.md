<<<<<<< HEAD
# Prontuário Odontológico — API (Flask)

API REST em **Python + Flask** para a clínica odontológica universitária (UNINASSAU).
Consumida pelo app Flutter (MVVM + Provider). JSON em `snake_case`, autenticação **JWT Bearer**, banco **MySQL**.

> Rotas `/api/v1/...`, campos JSON e regras de negócio documentados abaixo. Erros seguem o formato `{"detail": "mensagem"}`.

## Tecnologias

| Camada | Tecnologia |
|---|---|
| Web | Flask 3 (Blueprints, application factory), Flask-CORS |
| Persistência | Flask-SQLAlchemy / SQLAlchemy 2, PyMySQL, **Flask-Migrate (Alembic)** |
| Validação / serialização | Pydantic v2 |
| Segurança | PyJWT (HS256) + bcrypt, revogação de token no logout |
| E-mail (recuperação de senha) | API do **Resend** (ou SMTP / console) |
| Docs | OpenAPI 3.1 gerado automaticamente + Swagger UI em `/docs` |
| Testes | pytest (SQLite em memória ou MySQL real) |

## Arquitetura

Camadas com responsabilidades separadas (rotas → regras de negócio → persistência → conexão):

```text
Backend-Clinica-Odonto-Flask/
├── run.py                    # servidor de desenvolvimento (python run.py)
├── wsgi.py                   # produção (gunicorn / waitress)
├── requirements.txt          # dependências  (requirements-dev.txt = + testes)
├── .env.example              # variáveis de ambiente
├── app/
│   ├── __init__.py           # create_app(): monta extensões, blueprints, erros, docs, CLI
│   ├── config.py             # configuração por ambiente (development/production/testing)
│   ├── extensions.py         # db, migrate, cors
│   ├── database.py           # conexão/transação: commit() atômico, 409 em violação de integridade
│   ├── errors.py             # exceções de negócio + handlers JSON ({"detail": ...})
│   ├── api/
│   │   ├── helpers.py        # @validate (entrada) e @responds (saída)
│   │   └── v1/               # ROTAS: um Blueprint por recurso (finas, só HTTP)
│   ├── services/             # REGRAS DE NEGÓCIO (ficha_workflow.py = máquina de estados)
│   ├── repositories/         # PERSISTÊNCIA: consultas SQLAlchemy
│   ├── models/               # tabelas (ORM) e enums
│   ├── schemas/              # Pydantic: validação de entrada e formato de saída
│   ├── security/             # senhas (bcrypt), JWT, @auth_required, grupos de perfis
│   ├── integrations/mail.py  # provedores de e-mail intercambiáveis
│   ├── docs/openapi.py       # gera /openapi.json e /docs a partir das rotas
│   ├── bootstrap.py          # `flask bootstrap`: cria banco, migra e carrega dados iniciais
│   ├── seeds.py · cli.py     # dados iniciais e comandos `flask ...`
├── migrations/               # Alembic: 0001 esquema original, 0002 sessão + recuperação de senha
├── database/
│   ├── clinica_odonto_backup.sql   # backup (estrutura + dados de demonstração)
│   └── legacy/                     # SQL antigo (perfil RECEPCAO)
└── tests/                    # 53 testes
```

Fluxo de uma requisição: `Blueprint` (valida JSON com `@validate`, exige perfil com `@auth_required`)
→ `Service` (aplica regras e chama `database.commit()`) → `Repository` (consulta/persiste) → `Model`.
Os serviços não conhecem Flask (`request`), então são fáceis de testar e reaproveitar.

## Como executar

Pré-requisitos: Python 3.10+ e MySQL 8 (ou MariaDB 10.6+) **ligado**.

```bash
# Windows (PowerShell)                       # Linux/macOS
python -m venv venv                          python3 -m venv venv
.\venv\Scripts\activate                      source venv/bin/activate
pip install -r requirements-dev.txt          pip install -r requirements-dev.txt
```

1. Abra o `.env` (já vem pronto) e ajuste **`MYSQL_USER` / `MYSQL_PASSWORD`** para o seu MySQL.
   Para desenvolvimento local sem acesso à senha do MySQL, use `DATABASE_URL=sqlite:///clinica_odonto_dev.db`; o bootstrap cria esse banco e as contas de teste automaticamente. Os dados ficam no arquivo local `backend/clinica_odonto_dev.db`.
2. Suba a API — em desenvolvimento ela **cria o banco, as tabelas e as contas de teste sozinha**:

```bash
python run.py        # http://127.0.0.1:8000  ·  /docs (Swagger)  ·  /health (diagnóstico)
```

Prefere fazer o passo de banco à mão? É idempotente (pode repetir à vontade):

```bash
python -m flask --app run bootstrap   # cria o banco, aplica migrações e carrega dados iniciais + contas de teste
```

`bootstrap` também conserta bancos antigos (sem `alembic_version`, ou sem o perfil `RECEPCAO`).
Alternativa: restaurar o backup `mysql -u root -p < database/clinica_odonto_backup.sql` (traz dados de demonstração e contas extras).

### Erro 500/503 no login?

Se o banco não existe, está sem tabelas ou com credenciais erradas, a API responde **503** com a causa
em `detail` (ex.: *"As tabelas do banco não foram criadas. Rode ... bootstrap"*) e `GET /health` mostra o mesmo.
Qualquer outro erro inesperado é registrado com traceback no terminal da API.

Primeiro administrador em ambiente real (sem contas de teste): `python -m flask --app run create-admin`.

### Contas de teste (criadas fora de produção — **nunca em produção**)
=======
# Sistema de Triagem e Anamnese - Clínica Odontológica

API RESTful desenvolvida em Python com **FastAPI** e **SQLAlchemy** para gerenciamento completo de uma clínica odontológica universitária.

---

## Índice

- [Sobre o Projeto](#sobre-o-projeto)
- [Tecnologias Utilizadas](#tecnologias-utilizadas)
- [Estrutura do Projeto](#estrutura-do-projeto)
- [Pré-requisitos](#pré-requisitos)
- [Instalação e Configuração](#instalação-e-configuração)
- [Como Executar](#como-executar)
- [Documentação da API](#documentação-da-api)
- [Endpoints Principais](#endpoints-principais)
- [Modelos de Dados](#modelos-de-dados)
- [Segurança](#segurança)
- [Contribuição](#contribuição)

---

## Sobre o Projeto

Este sistema foi desenvolvido para gerenciar o fluxo completo de atendimento em uma clínica odontológica universitária, abrangendo:

- Cadastro e prontuário de pacientes
- Fichas de anamnese e triagem
- Odontograma digital
- Agendamento de atendimentos
- Controle de filas de triagem
- Gestão de usuários (professores, alunos, recepcionistas)
- Autenticação e autorização via JWT

---

## Tecnologias Utilizadas

### Backend
| Tecnologia | Versão | Descrição |
|------------|--------|-----------|
| Python | 3.14+ | Linguagem de programação |
| FastAPI | - | Framework web moderno e rápido |
| SQLAlchemy | - | ORM para interação com banco de dados |
| Pydantic | v2 | Validação de dados com suporte a email-validator |
| PyMySQL | - | Driver para MySQL |

### Segurança e Autenticação
| Tecnologia | Descrição |
|------------|-----------|
| JWT | JSON Web Tokens para autenticação |
| passlib | Hashing de senhas |
| bcrypt | Algoritmo de criptografia |

### Servidor
| Tecnologia | Descrição |
|------------|-----------|
| Uvicorn | Servidor ASGI para execução da aplicação |

---

## Estrutura do Projeto

```text
backend-odonto/
├── alembic/                    # Migrações do banco de dados
├── app/
│   ├── api/
│   │   ├── v1/
│   │   │   ├── endpoints/      # Rotas da aplicação (auth, pacientes, fichas, etc.)
│   │   │   └── schemas.py      # Schemas Pydantic para validação de entrada/saída
│   │   └── api_router.py       # Roteador central de APIs
│   ├── core/                   # Configurações globais e segurança (JWT, hash)
│   └── main.py                 # Ponto de entrada da aplicação FastAPI
├── domain/                     # Camada de domínio (Modelos SQLAlchemy e Enums)
│   ├── __init__.py
│   ├── enums.py
│   └── models.py
├── .env                        # Variáveis de ambiente locais
├── .env.example                # Modelo de variáveis de ambiente
├── requirements.txt            # Dependências do projeto
└── README.md
```

---

# Pré-requisitos

Antes de começar, certifique-se de ter instalado:

- **Python 3.10+** - [Download](https://www.python.org/downloads/)
- **MySQL** - [Download MySQL](https://dev.mysql.com/downloads/)
- **Git** - [Download](https://git-scm.com/downloads)
- **Gerenciador de pacotes pip** (já incluso no Python)

---

### Instalação e Configuração (Passo a Passo)

**1. Clone o repositório**

```text
- Terminal:
git clone https://github.com/seu-usuario/backend-odonto.git
cd backend-odonto
```
```text
- Crie e ative um ambiente virtual:
python -m venv venv
.\venv\Scripts\Activate.ps1
```
```text
- Instale as dependências
pip install -r requirements.txt
```
---

**2. Configure as variáveis de ambiente**

**Crie um arquivo .env na raiz do projeto com base no .env.example:**
- PROJECT_NAME="Sistema de Triagem Odontológica"
- API_V1_STR="/api/v1"
- SECRET_KEY="sua_chave_secreta_aqui"
- ALGORITHM="HS256"
- ACCESS_TOKEN_EXPIRE_MINUTES=480
- DATABASE_URL="mysql+pymysql://usuario:senha@localhost:3306/clinica_odonto"

**3. Inicie o servidor de desenvolvimento:**
```text
- Terminal:
$env:PYTHONPATH="."; python -m uvicorn app.main:app --reload
```
---

# Documentação da API (Swagger / ReDoc)

Após iniciar a aplicação, você pode acessar a documentação interativa gerada automaticamente pelo FastAPI:

- Swagger UI: http://127.0.0.1:8000/docs

- ReDoc: http://127.0.0.1:8000/redoc

---

# Módulos e Endpoints Principais

- /api/v1/auth: Autenticação e geração de tokens JWT.
- /api/v1/usuarios: Gerenciamento de professores, alunos (dentistas) e recepcionistas.
- /api/v1/pacientes: Cadastro e prontuário completo de pacientes.
- /api/v1/fichas: Registro de anamnese e triagem.
- /api/v1/odontograma: Mapeamento visual das faces dentes e procedimentos.
- /api/v1/atendimentos: Fluxo de agendamentos e filas de triagem.
- GET /api/v1/especialidades: Consulta autenticada do catálogo de especialidades.

No início da aplicação, o backend cria a especialidade Semiologia se ainda não existir e cria prontuários para pacientes legados que ainda não tenham um. Os IDs são gerados pelo banco.

  ---

### Dica de Segurança adicional para o repositório:
Como o arquivo **`.env`** está visível na lateral da tela no seu GitHub, remova-o do controle de versão para não expor senhas:

```powershell
git rm --cached .env
echo ".env" >> .gitignore
git add .gitignore
git commit -m "fix: remove .env do controle de versao"
git push origin main

### Contas locais de teste

Ative `SEED_TEST_USERS=true` no `.env` do backend para criar e sincronizar contas locais automaticamente. As tabelas devem estar migradas. O seed ajusta somente senha e status ativo das contas de teste listadas, usando hash bcrypt compativel com o login; nao altera perfil nem matricula. Mantenha desativado fora do ambiente local.
>>>>>>> b5f513143287d9d28ea9803dd9bc2f2d75d2dd4f

| Perfil | E-mail | Senha |
|---|---|---|
| Aluno | `aluno@uninassau.edu.br` | `aluno123` |
| Professor | `professor@uninassau.edu.br` | `professor123` |
<<<<<<< HEAD
| Recepção | `recepcao@uninassau.edu.br` | `recepcao123` |
| Coordenadora (Admin) | `coordenadora@uninassau.edu.br` | `admin123` |

### Flutter

Sem alterar o app: `flutter run --dart-define=API_BASE_URL=http://localhost:8000` (emulador Android: `http://10.0.2.2:8000`).
O app já acrescenta `/api/v1/`.

## Autenticação e sessão

- `POST /auth/login` → `{access_token, token_type: "bearer", expires_in, usuario}`. Enviar `Authorization: Bearer <token>`.
- O JWT carrega `sub` (id), `perfil`, `jti`, `iat`, `exp`. O usuário é sempre carregado do banco a cada request:
  **inativar um usuário derruba o acesso imediatamente**.
- `POST /auth/logout` **revoga** o token (tabela `tokens_revogados`); ele deixa de valer na hora.
  `flask purge-tokens` limpa os já expirados.
- `POST /auth/registro` (cadastro público por e-mail/senha): a conta nasce **ALUNO e inativa**; um ADMIN a ativa em
  `PATCH /usuarios/{id}/status`. Ninguém ganha acesso a prontuários só por se cadastrar. Desligue com `SELF_REGISTRATION_ENABLED=false`.
- **Recuperação de senha por e-mail**: `POST /auth/recuperar-senha {email}` envia um código de 6 dígitos (validade 15 min,
  uso único, no máximo 5 tentativas, 1 pedido por minuto). A resposta é igual exista ou não o e-mail.
  Depois `POST /auth/redefinir-senha {email, codigo, nova_senha}`. Senhas: 8 a 72 caracteres.

Configurar o envio (`.env`):

```ini
MAIL_PROVIDER=resend             # console (só mostra o código no terminal da API) | resend (API HTTP) | smtp
RESEND_API_KEY=re_xxxxxxxx
MAIL_FROM=Odonto UNINASSAU <onboarding@resend.dev>

# ...ou SMTP (exemplo Gmail com senha de app; porta 465 usa SSL):
MAIL_PROVIDER=smtp
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=seu@gmail.com
SMTP_PASSWORD=senha-de-app
MAIL_FROM=Odonto UNINASSAU <seu@gmail.com>
```
> Com `MAIL_PROVIDER=console` (padrão) nenhum e-mail é enviado: o código aparece no terminal onde a API está rodando.
> No plano gratuito do Resend, o remetente `onboarding@resend.dev` só entrega para o e-mail dono da conta.

## Regras de negócio (centralizadas em `app/services`)

- **Ficha clínica**: `RASCUNHO → AGUARDANDO_APROVACAO → CORRECAO_SOLICITADA → AGUARDANDO_APROVACAO → APROVADA`;
  transições arbitrárias são recusadas; só o aluno responsável edita (em RASCUNHO/CORRECAO_SOLICITADA);
  `APROVADA` é final; reenvio após correção incrementa `versao`; toda mudança é gravada em `historico_status_ficha`;
  solicitar correção **exige observação**; cada decisão gera um registro em `aprovacoes`.
- **Identidade vem do token**: aluno/professor nunca são informados pelo cliente.
- **Paciente** nasce com prontuário 1:1 na mesma transação; CPF único (normalizado para 11 dígitos; `CPF_STRICT_VALIDATION=true` valida os dígitos verificadores); nascimento não pode ser futuro.
- **Recepção** cadastra/edita/lista pacientes mas **não acessa dados clínicos** (prontuário, fichas, atendimentos).
- **Atendimento finalizado** (`PATCH /atendimentos/{id}/finalizar`) é somente leitura: não aceita novas fichas, sinais vitais ou marcações; a revisão das fichas continua pelo fluxo próprio.
- **Sinais vitais** com faixas plausíveis (altura em metros, sistólica > diastólica). **Odontograma** valida dente (numeração FDI), face e condição ativa.
- **Alergias, medicamentos e condições médicas**: `DELETE` apenas **inativa** (histórico clínico preservado).
- **Integridade**: excluir paciente com atendimentos, usuário/especialidade já utilizados → `409` com orientação. O último ADMIN ativo e a própria conta do admin não podem ser removidos/inativados.

Erros: sempre `{"detail": "mensagem"}`; validação (`422`) inclui `errors: [{campo, mensagem}]`. Códigos: 400 regra de negócio, 401 autenticação, 403 permissão, 404, 409 conflito, 422 validação.

## Endpoints

Documentação interativa: `/docs` (Swagger UI) · especificação: `/openapi.json`. Ambas são geradas das rotas — nunca ficam desatualizadas.
`PUT` aceita atualização parcial (campos omitidos são preservados).

| Método | Rota | Acesso | Descrição |
|---|---|---|---|
| `GET` | `/atendimentos` | PROFESSOR, ADMIN | Lista atendimentos (filtros: status da ficha, prontuario_id, aluno_id). |
| `POST` | `/atendimentos` | ALUNO | Inicia um atendimento. O aluno responsável é o dono do token. |
| `GET` | `/atendimentos/{atendimento_id}` | ALUNO, PROFESSOR, ADMIN | Consulta um atendimento (aluno: só os seus). |
| `PUT` | `/atendimentos/{atendimento_id}` | ALUNO | Altera a especialidade de um atendimento em aberto. |
| `DELETE` | `/atendimentos/{atendimento_id}` | ALUNO, ADMIN | Exclui atendimento sem fichas (com fichas: 409). |
| `POST` | `/atendimentos/{atendimento_id}/fichas/semiologia` | ALUNO | Cria a ficha de Semiologia (status inicial RASCUNHO). |
| `PATCH` | `/atendimentos/{atendimento_id}/finalizar` | ALUNO | Finaliza o atendimento (passa a ser somente leitura). |
| `GET` | `/atendimentos/{atendimento_id}/odontograma/registros` | ALUNO, PROFESSOR, ADMIN | Marcações feitas neste atendimento. |
| `POST` | `/atendimentos/{atendimento_id}/odontograma/registros` | ALUNO | Registra condição por dente (FDI) e face. |
| `PUT` | `/atendimentos/{atendimento_id}/odontograma/registros/{registro_id}` | ALUNO | Corrige uma marcação. |
| `DELETE` | `/atendimentos/{atendimento_id}/odontograma/registros/{registro_id}` | ALUNO | Remove uma marcação. |
| `GET` | `/atendimentos/{atendimento_id}/sinais-vitais` | ALUNO, PROFESSOR, ADMIN | Lista os registros de sinais vitais do atendimento. |
| `POST` | `/atendimentos/{atendimento_id}/sinais-vitais` | ALUNO | Registra sinais vitais. |
| `GET` | `/atendimentos/{atendimento_id}/sinais-vitais/{sinais_id}` | ALUNO, PROFESSOR, ADMIN | Consulta um registro de sinais vitais. |
| `PUT` | `/atendimentos/{atendimento_id}/sinais-vitais/{sinais_id}` | ALUNO | Corrige um registro de sinais vitais. |
| `DELETE` | `/atendimentos/{atendimento_id}/sinais-vitais/{sinais_id}` | ALUNO | Remove um registro de sinais vitais. |
| `GET` | `/atendimentos/meus` | ALUNO | Atendimentos do aluno autenticado (?status=CORRECAO_SOLICITADA filtra pela ficha). |
| `POST` | `/auth/login` | público | Autentica por e-mail e senha e devolve o JWT Bearer + dados do usuário. |
| `POST` | `/auth/logout` | autenticado | Encerra a sessão: o token atual é revogado e deixa de valer imediatamente. |
| `POST` | `/auth/recuperar-senha` | público | Envia por e-mail um código de 6 dígitos. A resposta é a mesma exista ou não o e-mail. |
| `POST` | `/auth/redefinir-senha` | público | Redefine a senha usando o código recebido por e-mail. |
| `POST` | `/auth/registro` | público | Cadastro público (e-mail e senha). A conta nasce ALUNO e inativa até um ADMIN ativá-la. |
| `GET` | `/condicoes-medicas` | autenticado | Catálogo de condições médicas (use o `id` em POST /pacientes/{id}/condicoes-medicas). |
| `GET` | `/condicoes-odontologicas` | autenticado | Catálogo de condições odontológicas (use o `id` nas marcações do odontograma). |
| `GET` | `/especialidades` | autenticado | Catálogo de especialidades. |
| `POST` | `/especialidades` | ADMIN | Cria uma especialidade. |
| `GET` | `/especialidades/{especialidade_id}` | autenticado | Consulta uma especialidade. |
| `PUT` | `/especialidades/{especialidade_id}` | ADMIN | Atualiza nome/ativo da especialidade. |
| `DELETE` | `/especialidades/{especialidade_id}` | ADMIN | Exclui especialidade nunca utilizada (em uso: 409, inative-a). |
| `GET` | `/fichas` | PROFESSOR | Lista fichas para revisão (?status=AGUARDANDO_APROVACAO). |
| `GET` | `/fichas/{ficha_id}` | ALUNO, PROFESSOR, ADMIN | Consulta a ficha (aluno: só as suas; professor/admin: todas). |
| `PATCH` | `/fichas/{ficha_id}` | ALUNO | Salva rascunho/correção (RASCUNHO ou CORRECAO_SOLICITADA). |
| `DELETE` | `/fichas/{ficha_id}` | ALUNO | Exclui uma ficha ainda em RASCUNHO. |
| `GET` | `/fichas/{ficha_id}/aprovacoes` | ALUNO, PROFESSOR, ADMIN | Decisões do professor sobre a ficha (o aluno lê aqui a observação da correção). |
| `POST` | `/fichas/{ficha_id}/aprovacoes` | PROFESSOR | Aprova ou solicita correção (observação obrigatória na correção). |
| `GET` | `/fichas/{ficha_id}/historico` | ALUNO, PROFESSOR, ADMIN | Rastreabilidade das mudanças de status da ficha. |
| `PATCH` | `/fichas/{ficha_id}/submeter` | ALUNO | Envia (ou reenvia após correção) a ficha para aprovação. |
| `GET` | `/pacientes` | autenticado | Busca pacientes (?busca=nome ou ?cpf=só-dígitos). |
| `POST` | `/pacientes` | ALUNO, ADMIN, RECEPCAO | Cadastra o paciente e cria automaticamente o prontuário 1:1. |
| `GET` | `/pacientes/{paciente_id}` | autenticado | Dados cadastrais do paciente. |
| `PUT` | `/pacientes/{paciente_id}` | ALUNO, ADMIN, RECEPCAO | Atualiza o cadastro (campos omitidos são preservados). |
| `DELETE` | `/pacientes/{paciente_id}` | ADMIN | Exclui paciente sem atendimentos (com atendimentos: 409). |
| `GET` | `/pacientes/{paciente_id}/alergias` | ALUNO, PROFESSOR, ADMIN | Lista alergias ativas (?incluir_inativos=true para o histórico). |
| `POST` | `/pacientes/{paciente_id}/alergias` | ALUNO | Registra uma alergia. |
| `GET` | `/pacientes/{paciente_id}/alergias/{alergia_id}` | ALUNO, PROFESSOR, ADMIN | Consulta uma alergia. |
| `PUT` | `/pacientes/{paciente_id}/alergias/{alergia_id}` | ALUNO | Atualiza uma alergia. |
| `DELETE` | `/pacientes/{paciente_id}/alergias/{alergia_id}` | ALUNO | Inativa a alergia (o histórico é preservado). |
| `GET` | `/pacientes/{paciente_id}/condicoes-medicas` | ALUNO, PROFESSOR, ADMIN | Lista as condições médicas do paciente. |
| `POST` | `/pacientes/{paciente_id}/condicoes-medicas` | ALUNO | Associa uma condição do catálogo ao paciente. |
| `GET` | `/pacientes/{paciente_id}/condicoes-medicas/{vinculo_id}` | ALUNO, PROFESSOR, ADMIN | Consulta uma condição médica do paciente. |
| `PUT` | `/pacientes/{paciente_id}/condicoes-medicas/{vinculo_id}` | ALUNO | Atualiza observação/ativo da condição. |
| `DELETE` | `/pacientes/{paciente_id}/condicoes-medicas/{vinculo_id}` | ALUNO | Inativa a condição (o histórico é preservado). |
| `GET` | `/pacientes/{paciente_id}/medicamentos` | ALUNO, PROFESSOR, ADMIN | Lista medicamentos em uso (?incluir_inativos=true para o histórico). |
| `POST` | `/pacientes/{paciente_id}/medicamentos` | ALUNO | Registra um medicamento. |
| `GET` | `/pacientes/{paciente_id}/medicamentos/{medicamento_id}` | ALUNO, PROFESSOR, ADMIN | Consulta um medicamento. |
| `PUT` | `/pacientes/{paciente_id}/medicamentos/{medicamento_id}` | ALUNO | Atualiza um medicamento. |
| `DELETE` | `/pacientes/{paciente_id}/medicamentos/{medicamento_id}` | ALUNO | Inativa o medicamento (o histórico é preservado). |
| `GET` | `/pacientes/{paciente_id}/prontuario` | ALUNO, PROFESSOR, ADMIN | Visão clínica agregada do paciente (a recepção não acessa). |
| `GET` | `/prontuarios/{prontuario_id}/odontograma` | ALUNO, PROFESSOR, ADMIN | Odontograma do prontuário com todas as marcações (vazio se ainda não houver). |
| `GET` | `/usuarios` | ADMIN | Lista usuários (filtros: perfil, ativo, busca). |
| `POST` | `/usuarios` | ADMIN | Cria um usuário com qualquer perfil. |
| `GET` | `/usuarios/{usuario_id}` | ADMIN | Consulta um usuário. |
| `PUT` | `/usuarios/{usuario_id}` | ADMIN | Atualiza dados do usuário (campos omitidos são preservados). |
| `DELETE` | `/usuarios/{usuario_id}` | ADMIN | Exclui um usuário sem vínculos (com vínculos: 409, inative-o). |
| `PATCH` | `/usuarios/{usuario_id}/status` | ADMIN | Ativa ou inativa um usuário. |
| `GET` | `/usuarios/me` | autenticado | Dados do usuário autenticado (identificado pelo token). |

## Testes

```bash
pip install -r requirements-dev.txt
pytest                                   # SQLite em memória
TEST_DATABASE_URL="mysql+pymysql://user:senha@localhost/clinica_odonto_test?charset=utf8mb4" pytest   # MySQL real (o schema do banco de teste é recriado!)
```

## Evoluindo o projeto

Novo recurso (ex.: `exames`): crie `models/exame.py` → `flask db migrate -m "exames" && flask db upgrade`,
`schemas/exame.py`, `repositories/exames.py`, `services/exames.py` e `api/v1/exames.py` (um `Blueprint`),
registrando-o em `app/api/__init__.py`. Decorators `@validate/@responds/@auth_required` já alimentam o Swagger.
Nova especialidade: basta `POST /especialidades` (ADMIN). Novo perfil: enum em `models/enums.py` + grupos em `security/permissions.py`.
Novo provedor de e-mail: uma classe em `integrations/mail.py`.
=======
| Recepcao | `recepcao@uninassau.edu.br` | `recepcao123` |
| Admin | `admin@uninassau.edu.br` | `admin123` |

O Flutter usa `POST /api/v1/auth/login` e `GET /api/v1/usuarios/me`. Configure `--dart-define=API_BASE_URL=http://localhost:8000` (no Android Emulator, use `http://10.0.2.2:8000`).
>>>>>>> b5f513143287d9d28ea9803dd9bc2f2d75d2dd4f
