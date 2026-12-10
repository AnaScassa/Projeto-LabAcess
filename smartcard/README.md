# SmartCard Service

Backend Django responsavel pelo gerenciamento e processamento de registros de acesso do LabAcess. O servico recebe arquivos XLS/CSV, identifica usuarios, valida eventos de entrada e saida, registra os acessos no PostgreSQL e disponibiliza APIs para o frontend.

O SmartCard tambem coordena tarefas assincronas com Celery, mantem uma replica local de identidade sincronizada pelo RabbitMQ, publica eventos de processamento por Server-Sent Events (SSE) e envia notificacoes sobre usos indevidos de cartao.

## Responsabilidades

- Expor a API REST de acessos, usuarios, apontamentos e processamento.
- Receber e processar arquivos `.xls` e `.csv`.
- Associar registros de acesso a usuarios por matricula.
- Identificar inconsistencias em eventos de entrada e saida.
- Aplicar regras para acessos de alunos fora do horario permitido, fins de semana e feriados.
- Consultar perfis e usuarios no `users_service`.
- Persistir acessos, usuarios, tarefas e e-mails no PostgreSQL.
- Disponibilizar status de tarefas e eventos em tempo real.
- Solicitar ao RPA a busca de registros no SESClient.
- Notificar e-mails cadastrados quando um uso indevido e detectado.

## Tecnologias

| Categoria | Tecnologias |
| --- | --- |
| Framework web | Django 5.2 |
| APIs | Django REST Framework 3.16 |
| Autenticacao | JWT Stateless, Simple JWT, PyJWT e API Keys |
| Banco de dados | PostgreSQL, `psycopg2-binary` |
| Cache e eventos | Redis, `django-redis` e Redis Pub/Sub |
| Tarefas assincronas | Celery, django-celery-beat e django-celery-results |
| Mensageria | RabbitMQ via Pika/Kombu (AMQP) e Paho MQTT |
| Planilhas | Pandas, OpenPyXL e xlrd |
| Comparacao de texto | FuzzyWuzzy, TheFuzz, RapidFuzz e python-Levenshtein |
| Configuracao | python-dotenv e python-decouple |
| E-mail | Webhook n8n |
| Containerizacao | Docker, Docker Compose e Python 3.12 |

## Estrutura

```text
smartCard/
├── core/
│   ├── settings.py       # Configuracoes Django, banco, Redis e Celery
│   ├── urls.py           # Rotas principais do projeto
│   ├── celery.py         # Configuracao do Celery
│   ├── asgi.py           # Entrada ASGI
│   └── wsgi.py           # Entrada WSGI
├── smartcard/
│   ├── models.py         # Modelos de usuarios, acessos, tarefas e e-mails
│   ├── serializers.py    # Serializadores da API
│   ├── api.py            # ViewSets REST
│   ├── views.py          # Views e endpoints adicionais
│   ├── urlsapi.py        # Rotas da API de acesso
│   ├── tasks.py          # Tarefas Celery de processamento
│   ├── services.py       # Regras e servicos de dominio
│   ├── auth.py           # Recursos de autenticacao
│   ├── receber_resposta.py # Consumo de respostas do RPA
│   ├── rabbitmq/         # Integracoes auxiliares com RabbitMQ
│   ├── migrations/       # Migracoes do banco
│   └── tests/            # Testes
├── docker/
│   └── backend.Dockerfile
├── fixtures/              # Dados iniciais
├── media/                 # Arquivos enviados
├── init.sh                # Inicializacao do container
├── manage.py
└── requirements.txt
```

O RPA Windows esta em `windows/rpa-pyauto/`, fora deste servico. Ele controla o SESClient e se comunica com o SmartCard por RabbitMQ.

## Modelos principais

- **Usuario**: matricula, nome, categoria e vinculo opcional com o usuario autenticado.
- **Acesso**: usuario, data/hora, evento, area, leitor, entrada/saida e apontamento de validacao.
- **Processamento**: task ID, status, usuario solicitante, tarefa pai e timestamps de criacao/atualizacao.
- **Emails**: enderecos cadastrados para receber notificacoes, com controle de ativacao.

Os status de `Processamento` incluem `PENDING`, `PROCESSANDO`, `SUCCESS` e `ERRO`.

## API

As rotas abaixo sao expostas sob o prefixo `/api/` e exigem autenticacao JWT, salvo os casos previstos pela configuracao de API Key.

### ViewSets REST

| Metodo | Rota | Finalidade |
| --- | --- | --- |
| `GET`, `POST`, `PUT`, `PATCH`, `DELETE` | `/groups/` | Grupos |
| `GET`, `POST`, `PUT`, `PATCH`, `DELETE` | `/acessos/` | Registros de acesso |
| `GET` | `/usuarios/` | Usuarios |
| `GET`, `POST`, `PUT`, `PATCH`, `DELETE` | `/processamento/` | Tarefas de processamento |
| `GET` | `/apontamento/` | Registros com apontamento |

### Endpoints adicionais

| Metodo | Rota | Finalidade |
| --- | --- | --- |
| `POST` | `/upload-xls/` | Receber arquivo XLS ou CSV |
| `GET` | `/lista-usuarios/` | Listar usuarios |
| `POST` | `/alterar-status-usuario/{matricula}/` | Ativar ou desativar usuario (`esta_ativo`: booleano) |
| `PATCH` | `/desativar-apontamento/{id}/` | Alterar apontamento |
| `POST` | `/buscar-registro/` | Solicitar busca de registros |
| `GET` | `/usuarios-ativos/` | Listar usuarios ativos |
| `GET` | `/emails/` | Eventos de notificacao por SSE |
| `GET` | `/lista-emails/` | Listar e-mails cadastrados |
| `PATCH` | `/desativar-emails/{id}/` | Desativar e-mail |
| `POST` | `/cadastrar-email/` | Cadastrar e-mail |
| `POST` | `/registrar-email/` | Registrar e-mail |
| `GET` | `/receber-resposta/` | Eventos SSE das respostas do RPA |
| `POST` | `/verificar-id/{id}/` | Verificar processamento do usuario |
| `GET` | `/ultima-resposta/` | Consultar a ultima resposta do RPA |

A rota `/authorize/` fica no projeto principal e e usada para autorizacao. O endpoint administrativo do Django fica em `/admin/`.

## Fluxo de upload e processamento

1. O frontend envia um arquivo para `/api/upload-xls/`.
2. O backend cria um registro de `Processamento` e agenda uma tarefa Celery na fila `fila_rapida`.
3. O arquivo e lido com Pandas: XLS com OpenPyXL ou CSV separado por `;`.
4. Cada linha e associada a um usuario e transformada em um registro `Acesso`.
5. Regras de horario, feriados, entrada/saida e inconsistencias atualizam o apontamento.
6. Os dados sao salvos no PostgreSQL e o status da tarefa e atualizado.
7. O frontend acompanha o processamento pelo endpoint SSE `/processamento/`.

## Integracao com users_service

O `users_service` envia os registros de identidade e permissao pela fila duravel `permissoes_usuario`. O SmartCard os grava em `PermissoesSistema`; o vinculo por matricula e nome consulta essa replica local. O processamento de XLS/CSV nao solicita listas de usuarios e nao armazena snapshots de usuarios no Redis.

## Integracao com o RPA

O endpoint `/buscar-registro/` publica uma solicitação no tópico MQTT `smartcard/rpa/buscar`. O RPA acessa o SESClient e envia os arquivos CSV pela fila AMQP `csvs` com Pika. Status, heartbeat e erros retornam pelos tópicos MQTT `smartcard/rpa/status`, `smartcard/rpa/heartbeat` e `smartcard/rpa/errors`; o módulo `receber_resposta.py` registra o status no Redis e persiste os erros recebidos.

No Compose, o backend conecta ao broker pelo serviço `rabbitmq` na porta MQTT `1883`. Configure `MQTT_USER` e `MQTT_PASSWORD` no `.env` da raiz para usar uma conta MQTT existente; se não forem definidos, o backend usa `RABBITMQ_USER` e `RABBITMQ_PASSWORD`. O `.env` do RPA Windows deve usar as mesmas credenciais MQTT e conectar ao host Docker pela porta `1883`. Crie uma conta com permissões nos tópicos MQTT necessários: o usuário padrão `guest` do RabbitMQ não pode ser usado por clientes remotos. O envio dos CSVs continua usando AMQP na porta `5672`.

A resposta final normalmente possui este formato:

```json
{
  "status": "finalizado",
  "quantidade": 42,
  "criado_em": "2026-09-02T12:00:00-03:00"
}
```

O frontend consulta essa resposta em `/ultima-resposta/` ou recebe a atualizacao pelo SSE `/receber-resposta/`.

## Validacao de acessos

O campo `apontamento` e usado para indicar o resultado da validacao. O valor padrao e `0`, e eventos fora das regras de acesso recebem `1`. Entre as verificacoes implementadas estao:

- Evento diferente de `Apontamento Normal`.
- Acesso ou saida de aluno fora do horario permitido.
- Acesso de aluno em fim de semana ou feriado fixo.
- Inconsistencias entre entradas e saidas.

Quando um uso indevido ocorre na data atual, o servico envia a notificacao ao webhook n8n e publica o evento no Redis. O webhook recebe um JSON com `assunto`, `mensagem` e `destinatarios`; o proprio workflow n8n deve enviar o e-mail.

## Configuracao

O servico le configuracoes de variaveis de ambiente e, no Docker, de arquivos montados em `/run/secrets/`. Os principais valores sao:

```env
DEBUG=True
DB_HOST=postgres
DB_PORT=5432
DB_NAME=postgres
DB_USER=postgres
POSTGRES_PASSWORD=postgres
JWT_ALGORITHM=HS256
N8N_WEBHOOK_URL=http://n8n:5678/webhook/SEU_CAMINHO
```

No Docker Compose, acesse o editor n8n em `http://localhost:5678` e copie o caminho da Production URL do nó Webhook. Para o backend, use `http://n8n:5678` como host, pois ele acessa o n8n pela rede Docker. Nao versione secrets reais. Em ambiente Docker, o `docker-compose.yml` da raiz fornece PostgreSQL, Redis e RabbitMQ.

## Execucao local

Na pasta `smartCard`:

```bash
python -m venv venv
venv\Scripts\activate       # Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 0.0.0.0:8080
```

Em Linux ou macOS, ative o ambiente com:

```bash
source venv/bin/activate
```

Para executar o worker Celery localmente:

```bash
celery -A core worker --pool=solo --concurrency=1 --loglevel=info -Q fila_rapida,fila_media,fila_pesada
```

A execucao local exige PostgreSQL, Redis e RabbitMQ acessiveis com os hosts e portas definidos nas variaveis de ambiente.

## Docker

O `docker/backend.Dockerfile` usa Python 3.12, instala `requirements.txt` e copia o projeto para `/app`. O script `init.sh` aguarda PostgreSQL, Redis e RabbitMQ, executa migrations, inicia o Django em `0.0.0.0:8080` e inicia o worker Celery.

A partir da raiz do repositorio:

```bash
docker compose up --build backend
```

Para subir toda a plataforma, incluindo frontend, `users_service` e dependencias:

```bash
docker compose up --build
```

O backend fica exposto diretamente em `http://localhost:8080`.

## Testes

Execute os testes Django com:

```bash
python manage.py test
```

Antes de executar, configure o banco de dados e os servicos externos exigidos pelo ambiente de teste.
