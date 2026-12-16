---
id: ADR-001
title: "Vocabulário canônico em inglês e idioma de trabalho por projeto"
status: accepted
owners: ["Joao Santana"]
scope: "núcleo do método, schema e skill"
updated: 2026-12-16
supersedes: []
---

# ADR-001 — Vocabulário canônico em inglês e idioma de trabalho por projeto

- **Decisores:** autor do Cordel
- **Entradas:** diagnóstico de adoção em equipes multinacionais e multidisciplinares
  (dev, infra, QA), `method/project.schema.json` v3, templates e workflows da skill

## Contexto

O Cordel nasceu do uso individual e foi escrito inteiramente em português. A DataInLabs
quer adotá-lo em equipes com pessoas em países diferentes. O schema v3 já misturava
idiomas: as chaves (`sources`, `storage`, `policies`, `owners`) estavam em inglês, e os
gates (`PRONTO PARA IMPLEMENTAR`), os estados (`nao-analisado`) e os nomes de templates e
workflows (`necessidade.md`, `triagem.md`) estavam em português.

Os termos lidos por máquinas viram contrato com CI, dashboards e integrações. Se o termo
variar conforme o idioma de quem escreve, a automação quebra, e uma tradução posterior
exigiria migrar todos os projetos consumidores.

## Decisão

Separar três camadas:

1. **Vocabulário canônico**: identificadores de gate, status, estados, vereditos, papéis,
   chaves de configuração e de frontmatter, e nomes de arquivos de templates e workflows.
   Fica em inglês e é fixo. A fonte única é [`method/vocabulary.md`](../../method/vocabulary.md).
2. **Documentação do método**: hoje em português. A tradução para inglês (como fonte) e
   espanhol fica para uma fase posterior, a partir do vocabulário canônico.
3. **Conteúdo dos artefatos**: segue o idioma de trabalho de cada projeto, declarado em
   `project.docs_language` (tag BCP 47, como `pt-BR`, `en` ou `es`).

A mudança é incompatível e introduz o schema v4. O comando `cordel.py migrate` converte
configurações v3, e `check` recusa o v3 com a instrução de migração.

## Alternativas consideradas

| Alternativa | Motivo da rejeição |
|---|---|
| Manter tudo em português | impede a leitura e a automação por equipes fora do Brasil |
| Traduzir tudo, inclusive identificadores, por projeto | quebra CI e integrações entre projetos com idiomas diferentes |
| Inglês em tudo, inclusive artefatos | impõe barreira a squads locais e a clientes que escrevem em português ou espanhol |

## Consequências

- Gates passam a ser `BLOCKED`, `READY_TO_SPECIFY` e `READY_TO_IMPLEMENT`.
- Templates e workflows foram renomeados (`need.md`, `analysis.md`, `triage.md`,
  `investigation.md`, `preparation.md`, `traceability.md`, `closing.md`).
- Projetos v3 precisam executar `migrate`. Templates antigos copiados para
  `.cordel/templates/` continuam no projeto até serem removidos manualmente.
- Até a tradução da documentação, pessoas que não leem português dependem do vocabulário
  canônico e de tradução assistida.

## Pendências

- Traduzir `method/`, `SKILL.md` e `references/` para inglês e espanhol (fase 4).
