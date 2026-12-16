# Conhecimento crescente e colaboração em equipe

## Cordel, adaptador e conhecimento

O Cordel é instalado como skill ou pacote. Um projeto único pode manter o adaptador e o
conhecimento que acompanha seu código em `.cordel/`. Em monorepos ou workspaces com
demandas transversais, a `.cordel/` pode ficar na raiz comum e governar vários
repositórios declarados em `project.repositories`:

```text
.cordel/
├── project.json
├── index.md
├── product/       # contexto e decisões canônicas
├── work/          # necessidades, stories, specs e análises ativas
├── evidence/      # provas endereçáveis
├── archive/       # artefatos encerrados ou substituídos
├── generated/     # projeções regeneráveis; ignoradas pelo Git
└── local/         # contexto pessoal; ignorado pelo Git
```

Não copie a implementação completa do Cordel para cada serviço. `cordel_version` registra
a versão esperada e permite evoluir o pacote separadamente dos projetos consumidores.
Também não duplique uma demanda transversal nas `.cordel/` de vários serviços: escolha
uma autoridade agregadora e vincule as evidências locais pelos caminhos dos repositórios.

Configurações aninhadas formam uma relação top-down. A agregadora pode referenciar os
repositórios que governa, mas uma configuração interna não pode depender por caminho de
arquivos da agregadora. Cada raiz Cordel confina suas próprias fontes e artefatos locais,
de modo que o repositório interno possa ser clonado e validado isoladamente.

## Ciclo de vida documental

- **Ativo:** unidade de trabalho em andamento, mantida em `work/`.
- **Canônico:** conhecimento atual e durável sobre o produto, mantido em `product/`.
- **Histórico:** registro encerrado ou substituído, movido para `archive/` sem reescrever o passado.
- **Gerado:** índice, matriz ou dashboard recalculável, mantido em `generated/`.
- **Local:** notas pessoais e contexto temporário que não podem sustentar decisões do time.

Prefira um arquivo pequeno por identificador, como `SPEC-042.md` ou `ADR-008.md`. Use
frontmatter com `id`, `status`, `owners`, `scope`, `updated` e `supersedes` quando
aplicável. `.cordel/index.md` deve apontar para as fontes relevantes, não duplicá-las.
O agente lê primeiro o índice e carrega documentos sob demanda.

## Modelo federado de fontes

Mantenha perto do código o contexto AS-IS, decisões locais, contratos, specs e evidências
do serviço. Requisitos de negócio, decisões entre serviços e andamento podem continuar em
sistemas especializados. Registre cada fonte em `project.json` com:

```json
{
  "kind": "url",
  "location": "https://tracker.example.com/project",
  "owner": "product-team",
  "scope": "pedidos"
}
```

Uma fonte `path` é validada dentro da raiz que contém a `.cordel/` da configuração
corrente, mesmo quando ela está aninhada em um workspace maior. Uma fonte `url` permanece
sob autoridade do sistema e responsável declarados. MCP pode oferecer acesso à fonte
externa, mas é um mecanismo de integração, não uma nova fonte da verdade.

## Idioma, papéis e aprovações

Equipes em países diferentes compartilham o [vocabulário canônico](vocabulary.md) em
inglês: gates, status, estados e chaves de configuração não são traduzidos. O conteúdo dos
artefatos segue `project.docs_language`; escolha um único idioma por projeto para que
revisores e agentes leiam o mesmo acervo.

Declare em `roles` quem responde por cada disciplina e, em `policies.approvals`, qual papel
aprova cada decisão:

```json
"roles": {
  "product": ["product-team"],
  "dev": ["service-team"],
  "qa": ["qa-team"],
  "infra": ["platform-team"]
},
"policies": {
  "approvals": {"scope": "product", "ready": ["dev", "qa"], "verified": "qa"}
}
```

- `scope`: autoriza escopo novo a partir de uma necessidade;
- `ready`: aceita o gate `READY_TO_IMPLEMENT` registrado na story;
- `verified`: aceita a evidência final e fecha a unidade como `verified`.

Papéis adicionais, como `security` ou `data`, podem ser declarados pelo projeto. O gate
registrado no frontmatter da story permite a passagem assíncrona entre pessoas e fusos
horários: quem assume o trabalho lê o estado no artefato, não numa conversa.

## Validação contínua

`cordel.py check` valida a configuração e os artefatos das fontes `path` e do arquivo
histórico:

- frontmatter presente e com `id`, `title`, `status`, `owners` e `updated`;
- prefixo do `id` declarado em `identifiers` e identificador único em todo o acervo;
- status válido para o tipo de artefato e `updated` no formato `AAAA-MM-DD`;
- story com `gate` válido, e `READY_TO_IMPLEMENT` quando o status for `ready`,
  `in-progress` ou `done`;
- vínculos (`supersedes`, `story`, `needs`, `specs`, `decisions`) apontando para
  artefatos existentes. Referências a fontes `url` não são verificadas, e requisitos não
  encontrados geram aviso, pois costumam viver num documento único.

Execute `check` no CI de cada pull request; veja
[`example/ci/cordel-check.yml`](../example/ci/cordel-check.yml). Branches, commits, pull
requests e reviews seguem [`integration.md`](integration.md); `init --github` cria o
template de pull request no projeto.

### Identificadores sem colisão

Duas pessoas podem criar `STORY-042` ao mesmo tempo em branches diferentes. O `check` no CI
detecta o identificador duplicado no resultado do merge e bloqueia o segundo pull request,
que deve renumerar o artefato. Quando o projeto usa um tracker como autoridade de
necessidades ou stories, declare a fonte como `url` e reutilize o identificador do tracker
em vez de numerar localmente.

## Política para times

- Revise por pull request todo conhecimento que precisa evoluir com o código.
- Não promova conversa, resumo de agente ou nota em `local/` diretamente a fato canônico.
- Registre responsável e escopo para evitar documentos sem manutenção.
- Substitua decisões com novo artefato e vínculo `supersedes`; não apague o histórico.
- Não carregue todo o acervo no contexto do agente: selecione por demanda e escopo.
- Nunca registre segredos, tokens ou dados pessoais no adaptador versionado.
