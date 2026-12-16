---
id: ADR-002
title: "Gitflow, branches com ID da story e Conventional Commits"
status: accepted
owners: ["Joao Santana"]
scope: "núcleo do método, schema e skill"
updated: 2026-12-16
supersedes: []
---

# ADR-002 — Gitflow, branches com ID da story e Conventional Commits

- **Decisores:** autor do Cordel
- **Entradas:** adoção em equipes da DataInLabs (ADR-001), clientes com janelas de release
  controladas, como órgãos públicos e instituições financeiras

## Contexto

O Cordel liga origem, decisão, implementação e prova, mas não dizia como a mudança chega
ao código compartilhado. Cada equipe escolhia seu fluxo de branches, seu formato de
commits e seus critérios de review. Com pessoas em países e áreas diferentes, isso quebra
a rastreabilidade: um branch ou commit sem identificador não leva de volta à story, e um
PR aprovado sem evidência transforma alegação em entrega.

## Decisão

1. **Gitflow básico como único modelo suportado.** `feature/*` sai de `develop` e volta a
   ele; `release/X.Y.Z` sai de `develop` e é integrado em `main` e em `develop`;
   `hotfix/*` sai de `main` e é integrado em `main` e em `develop`. Os nomes de `main` e
   `develop` são configuráveis em `integration`.
2. **ID da story obrigatório nos branches de trabalho.** `feature/` e `hotfix/` usam
   `<tipo>/<ID>-<slug>`, com o prefixo de `identifiers.stories`. Um ID vindo de um tracker
   vale quando o prefixo dele está configurado.
3. **Conventional Commits** em commits e títulos de PR, com o ID da story no rodapé
   `Refs:`.
4. **O PR é o ponto de verificação da cadeia.** Ele referencia a story com gate
   `READY_TO_IMPLEMENT`, liga critérios a evidências e recebe review dos papéis de
   `policies.approvals`. O merge depende dessas aprovações e de `check` e `check-branch`
   verdes no CI.
5. **O template de PR para GitHub é opcional** (`init --github`), para não amarrar o
   núcleo a uma plataforma.

## Alternativas consideradas

| Alternativa | Motivo da rejeição |
|---|---|
| Trunk-based como padrão ou alternativa | decisão do autor: um único modelo reduz variação entre equipes e clientes |
| Deixar o fluxo inteiro para o adaptador | sem convenção comum, o `check-branch` e a rastreabilidade por branch não seriam possíveis |
| ID da story opcional no branch | perde o vínculo entre código e unidade de trabalho justamente onde o agente cria branches |
| Commits livres | impede gerar changelog e localizar mudanças por tipo e escopo |

## Consequências

- O schema v4 ganha a seção obrigatória `integration` (ainda não houve release do v4).
- Mudanças sem story, como ajustes de documentação ou dependências, precisam de uma story
  mínima para ter branch de trabalho.
- Projetos que hoje usam trunk-based não se encaixam no Cordel sem mudar o fluxo.
- O CI precisa passar o nome do branch por variável de ambiente, nunca interpolado
  direto no shell, para evitar injeção por nome de branch.

## Pendências

- Avaliar a validação automática das mensagens de commit, por exemplo com commitlint.
