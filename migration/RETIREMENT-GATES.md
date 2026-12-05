# Retirada controlada da Vercel — 04/12/2026

## Evidência já obtida
- ZIP local informado pelo titular: Observatorio-Legado-20261204-192602.zip, 76.126 bytes, SHA-256 CCA2DFCB022983963F55134E43B3DB025311AF08C8635C9A4A42640216EF2A7D.
- 27 arquivos-fonte recuperados, 12 hashes únicos, seis deployments; cinco lambdas compiladas indisponíveis na recuperação. A fonte é preservada, não o binário completo.
- 38 versões auditadas; 25 testes Python e 12 grupos JavaScript aprovados.
- Preview imutável f1700b82.observatorio-fiscal-brasil-2026.pages.dev: commit 78811468d74767d6d8b7d60c4f6e2789cdc2c00b. Readback de manifestos, dossiê, nove fontes versionadas, fallback legado e orçamento aprovado pelo log local. DBGG 119, juros 119 e Selic 366; FMI e IBGE disponíveis diretamente nessa execução. CGU autenticada bloqueada sem credencial, distinta da alternativa pública.
- Teste Chromium 47446613584: filtros, gráficos, CSV/JSON/TXT, clipboard, orçamento e relatório integrado aprovados; teste de fragmento interrompido por navegação no mesmo documento. O teste foi corrigido para nova navegação e exige reexecução.
- Teste UUID 47446706161: override 11.1.1 com ExcelJS 4.4.0, XLSX sintético e regressões aprovados; package.json e lock corrigidos no commit d2c1d719. A correção requer novo deploy.
- Auditoria posterior 47450015927 encontrou novo aviso GHSA-c6wh-w8c3-cv3g em glob e dependentes. Não aplicar downgrade forçado para ExcelJS 0.3.0. Auditar uso real e testar correção; não tratar contagem anterior zero como estado atual.
- Projeto Vercel: observatorio-fiscal-brasil-2026 (equipe social-academy, prj_OrA4KReKFcExNOcPNxNosAH1ykfQ). O domínio antigo é vercel.app e não é transferível; listagem de variáveis retornou 403. Não foi possível certificar ausência de chaves ou consumidores externos.

## Gates cumulativos
1. CI de segurança e regressão aprovada no commit exato.
2. Preview do commit atualizado compilado e verificado por HTTP e Chromium; preservar URL/commit da evidência.
3. Credenciais GitHub Actions de escopo Cloudflare Pages Edit verificadas mediante deploy isolado; não reutilizar tokens OAuth locais nem publicar segredos. Workflow retirement-gate.yml não autoriza produção.
4. Revisar PR #6 e mesclar somente após os gates anteriores, sem sobrescrever dados mais recentes de main.
5. Promover main no projeto Pages existente, executar smoke_pages.mjs e browser_pages.mjs sobre a URL de produção, confirmar deploy anterior disponível para rollback.
6. Verificar três ciclos diários consecutivos de coleta, auditoria, publicação e readback, confrontando o SHA do commit e manifestos. Não confundir três reexecuções no mesmo dia com três ciclos diários.
7. Antes do redirecionamento, exportar histórico local no domínio antigo se houver, guardar JSON original e testar importação no destino. Históricos de outros visitantes não são recuperáveis pelo servidor.
8. Inventariar consumidores externos, links, chaves e configurações da Vercel. Se houver dependência, migrar antes de excluir. Redirecionamento 307 temporário, mantendo caminhos e parâmetros; validar rota raiz e API. A exclusão fará os endereços vercel.app deixarem de existir.
9. Só após os gates, revisar perda de URLs antigas e solicitar confirmação no painel Vercel para excluir exclusivamente o projeto acima.

Nenhuma etapa deve marcar sucesso presumido. Se alguma fonte estiver indisponível, preserve o último dado válido e declare a limitação. Não excluir backups, fontes, outros projetos ou branches.

## Atualização posterior da mesma data
- Gate 47450102228 confirmou CLOUDFLARE_ACCOUNT_ID presente e CLOUDFLARE_API_TOKEN ausente. Não foi realizado novo deploy.
- A divergência do manifesto da prévia Windows é exclusivamente CRLF: SHA-256 LF 3fb9a6b46a630e99b4d4aec37c492af6d0c2883c2788b3239ccc9e0342172403 e CRLF 569bad315b1d4b87435e2acbb08f7c654b676253b2eaeee25ed1417dc6eed4fa, ambos recalculados a partir do blob Git. Commit 471ba8c preserva bytes de public/data e migration/original-config; não relaxar readback estrito.
- Chromium 47450379974 concluiu os cinco grupos interativos com sucesso na prévia existente, inclusive fragmento legado, importação válida, rejeição de corrupção, comparação, dossiê e viewport móvel. A etapa não certifica o bundle corrigido ainda não publicado.
- Experimento 47450259082 aprovou glob 14.0.7 e uuid 11.1.1, mantendo ExcelJS 4.4.0: npm audit zero, regressão, XLSX, archiver e rimraf. Blobs idênticos ao diff gerado: package.json 514a6f7c62cb6ecc73589ab37091e7e981514737; package-lock.json ba738b50712f2204546027c9cc3ae33fd9b52eb6. CI 47450435475 aprovou regressão após incorporação.
- Commit 6a5fda8 prepara pipeline main com estágio preview, verificação de manifesto e release.json, Chromium, comparação do SHA de main antes da promoção, produção e readback. O workflow permanece na branch candidata, não ativado em main. O merge continua subordinado ao gate de preview atualizado.


## Atualização de execução — 2026-12-05 UTC

- Gate 1: CI de regressão e segurança aprovado no commit candidato; PR #6 foi mesclado após os gates de preview.
- Gates 2–3: preview Cloudflare atualizado aprovado por HTTP e Chromium. O workflow isolado validou a credencial do repositório e publicou no projeto Pages esperado; nenhum valor de segredo foi registrado.
- Gate 4: PR #6 mesclado em `b687af474447e8bb4751095fefcce32489884dd5`.
- Gate 5: publicação de produção do merge aprovada pelo workflow 47458129800, incluindo readback e Chromium. O projeto Pages existente foi mantido; deployments anteriores elegíveis a rollback foram vistos na Vercel.
- Coleta manual de validação 47458548877 terminou com sucesso, auditou e versionou dados no commit `913c1a7d3d0b45ad8f976083723856fd24aa3ad3`. O gatilho `workflow_run` iniciou a publicação 47458647373, também concluída com sucesso; produção confirmou esse commit e o manifesto. Leitura pública atual: nove indicadores com status `ok`, 2.670 registros somados nos nove indicadores do manifesto.
- Gate 6: contar no máximo um ciclo diário em 04/12/2026 (UTC−3): coleta e publicação/readback posteriores ao merge foram aprovados. As demais execuções no mesmo dia não contam como dias adicionais. Faltam dois ciclos em datas consecutivas posteriores.
- Gate 7: no domínio Vercel, foram observadas seis versões locais em quatro indicadores: IBGE população (1), Tesouro DPF (1), SIOP (2) e Portal da Transparência (2). Os outros cinco indicadores estavam sem versões locais. O botão de exportação foi acionado, mas o arquivo JSON não pôde ser confirmado nem importado; portanto este gate continua aberto e o histórico deve ser tratado como não respaldado.
- Gate 8: buscas pública e no GitHub pelo hostname antigo não retornaram referências, mas isso não certifica ausência de consumidores. O projeto ainda lista hostnames Vercel; a leitura de variáveis de ambiente permaneceu sem autorização (403). Não foi instalado redirecionamento.
- Gate 9: não iniciado. Não excluir nem pausar o projeto Vercel, seus deployments, aliases ou backups enquanto os gates abertos persistirem. A exclusão ainda requer confirmação do titular no momento da ação.

Nenhuma URL antiga foi redirecionada. A indisponibilidade do controle do navegador impediu confirmar o arquivo exportado; uma futura sessão deve retomar o gate 7 no perfil que contém o localStorage legado.


## Atualização de execução — 2026-12-05, horário local (UTC−3)

Esta atualização substitui os estados anteriores dos gates 6–8 acima onde houver conflito.

- **Gate 6 — dois ciclos diários aprovados:** em 04/12, o ciclo posterior ao merge completou coleta, auditoria, publicação Pages e readback. Em 05/12, a execução manual do workflow de coleta #15 (run `47524240449`) foi aprovada; o commit de dados `bb9801ceb125871a31ce33c77d8e755ac098dcc0` acionou a publicação `47524316708`, também aprovada, incluindo staging, readback de identidade, Chromium, promoção para produção e readback/browser de produção. São dois dias consecutivos; falta o ciclo completo de 06/12.
- **Gate 8 — redirect ativo pelo titular:** a configuração Vercel consultada contém a regra `cloudflare-cutover-307-20261205`, habilitada, status 307, que encaminha `^/(.*)$` para `https://observatorio-fiscal-brasil-2026.pages.dev/$1`. A navegação confirmou a raiz e `/api/dados?id=dbgg` chegando ao Pages com caminho e query preservados. A navegação à URL de um deployment Vercel também terminou no Pages; portanto, não é possível usá-la como rollback acessível enquanto essa regra estiver ativa. A configuração confirma o status 307, embora o navegador não tenha exposto o cabeçalho HTTP para uma medição independente.
- **Rollback:** há uma versão vazia de regras em staging (`32909657-f2a0-42f5-b056-1aa7e11ac51a`), ainda não promovida. Ela removeria o redirect e não é, por si, uma rota de rollback testada; não promovê-la. A regra 307 segue ativa e o deployment Vercel permanece preservado.
- **Gate 7 continua aberto:** permanecem as seis versões de histórico local observadas em quatro indicadores. A exportação JSON não foi confirmada e a importação não foi testada. Não considerar backup feito nem retirar o ambiente que contém o localStorage legado.
- **Auditoria de consumidores continua incompleta:** resultados vazios de busca não demonstram ausência de consumidores, e variáveis Vercel continuam sem leitura (403). Não declarar o Gate 8 concluído.
- **Gate 9 bloqueado:** não excluir nem pausar o projeto, aliases, deployments, histórico local ou backups. A aposentadoria só poderá avançar após o terceiro ciclo diário, backup local validado, inventário de consumidores/chaves e teste de rollback real com retorno comprovado.

