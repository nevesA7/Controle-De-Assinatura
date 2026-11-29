# Checklist de entrega — Projeto 0

Marque cada item só depois de verificar. Cole o link da evidência ao lado.
Repositório: https://github.com/nevesA7/Controle-De-Assinatura
Aplicação: https://controle-de-assinatura.onrender.com

## Infraestrutura
- [x] `terraform apply` a partir de um repositório limpo cria banco, database e usuário
  - Evidência: Actions > Terraform - Apply, execução #3 (21/11) · <cole o link>
- [x] Nenhum valor fixo (token, senha, nome de projeto) nos arquivos `.tf`
  - Evidência: `terraform/*.tf` usa só variáveis e secrets · <cole o link>
- [x] Outputs de senha e URI marcados como `sensitive`
  - Evidência: log do apply #4 mostra `app_db_uri = <sensitive>` · <cole o link>
- [x] `terraform destroy` remove tudo o que foi criado
  - Evidência: Actions > Terraform - Destroy, `Destroy complete! Resources: 3 destroyed.` · <cole o link>

## Pipeline
- [x] Todo push roda `fmt -check` e `validate` (terraform-validate.yml) e todo pull request que altera `terraform/` roda também o `plan`
  - Evidência: PR #1 com os checks verdes e o plano no resumo · <cole o link>
- [x] O `apply` só roda na `main` e só depois da aprovação de um revisor, que lê o plano antes
  - Evidência: Terraform - Apply #4, quadro "Deployment protection rules" com a aprovação · <cole o link>
- [x] O state persiste: duas execuções seguidas do `apply` não dão erro nem recriam o banco
  - Evidência: apply #4, `Apply complete! Resources: 0 added, 0 changed, 0 destroyed.` · <cole o link>

## Aplicação
- [x] A URL pública abre e permite criar, listar, editar e excluir
  - Evidência: print da página com registros · <cole o link ou o print>
- [ ] Os dados continuam lá depois de reiniciar a aplicação
  - Evidência: print antes e depois do reinício no Render · <pendente>
- [x] `/healthz` responde 200 com banco ativo e 503 sem conexão
  - Evidência: 200 no print do `/healthz`; 503 no teste `test_healthz_sem_banco` do job `test` · <cole o link>
- [x] O deploy só passa quando o `/healthz` mostra o commit do push (veja o log do job)
  - Evidência: App - Testes e deploy #3, "Aplicação saudável, rodando o commit 4e13806..." · <cole o link>

## Segurança e custo
- [x] Todos os serviços usam plano gratuito, sem cartão cadastrado
- [x] Nenhum segredo no histórico do Git (se houve, o token foi revogado)

## Documentação
- [x] O README permite a outra equipe reproduzir o projeto em menos de 1 hora
- [x] O ADR-001 compara pelo menos duas alternativas e justifica a escolha
- [x] O diagrama (imagem no README, `docs/arquitetura.png`) mostra GitHub, Actions, Aiven, Render e o caminho dos segredos
