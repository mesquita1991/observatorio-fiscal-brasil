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
