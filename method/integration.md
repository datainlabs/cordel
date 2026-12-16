# Integração: branches, commits, pull requests e reviews

Este documento descreve como uma unidade de trabalho chega ao código compartilhado. A
decisão está registrada em
[`ADR-002`](../source/decisions/ADR-002-gitflow-integration.md).

## Gitflow básico

O Cordel adota somente o gitflow básico. Os nomes dos branches permanentes são
declarados em `integration` no `.cordel/project.json`:

```json
"integration": {"production_branch": "main", "integration_branch": "develop"}
```

| Branch | Sai de | Volta para | Nome |
|---|---|---|---|
| `feature` | `develop` | `develop` | `feature/STORY-042-aviso-aprovacao` |
| `release` | `develop` | `main` e `develop` | `release/1.4.0` |
| `hotfix` | `main` | `main` e `develop` | `hotfix/STORY-051-corrige-calculo` |

- `main` contém somente o que está ou vai imediatamente para produção; cada merge em
  `main` recebe uma tag de versão.
- `develop` integra as features concluídas para a próxima release.
- `develop` nunca é integrado diretamente em `main`: a passagem é sempre por `release/`.
- Depois de um release ou hotfix, `main` é sincronizado de volta em `develop`.

### ID da story no branch

Branches `feature/` e `hotfix/` seguem `<tipo>/<ID>-<slug>`:

- o ID usa um prefixo de `identifiers.stories` (por exemplo `STORY-042`, ou `PROJ-123`
  quando o tracker é a autoridade);
- o slug é opcional, em minúsculas, com palavras separadas por hífen;
- o branch nasce de uma story com `gate: READY_TO_IMPLEMENT`. Um trabalho sem story volta
  para a triagem antes de ganhar branch.

Valide o nome e o destino com:

```bash
python cordel.py check-branch <projeto> feature/STORY-042-aviso-aprovacao --base develop
```

## Commits: Conventional Commits

Commits e títulos de PR seguem [Conventional Commits](https://www.conventionalcommits.org/):

```text
<tipo>(<escopo opcional>): <descrição no imperativo>

<corpo opcional: o porquê da mudança>

Refs: STORY-042
```

| Tipo | Uso |
|---|---|
| `feat` | comportamento novo |
| `fix` | correção de defeito |
| `docs` | somente documentação |
| `test` | somente testes |
| `refactor` | mudança interna sem alterar comportamento |
| `perf` | desempenho |
| `build` / `ci` | build, dependências e pipelines |
| `chore` | manutenção sem efeito no produto |

Uma mudança incompatível usa `!` após o tipo (`feat!:`) e o rodapé `BREAKING CHANGE:`.
A descrição segue o idioma de `project.docs_language`; tipos e rodapés não são traduzidos.

## Abertura do pull request

O PR é o ponto em que a cadeia do Cordel é verificada por outras pessoas. Antes de abrir:

1. a story tem `gate: READY_TO_IMPLEMENT`, aprovado pelo papel de `policies.approvals.ready`;
2. o título segue Conventional Commits e o branch passa em `check-branch`;
3. cada critério de aceite aponta para uma evidência confirmável;
4. o contexto AS-IS, a story, a spec e as decisões foram reconciliados;
5. `cordel.py check` retorna `GO`;
6. a descrição separa entrega, dívida preexistente e decisões pendentes.

Mantenha o PR pequeno: uma story por PR. Use PR em rascunho (draft) para pedir opinião
antes de completar a cadeia.

Em projetos no GitHub, `init --github` cria `.github/pull_request_template.md` com essas
seções.

## Review por papel

O review confirma evidência; não aceita alegação. Cada papel olha o que é seu:

| Papel | Verifica |
|---|---|
| `dev` | correção, legibilidade, testes e aderência às decisões e specs |
| `qa` | se a evidência demonstra cada critério de aceite |
| `infra` | configuração, migração, rollback, observabilidade e impacto em ambientes |
| `product` | somente quando o escopo mudou em relação à story aprovada |

- Escopo novo descoberto no review volta para a triagem; não é absorvido pelo PR.
- Comentário bloqueante diz o que falta e qual evidência resolveria.
- Review feito por agente de IA ajuda a encontrar problemas, mas não substitui a aprovação
  de um papel humano.
- Quem escreveu a mudança não aprova o próprio PR.

## Merge

- Merge somente com as aprovações dos papéis exigidos e com `check` e `check-branch`
  verdes no CI.
- Prefira squash merge em `feature/`, mantendo o título do PR como mensagem do commit.
- Use merge commit em `release/` e `hotfix/`, preservando o histórico integrado.
- Depois do merge, apague o branch de trabalho e atualize a story para `done`.

## CI

Veja [`example/ci/cordel-check.yml`](../example/ci/cordel-check.yml). O nome do branch
chega ao script por variável de ambiente: interpolar `${{ github.head_ref }}` direto no
shell permite injeção de comandos por um nome de branch malicioso.
