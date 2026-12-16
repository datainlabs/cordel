# Modelo portátil de rastreabilidade

## Relações

```text
origem -> necessidade/requisito -> story -> spec -> código/teste -> evidência
```

Cada relação deve indicar se é declarada ou inferida. Citação em texto não equivale a um
vínculo formal, e vínculo formal com uma story não equivale a prova técnica.

## Estados sugeridos

| Estado | Significado |
|---|---|
| `not-analyzed` | Nenhuma verificação técnica suficiente foi registrada |
| `asis-confirmed` | O comportamento atual foi descrito com evidência |
| `gap-confirmed` | A ausência foi investigada e revisada |
| `planned` | Existe unidade de trabalho autorizada ainda não iniciada |
| `in-progress` | Existe trabalho ativo |
| `implemented` | Trabalho foi concluído, mas a prova final é insuficiente |
| `verified` | Evidência atual e confirmável sustenta o comportamento |
| `not-applicable` | Decisão humana registrou que verificação técnica não se aplica |
| `superseded` | Outro artefato ou decisão tomou seu lugar |

Os identificadores fazem parte do [vocabulário canônico](vocabulary.md) e não mudam com o
idioma do projeto. A exibição pode ser traduzida, desde que preserve a distinção entre
planejamento, implementação declarada e comportamento verificado.

## Evidência suficiente

Uma evidência é adequada quando:

1. pode ser localizada no estado atual do projeto;
2. está no lugar canônico da afirmação;
3. demonstra especificamente o fato alegado;
4. registra data ou revisão quando puder envelhecer;
5. distingue ausência comprovada de busca incompleta.

O formato padrão para código é `caminho/arquivo.ext:linha`. Projetos podem declarar outro
formato desde que continue sendo confirmável.
