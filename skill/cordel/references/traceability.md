# Verificação de rastreabilidade

## Ordem de leitura

1. fonte externa ou requisito integral;
2. contexto AS-IS equivalente;
3. necessidades, stories, specs e decisões relacionadas;
4. código, configuração, migrations, dados e testes;
5. evidência atual que demonstra cada condição.

## Vereditos sugeridos

- `verified`: todas as condições relevantes estão presentes e provadas;
- `partial`: parte das condições está presente; liste existente e ausente;
- `divergent`: a implementação existe, mas difere da fonte esperada;
- `not-started`: a busca delimitada não encontrou implementação;
- `not-traceable`: o texto não permite uma verificação objetiva.

Matriz ou dashboard ajudam a localizar relações, mas não decidem implementação. Uma story
declara intenção/trabalho; só evidência técnica atual sustenta `verified`.

Ao descobrir uma regra durável ausente, atualize a fonte AS-IS. Ao descobrir uma lacuna não
coberta, volte à triagem em vez de inventar requisito.
