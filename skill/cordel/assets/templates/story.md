---
id: STORY-000
title: "Título curto"
status: draft
gate: BLOCKED
owners: []
scope: ""
components: []
needs: []
requirements: []
updated: YYYY-MM-DD
supersedes: []
---

# STORY-000 — Título

## Contexto e origem

Explique por que o trabalho existe e cite o AS-IS com evidência.

## Objetivo

Descreva em uma frase o resultado observável.

## Escopo

- Item verificável.

## Fora do escopo

- Item que poderia ser confundido com esta entrega.

## Critérios de aceite

- **AC-1** — comportamento observável e testável.

## Impactos

Componentes, dados, estados, permissões, integrações e compatibilidade.

## Estratégia de prova

| Critério | Teste ou verificação | Evidência esperada |
|---|---|---|
| AC-1 | | |

## Dependências, riscos e decisões

Registre bloqueios e decisões humanas pendentes.

## Gate de entrada

- [ ] origem e classificação confirmadas;
- [ ] AS-IS possui evidência;
- [ ] autorização aplicável foi registrada;
- [ ] critérios e provas são objetivos;
- [ ] impactos foram avaliados;
- [ ] spec foi revisada quando necessária.

Registre a situação no campo `gate` do frontmatter: `BLOCKED`, `READY_TO_SPECIFY` ou
`READY_TO_IMPLEMENT`. Os status `ready`, `in-progress` e `done` exigem
`READY_TO_IMPLEMENT`; a aprovação cabe ao papel definido em `policies.approvals.ready`.
