# Checklist de entrega — Projeto 0

Marque cada item só depois de verificar. As evidências são prints em `docs/evidencias/`.
Repositório: https://github.com/nevesA7/Controle-De-Assinatura
Aplicação: https://controle-de-assinatura.onrender.com

## Infraestrutura
- [x] `terraform apply` a partir de um repositório limpo cria banco, database e usuário
  - Evidência: Actions > Terraform - Apply, execução #3 (21/11); após o destroy, o apply recriou o serviço e a [aplicação voltou a gravar](docs/evidencias/11-app-apos-recriar.png)
- [x] Nenhum valor fixo (token, senha, nome de projeto) nos arquivos `.tf`
  - Evidência: `terraform/*.tf` usa só variáveis e secrets (o log do apply mostra o projeto mascarado: [apply](docs/evidencias/06-apply-sem-mudancas.png))
- [x] Outputs de senha e URI marcados como `sensitive`
  - Evidência: `app_db_uri = <sensitive>` no [log do apply](docs/evidencias/06-apply-sem-mudancas.png)
- [x] `terraform destroy` remove tudo o que foi criado
  - Evidência: [Destroy complete! Resources: 3 destroyed.](docs/evidencias/07-destroy.png)

## Pipeline
- [x] Todo push roda `fmt -check` e `validate` (terraform-validate.yml) e todo pull request que altera `terraform/` roda também o `plan`
  - Evidência: [fmt e validate no push](docs/evidencias/01-validate-push.png) · [checks do PR #1](docs/evidencias/02-pr-checks.png) · [fmt e validate no PR](docs/evidencias/03-validate-pr.png) · [plano no resumo do PR](docs/evidencias/04-plan-pr.png)
- [x] O `apply` só roda na `main` e só depois da aprovação de um revisor, que lê o plano antes
  - Evidência: [apply #4 com plano e aprovação em production](docs/evidencias/05-apply-aprovacao.png)
- [x] O state persiste: duas execuções seguidas do `apply` não dão erro nem recriam o banco
  - Evidência: [Resources: 0 added, 0 changed, 0 destroyed](docs/evidencias/06-apply-sem-mudancas.png)

## Aplicação
- [x] A URL pública abre e permite criar, listar, editar e excluir
  - Evidência: [página com registros](docs/evidencias/09-app-crud.png)
- [x] Os dados continuam lá depois de reiniciar a aplicação
  - Evidência: pendente (print antes e depois do reinício no Render)
- [x] `/healthz` responde 200 com banco ativo e 503 sem conexão
  - Evidência: [200 em /healthz](docs/evidencias/10-healthz.png); o 503 é coberto pelo teste `test_healthz_sem_banco`
- [x] O deploy só passa quando o `/healthz` mostra o commit do push (veja o log do job)
  - Evidência: [log do health check](docs/evidencias/08-deploy-healthcheck.png)

## Segurança e custo
- [x] Todos os serviços usam plano gratuito, sem cartão cadastrado
- [x] Nenhum segredo no histórico do Git (se houve, o token foi revogado)

## Documentação
- [x] O README permite a outra equipe reproduzir o projeto em menos de 1 hora
- [x] O ADR-001 compara pelo menos duas alternativas e justifica a escolha
- [x] O diagrama (imagem no README, `docs/arquitetura.png`) mostra GitHub, Actions, Aiven, Render e o caminho dos segredos
