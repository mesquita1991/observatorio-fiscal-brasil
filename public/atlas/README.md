# Atlas Histórico da Fazenda Brasileira

[Edição pública](https://mesquita1991.github.io/atlas-historico-fazenda-brasileira/)

# Atlas Histórico da Fazenda Brasileira — edição pública 2.0

Esta edição é uma adaptação web da edição local de 5/12/2026, reconstruída a partir da v1 e das evidências v2. Preserva os 191 registros originais, 16 eixos, 820 afirmações, 82 registros com fonte arquivística adicional, 52 grupos provisórios, 14 conjuntos estatísticos e 270 observações. 2.400 dos 3.056 campos temáticos estão pendentes. Os estados qualificam evidências, não pessoas. A cronologia nominal inicia em 1821; 1808 é marco institucional. Não há ranking político, nem atribuição causal de indicadores nacionais a titulares.

As 79 linhas do Caderno MAPA 9, pp. 195–197, mantêm conflitos de identidade e data em paralelo. O texto indexado foi consultado na edição local, sem certificação individual dos atos. A expansão preserva PNAD Contínua 2012–2025, IPCA histórico 1980–1994, dois recortes de dívida de dezembro de 2025 e dois índices encadeados de PIB. A fonte e a localização são conservadas por observação. Não houve nova consulta à API BCB nesta migração.

## Reprodução
Node.js, biblioteca padrão: `node build_v2.cjs`. A entrada `index_v1_original.html` é a edição-base; `evidencias_v2.json` preserva a transcrição. O código gera HTML, JSON e CSV. O PDF diagramado, a implementação Python original e o ZIP original permanecem no pacote local. O relatório-base textual está em relatorio.html; o localizador de página refere-se ao PDF original, não à paginação HTML. Esta adaptação não é cópia byte a byte do pacote original.

## Limitações
Auditoria ato a ato, reconciliação civil integral, cobertura histórica das demais séries e homologação no navegador continuam pendentes. Os 656 campos preenchidos medem cobertura, não qualidade pessoal.

## Fontes
- Arquivo Nacional — Caderno MAPA 9: https://mapa.arquivonacional.gov.br/images/publicacoes/CadernoMAPA9/files/assets/common/downloads/publication.pdf
- IBGE — PNAD Contínua, retrospectiva 2012–2025: https://ftp.ibge.gov.br/Trabalho_e_Rendimento/Pesquisa_Nacional_por_Amostra_de_Domicilios_continua/Principais_destaques_PNAD_continua/2012_2025/PNAD_continua_retrospectiva_2012_2025.pdf
- IBGE — Sistema de Contas Nacionais: https://www.ibge.gov.br/estatisticas/economicas/industria/9052-sistema-de-contas-nacionais-brasil.html
- Arquivo Nacional — Tribunal do Tesouro Público Nacional: https://mapa.arquivonacional.gov.br/index.php/assuntos/15-dicionario/65-dicionario-da-administracao-publica-brasileira-do-periodo-imperial/350-tribunal-do-tesouro-publico-nacional
- IBGE — Indicadores INPC-IPCA, abril de 2013: https://www.ibge.gov.br/biblioteca/visualizacao/periodicos/236/inpc_ipca_2013_abr.pdf
- Ministério da Fazenda — biografia institucional de Dario Carnevalli Durigan: https://www.gov.br/fazenda/pt-br/composicao/ministro/dario-carnevalli-durigan
- BCB — Estatísticas Fiscais, nota de 30/01/2026: https://liftchallenge.bcb.gov.br/content/estatisticas/hist_estatisticasfiscais/202601_Texto_de_estatisticas_fiscais.pdf
