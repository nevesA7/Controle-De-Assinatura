# Projeto 0 — Controle de assinaturas (PostgreSQL na Aiven + Terraform)

Aplicação CRUD de assinaturas (serviço, categoria, valor mensal, dia da cobrança e status) sobre um PostgreSQL gerenciado na Aiven. A tela principal mostra o total mensal das assinaturas ativas. Rotas: `/` (lista e cadastro), `/api/assinaturas` (JSON) e `/healthz` (200 com banco ativo, 503 sem conexão).

**Equipe:** Adriano Neves, Erica Mendonça, Thiago Oliveira · **Entrega:** 04/12/2026
**URL pública (Render):** https://controle-de-assinatura.onrender.com

Tudo roda pelo navegador: o código é editado no GitHub e o Terraform roda no
GitHub Actions. Nada é instalado no computador. O enunciado, a rubrica e o
roteiro semanal estão no documento do projeto, fornecido pelo professor.

## Arquitetura

![Diagrama de arquitetura](docs/arquitetura.png)

O mesmo diagrama em texto (Mermaid) e a tabela do caminho dos segredos estão em
[`docs/arquitetura.md`](docs/arquitetura.md). A decisão de usar PostgreSQL
gerenciado está em [`docs/adr-001.md`](docs/adr-001.md).

## O que há aqui

```
.
├── terraform/                 # Infraestrutura na Aiven
│   ├── main.tf                # provider, serviço PostgreSQL, database e usuário
│   ├── variables.tf           # entradas (sem valores sensíveis)
│   ├── outputs.tf             # saídas (a URI é sensível)
│   └── backend.tf             # state remoto (veja a seção "State remoto")
├── app/                       # Aplicação Flask (CRUD) e testes
│   ├── app.py  db.py          # rotas e acesso ao banco
│   ├── templates/  static/
│   ├── tests/test_app.py
│   ├── Dockerfile  .dockerignore  .env.example
│   ├── requirements.txt       # dependências do app (vão para a imagem)
│   └── requirements-dev.txt   # pytest e flake8 (só para testes e lint)
├── .github/workflows/
│   ├── terraform-validate.yml # todo push: fmt -check e validate
│   ├── terraform-plan.yml     # pull request: fmt, validate, plan
│   ├── terraform-apply.yml    # main: plan, depois apply só após aprovação
│   ├── terraform-destroy.yml  # manual: remove tudo
│   └── app-ci-cd.yml          # testes, deploy no Render, health check
├── docs/
│   ├── adr-001.md             # ADR-001: por que PostgreSQL gerenciado na Aiven
│   ├── arquitetura.md         # diagrama em texto (Mermaid) e caminho dos segredos
│   └── arquitetura.png        # diagrama em imagem (usado neste README)
└── CHECKLIST.md               # critérios de aceite para marcar antes de entregar
```

## Passo a passo

### 1. Criar o repositório da equipe
Na página do repositório-modelo, clique em **Use this template → Create a new
repository**. Prefira repositório **público**: o *Required reviewers* dos
Environments (passo 5) só funciona em repositório privado nos planos pagos, e
repositórios públicos não têm limite de minutos do Actions.

### 2. Aiven: conta, projeto e token
1. Crie a conta em [aiven.io](https://aiven.io) e um **Project**. Anote o nome.
2. Em **User information → Authentication tokens**, gere um **API token**.
3. Descubra os valores exatos que o Terraform vai usar: na tela de criar
   serviço PostgreSQL, anote o **nome do plano gratuito** e o **nome da
   nuvem/região** (por exemplo `google-southamerica-east1`). Não confirme a
   criação por lá; o Terraform fará isso.

### 3. State remoto (GitLab, conta gratuita)
O state do Terraform precisa sobreviver entre as execuções do pipeline. Sem
isso, o segundo `apply` tenta recriar o banco e falha. Este modelo usa o
estado gerenciado do GitLab (o professor pode indicar outro backend; nesse
caso, só `terraform/backend.tf` e as variáveis `TF_HTTP_*` dos workflows mudam).

1. Crie uma conta em [gitlab.com](https://gitlab.com) e um projeto vazio
   (**New project → Create blank project**). Anote o **Project ID**
   (Settings → General).
2. Em **User settings → Access tokens**, crie um token com o escopo `api`.
3. Monte o endereço do state (o último trecho é um nome livre, por exemplo
   `equipe-01`):
   `https://gitlab.com/api/v4/projects/<PROJECT_ID>/terraform/state/equipe-01`

### 4. Secrets e variáveis no GitHub
Em **Settings → Secrets and variables → Actions**:

**Aba Secrets**

| Secret | Valor |
|---|---|
| `AIVEN_API_TOKEN` | Token da Aiven (passo 2) |
| `AIVEN_PROJECT` | Nome do projeto na Aiven |
| `TF_STATE_ADDRESS` | Endereço do state (passo 3) |
| `TF_STATE_USERNAME` | Seu usuário do GitLab |
| `TF_STATE_PASSWORD` | O token do GitLab |
| `RENDER_DEPLOY_HOOK_URL` | Deploy hook do Render (passo 7) |
| `APP_HEALTHCHECK_URL` | URL pública do app, sem barra no fim (passo 7) |

**Aba Variables** (não são sensíveis)

| Variable | Valor |
|---|---|
| `PG_PLAN` | Nome do plano **gratuito** do PostgreSQL (passo 2) |
| `CLOUD_NAME` | Nuvem/região (passo 2) |
| `SERVICE_NAME` | `equipe-<número>-pg`, por exemplo `equipe-01-pg` |

### 5. Environment com aprovação
Em **Settings → Environments → New environment**, crie `production` e marque
**Required reviewers** com pelo menos um colega. É isso que impede o `apply`
de rodar sem aprovação.

### 6. Criar o banco
1. Aba **Actions → Terraform - Apply (main, com aprovação) → Run workflow**.
2. Aprove o job quando o GitHub pedir (botão **Review deployments**).
3. Acompanhe o resultado e confira o serviço no console da Aiven. Esse é o
   **checkpoint 1**: tire um print do console e guarde o link da execução.

### 7. Publicar a aplicação no Render
1. Crie conta em [render.com](https://render.com).
2. **New → Web Service**, aponte para o repositório, **Language: Docker**,
   **Root Directory: `app`**.
3. Em **Environment**, crie `AIVEN_DB_URL`. Copie a URI do serviço no console
   da Aiven (Overview → Service URI) e troque `defaultdb` por `appdb`
   (o valor da variável `database_name`).
4. Em **Settings**, informe **Health Check Path: `/healthz`** e desative o
   **Auto-Deploy** (o deploy passa a ser feito pelo pipeline).
5. Copie o **Deploy Hook** e cole no secret `RENDER_DEPLOY_HOOK_URL`; cole a
   URL pública do serviço em `APP_HEALTHCHECK_URL`.

### 8. Trabalhar com pull requests
- Todo push (qualquer branch) roda o workflow **Terraform - fmt e validate**.
- Mudanças em `terraform/**`: abra um pull request. O workflow **Terraform -
  Plan** roda `fmt`, `validate` e `plan`, e mostra o plano no resumo da
  execução. Depois do merge na `main`, o **Apply** roda o plano primeiro (o
  revisor lê no resumo da execução) e só então pede aprovação para aplicar.
- Mudanças em `app/**`: o workflow **App - Testes e deploy** sobe um PostgreSQL
  de teste, roda lint e testes e, na `main`, faz o deploy e o health check. O
  health check confere o commit: o `/healthz` devolve `version` (o Render
  define `RENDER_GIT_COMMIT` sozinho) e o pipeline só passa quando for o commit
  do push, para não aprovar a versão antiga que ainda está no ar.

### Rodar os testes na sua máquina (opcional)
Os testes **apagam a tabela `assinaturas`**, então usam `TEST_DATABASE_URL`,
nunca a `AIVEN_DB_URL`. Aponte para um PostgreSQL descartável:

```
cd app
pip install -r requirements-dev.txt
TEST_DATABASE_URL=postgres://usuario:senha@localhost:5432/teste pytest
flake8 . --max-line-length=100
```

Sem `TEST_DATABASE_URL`, os testes são pulados.

### 9. Destruir tudo (depois da nota)
**Actions → Terraform - Destroy (manual) → Run workflow**, digite `DESTRUIR`
e aprove. Teste isso antes da entrega para provar que funciona.

## O que foi adaptado em relação ao modelo

- **Tema:** controle de assinaturas (campos em `app/db.py`, validação em `app/app.py`, telas em `app/templates/` e testes em `app/tests/`).
- **Nome do serviço** (`SERVICE_NAME`) no padrão `equipe-<número>-pg` e database da aplicação.
- **Pipeline:** workflow extra que roda `fmt -check` e `validate` em todo push; o health check do deploy confere o commit em execução.
- **Documentação:** ADR-001 com alternativas comparadas e diagrama de arquitetura.

## Observações importantes

- **Usuário da aplicação:** no PostgreSQL 15 ou superior, um usuário novo não
  pode criar tabelas no schema `public`. Por isso a aplicação conecta com o
  usuário administrador do serviço (`avnadmin`), como na URI do passo 7. O
  usuário criado pelo Terraform (`aiven_pg_user`) serve para praticar gestão de
  acesso; conceder privilégios a ele é um desafio extra, que exige SQL
  (`GRANT`) além do Terraform.
- **Serviço gratuito desligado:** a Aiven pode desligar serviços gratuitos sem
  uso. Se o banco sumir, ligue-o de novo no console e repita o teste.
- **Segredo vazou?** Revogue o token na hora, gere outro e corrija o código.
  Nunca commite `.env`, `*.tfvars` ou state.

## Problemas comuns

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| A aba Actions não lista os workflows | Arquivos fora de `.github/workflows` ou repositório errado | Conferir o caminho e o repositório aberto |
| Execução em "Queued" por muito tempo | Fila do GitHub ou limite de minutos de repositório privado | Aguardar alguns minutos; se persistir, usar repositório público |
| `terraform init` falha no backend | Secret `TF_STATE_*` vazio ou token sem escopo `api` | Conferir o endereço, o usuário e o token do GitLab |
| Erro de plano inválido | Nome do plano gratuito diferente | Copiar o nome exato do console para `PG_PLAN` |
| "Already exists" no `apply` | State não foi guardado | Revisar o passo 3 |
| O job de apply nunca começa | Aguardando aprovação do Environment | Abrir a execução e clicar em **Review deployments** |
| O app não conecta | URI incompleta ou com `defaultdb` | Usar a URI completa, com `appdb` e `sslmode=require` |

## Limitações conhecidas

- O app não tem login nem proteção CSRF: todos os visitantes veem e editam a
  mesma lista. É um protótipo; uma melhoria seria separar os dados por usuário.
- O app conecta como `avnadmin` (administrador) e o `aiven_pg_user` não é usado.
  Em produção, o certo seria um usuário com só os privilégios necessários.
- O state do Terraform guarda a senha do banco (mesmo com o output `sensitive`).
  Proteja o acesso ao projeto do GitLab.
- Dia de cobrança 29 a 31 não é ajustado para meses curtos; a tela só avisa.
- O Render gratuito "dorme" sem acesso e a primeira visita demora cerca
  de um minuto.
- A Aiven gratuita permite um PostgreSQL por conta e pode desligar o
  serviço por inatividade.
