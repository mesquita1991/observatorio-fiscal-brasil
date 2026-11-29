# Observatório Fiscal Brasil — v3
Pipeline separado da hospedagem. GitHub Actions executa a ingestão diariamente às 10:17 UTC (07:17 Brasília), manualmente ou após alteração do coletor. Horário do cron sujeito à fila. A rotina não consulta Vercel. Nenhum dado de referência manual é marcado como coleta.

## Operação
- Código: scripts/ingest.py, Python 3 padrão, sem dependências externas.
- Arquivo: public/data/snapshots/{indicador}/{sha256}.json, versões imutáveis; public/data/runs/ registra cada tentativa. Manifesto aponta para última versão válida e erro recente. Hash de conteúdo normalizado; não é assinatura digital da instituição. Git é armazenamento persistente inicial; monitorar crescimento e limites.
- Segurança: crie **PORTAL_TRANSPARENCIA_API_KEY** em Settings > Secrets and variables > Actions. Use chave nova, nunca em commits. CGU não é consultada sem secret. Não configure a chave na Cloudflare.
- GitHub Actions: habilitar execução e escrita de contents; conferir primeira execução e manifesto. Workflow sinaliza falhas após persistir resultados. Ações agendadas de repositórios públicos podem ser desativadas após 60 dias sem atividade; monitorar.
- Cloudflare Pages Free: importar este repositório GitHub, branch main, framework None, build command vazio, build output directory public. Autorize somente este repositório. Cada commit de dados deve gerar novo deployment; confirme o SHA e o manifesto publicado. Se a integração não publicar commits do bot, acionar deploy hook protegido como secret ou Direct Upload em workflow revisado.
- Não remova nem redirecione o site Vercel antes de validar a nova URL, coletas e histórico. Domínio vercel.app não pode ser transferido para Cloudflare; mantenha origem para links antigos.
- Escopo: 9 conectores, seis instituições. SIOP/CGU: órgão superior 36000; catálogo DPF sem extração numérica; IMF: 19 países G20. Falhas não são convertidas em zero. Não reproduz integralmente o dossiê estático, preservado no endereço anterior.
- Fonte de dados: BCB SGS 13762, 5760, 432; SIDRA 6579; FMI DataMapper GGXWDG_NGDP e NGDPD; Tesouro CKAN; SIOP SPARQL; CGU despesas/por-orgao.
- Testes: python3 scripts/test_ingest.py; primeira coleta real exige rede e credencial CGU. Não confundir testes locais com êxito externo.
