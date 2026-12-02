# Observatório Fiscal Brasil — v3
Pipeline separado da hospedagem. GitHub Actions executa a ingestão diariamente às 10:17 UTC (07:17 Brasília), manualmente ou após alteração do coletor. Horário do cron sujeito à fila. A rotina não consulta Vercel. Nenhum dado de referência manual é marcado como coleta.

## Operação
- Código: scripts/ingest.py, Python 3 padrão, sem dependências externas.
- Arquivo: public/data/snapshots/{indicador}/{sha256}.json, versões imutáveis; public/data/runs/ registra cada tentativa. Manifesto aponta para última versão válida e erro recente. Hash de conteúdo normalizado; não é assinatura digital da instituição. Git é armazenamento persistente inicial; monitorar crescimento e limites.
- Segurança: a coleta principal usa o ZIP público da CGU e não requer chave pessoal de API. Não publique credenciais.
- GitHub Actions: habilitar execução e escrita de contents; conferir primeira execução e manifesto. Workflow sinaliza falhas após persistir resultados. Ações agendadas de repositórios públicos podem ser desativadas após 60 dias sem atividade; monitorar.
- Cloudflare Pages Free: importar este repositório GitHub, branch main, framework None, build command vazio, build output directory public. Autorize somente este repositório. Cada commit de dados deve gerar novo deployment; confirme o SHA e o manifesto publicado. Se a integração não publicar commits do bot, acionar deploy hook protegido como secret ou Direct Upload em workflow revisado.
- Não remova nem redirecione o site Vercel antes de validar a nova URL, coletas e histórico. Domínio vercel.app não pode ser transferido para Cloudflare; mantenha origem para links antigos.
- Escopo: 9 conectores, seis instituições. SIOP/CGU: órgão superior 36000 (CGU por UO, sem liquidação no CSV); Tesouro: estoque mensal da DPF por carteira e tipo, com catálogo anterior preservado; FMI: 19 países G20. Falhas não são convertidas em zero. Não reproduz integralmente o dossiê estático, preservado no endereço anterior.
- Fonte de dados: BCB SGS 13762, 5760, 432; SIDRA 6579; FMI DataMapper GGXWDG_NGDP e NGDPD; Tesouro CSV de estoque DPF (CKAN); SIOP SPARQL; CGU OrcamentoDespesa.zip público.
- Testes: python3 scripts/test_ingest.py; testes adicionais: python3 scripts/test_cgu_open.py e python3 scripts/test_tesouro_dpf.py; coleta real exige rede, não chave pessoal. Não confundir testes locais com êxito externo.

## Limites de interpretação (02/12/2026)
- Tesouro: CSV efetivamente recuperado de 2017-09 a 2026-09; a documentação indica início em 2006, mas não se certifica essa cobertura integral. RMD 2026-10, publicado em 30/11/2026, é referência de reconciliação de 2025-12 e 2026-09; outubro está ausente do CSV. Carteiras Mercado e BACEN nunca devem ser somadas como DPF em poder do público. A referência fixa não constitui validação externa de todos os meses.
- CGU: orçamento inicial, atualizado, empenhado e realizado/pago em R$ exatos, sem inferir liquidação. O arquivo público anual é recorte distinto da API autenticada; não pressupor equivalência. Datas de captura e Last-Modified HTTP não são datas de competência ou publicação.
- 100% de conectores em uma execução significa nove aquisições bem-sucedidas no escopo declarado, não cobertura histórica integral nem atualização simultânea de todas as fontes.
