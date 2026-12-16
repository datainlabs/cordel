<!-- cordel:start -->
## Cordel

Este workspace usa o Cordel para engenharia orientada por contexto, especificações e
evidências. Use a skill `$cordel` ao classificar demandas, investigar comportamento,
planejar ou implementar mudanças e reconciliar a entrega.

Antes de alterar código, leia `.cordel/project.json` e `.cordel/index.md`, confirme o
AS-IS com evidências e declare o gate `BLOCKED`, `READY_TO_SPECIFY` ou
`READY_TO_IMPLEMENT`. Necessidade não é autorização e alegação não é prova.

Branches seguem o gitflow (`feature/<ID da story>-<slug>`, `hotfix/<ID>-<slug>`,
`release/X.Y.Z`); commits e títulos de PR seguem Conventional Commits com `Refs: <ID>`.
Pull requests ligam cada critério de aceite a uma evidência e dependem do review dos
papéis definidos em `policies.approvals`.
<!-- cordel:end -->
