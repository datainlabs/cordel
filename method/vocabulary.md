# Vocabulário canônico

Termos lidos por scripts, CI, agentes e integrações usam identificadores fixos em inglês,
independentemente do idioma da equipe (ver
[`ADR-001`](../source/decisions/ADR-001-canonical-vocabulary-language.md)). A coluna de
exibição é apenas tradução; não grave o termo traduzido em frontmatter ou configuração.

O conteúdo dos artefatos segue o idioma de trabalho do projeto, declarado em
`project.docs_language` no `.cordel/project.json`.

## Gate de prontidão

| Identificador | Exibição (pt-BR) | Significado |
|---|---|---|
| `BLOCKED` | Bloqueado | falta origem, evidência, autorização ou decisão |
| `READY_TO_SPECIFY` | Pronto para especificar | trabalho válido, desenho incompleto |
| `READY_TO_IMPLEMENT` | Pronto para implementar | unidade verificável sem decisão bloqueante |

O gate é registrado no campo `gate` do frontmatter da story. Uma story com status
`ready`, `in-progress` ou `done` precisa de `gate: READY_TO_IMPLEMENT`.

## Status de artefatos

| Tipo | Status válidos |
|---|---|
| Necessidade (`needs`) | `open`, `accepted`, `rejected`, `superseded` |
| Story (`stories`) | `draft`, `ready`, `in-progress`, `done`, `cancelled`, `superseded` |
| Spec (`specs`) | `draft`, `approved`, `superseded` |
| Decisão (`decisions`) | `proposed`, `accepted`, `rejected`, `superseded` |
| Análise (`analyses`) | `active`, `closed`, `superseded` |

Requisitos (`requirements`) usam os status definidos pela autoridade que os mantém.

## Estados de rastreabilidade

| Identificador | Exibição (pt-BR) |
|---|---|
| `not-analyzed` | não analisado |
| `asis-confirmed` | AS-IS confirmado |
| `gap-confirmed` | lacuna confirmada |
| `planned` | planejado |
| `in-progress` | em implementação |
| `implemented` | implementado |
| `verified` | verificado |
| `not-applicable` | não aplicável |
| `superseded` | substituído |

## Vereditos de verificação

| Identificador | Exibição (pt-BR) |
|---|---|
| `verified` | verificado |
| `partial` | parcial |
| `divergent` | divergente |
| `not-started` | não iniciado |
| `not-traceable` | não rastreável |

## Branches e commits

Tipos de branch do gitflow: `feature`, `release` e `hotfix`, além dos branches
permanentes declarados em `integration` (`main` e `develop` por padrão). Tipos de commit
seguem Conventional Commits: `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `build`,
`ci` e `chore`. Detalhes em [`integration.md`](integration.md).

## Papéis e aprovações

Papéis são declarados pelo projeto em `roles`; os nomes sugeridos são `product`, `dev`,
`qa` e `infra`. `policies.approvals` liga cada aprovação a um ou mais papéis:

| Aprovação | Momento |
|---|---|
| `scope` | autorizar escopo novo a partir de uma necessidade |
| `ready` | aceitar o gate `READY_TO_IMPLEMENT` de uma story |
| `verified` | aceitar a evidência final e fechar a unidade como verificada |
