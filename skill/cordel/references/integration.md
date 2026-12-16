# Integração: branch, commits, pull request e review

Leia `integration` e `identifiers.stories` no `.cordel/project.json`. O modelo é sempre o
gitflow básico.

## Criar o branch

- `feature/<ID>-<slug>` a partir do branch de integração (`develop`) para trabalho novo;
- `hotfix/<ID>-<slug>` a partir do branch de produção (`main`) para correção urgente;
- `release/X.Y.Z` a partir de `develop` somente quando o responsável pedir uma release.

O `<ID>` é o da story, com o prefixo de `identifiers.stories`; o slug é opcional, em
minúsculas e com hífens. Não crie branch de trabalho sem story com
`gate: READY_TO_IMPLEMENT`: volte à preparação. Confirme o nome com
`scripts/cordel.py check-branch <projeto> <branch> --base <destino>`.

## Commitar

Use Conventional Commits: `<tipo>(<escopo>): <descrição no imperativo>`, com os tipos
`feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `build`, `ci` e `chore`. Acrescente o
rodapé `Refs: <ID>`. Mudança incompatível usa `!` após o tipo e o rodapé
`BREAKING CHANGE:`. Escreva a descrição no idioma de `project.docs_language`.

Faça commits pequenos e coerentes. Não commite segredos, arquivos de `.cordel/local/` nem
projeções geradas.

## Abrir o pull request

Só abra ou publique o PR quando o usuário pedir. Antes:

1. execute `scripts/cordel.py check <projeto>` até obter `GO`;
2. use título em Conventional Commits e destino permitido pelo gitflow
   (`feature` -> `develop`; `release` e `hotfix` -> `main` e depois `develop`);
3. preencha a descrição com story, gate e aprovação, critérios com evidências, impacto
   operacional, reviews necessários por papel e reconciliação. Use
   `.github/pull_request_template.md` quando existir;
4. separe entrega, dívida preexistente e decisões pendentes.

## Revisar um pull request

Revise por papel, conforme o pedido e `policies.approvals`:

- `dev`: correção, testes e aderência a specs e decisões;
- `qa`: se cada critério de aceite tem evidência confirmável e pertinente;
- `infra`: configuração, migração, rollback e impacto em ambientes;
- `product`: somente se o escopo mudou em relação à story.

Confirme evidências; não aceite alegação. Para cada problema bloqueante, diga o que falta
e qual evidência o resolveria. Escopo novo encontrado no review volta para a triagem.
Seu review é uma contribuição: não substitui a aprovação de um papel humano, e você não
aprova pull requests.

## Merge

O merge é executado por uma pessoa, nunca pelo agente, mesmo quando solicitado. Quando
pedirem o merge, verifique e informe se as aprovações exigidas existem e se `check` e
`check-branch` estão verdes, e indique a estratégia: squash em `feature/`; merge commit
em `release/` e `hotfix/`. Depois do merge feito pela pessoa, atualize a story para
`done` e prepare a sincronização de `main` em `develop` após release ou hotfix.
