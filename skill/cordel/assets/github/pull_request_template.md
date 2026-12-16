<!--
Título no formato Conventional Commits, por exemplo:
feat(pedidos): avisar quando a solicitação for aprovada
Branch: feature/STORY-000-slug -> develop | release/X.Y.Z -> main | hotfix/STORY-000-slug -> main
-->

## Origem e unidade de trabalho

- Story/spec: `STORY-` / `SPEC-`
- Origem (necessidade, requisito, chamado):
- Gate registrado na story: `READY_TO_IMPLEMENT`
- Aprovação do gate (papel `policies.approvals.ready` e responsável):

## O que muda

Resumo da mudança e do que fica fora do escopo.

## Critérios de aceite e evidências

| Critério | Evidência (`path:line`, URL com revisão, execução de teste) |
|---|---|
| AC-1 | |

## Impacto operacional

Configuração, migração de dados, rollback e dependências. Escreva "nenhum" quando não houver.

## Reviews necessários

- [ ] dev: código e testes;
- [ ] qa: evidência de cada critério de aceite;
- [ ] infra: impacto operacional e rollback, quando aplicável;
- [ ] product: somente se o escopo mudou.

## Reconciliação

- [ ] contexto AS-IS atualizado com o comportamento entregue;
- [ ] story, spec e decisões atualizadas;
- [ ] `cordel.py check` e `cordel.py check-branch` retornaram `GO`;
- [ ] dívida preexistente e decisões pendentes separadas da entrega.
