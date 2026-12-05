# Migração controlada — 04/12/2026

Base imutável: 7c37b39abdcfea09670a136bf2d27ccfcb3311e9. Origem: dpl_CQnHivMLYtFBiDJhYRvJ4CKiDjx3.

Esta branch é experimental. Não é backup integral. O conector truncou index.html, api/dados.js, lib/legacy.js e lib/snapshots.json. Os três arquivos de configuração completos foram preservados. O arquivo compilado foi identificado, não recuperado. Nenhuma credencial foi incluída.

A Pages Function candidata usa exclusivamente snapshots versionados. Não reproduz consultas ao vivo nem garante compatibilidade de schema com o motor legado. live=1 responde 503; estado de coleta diferente de ok não vira sucesso; dados preservados não são apresentados como dados atuais. Sete casos sintéticos da lógica pura aprovados. Runtime Pages e contrato legado ainda não homologados.

## Gate de migração
- Recuperar fonte original integral e dossiê original; verificar hashes dos arquivos e inventário de todos os deployments relevantes.
- Validar destino Cloudflare Pages, root do projeto, build output public, Pages Functions e commit publicado.
- Comparar rotas, schemas, download Excel e UI do legado com testes reais, preservando o monitor antigo em rota dedicada.
- Atualizar auditoria diária para destino verificado e preservar histórico. Não alterar rotina primária.
- Validar três ciclos diários consecutivos com coleta, publicação e readback.
- Só depois implantar redirect temporário 307 em Vercel, preservando caminho e parâmetros. Manter rollback para deployment anterior.
- Exclusão definitiva exige reconhecer a perda dos endereços vercel.app, confirmar que nenhum consumidor os utiliza e executar revisão final. Nenhuma exclusão automática.
