# Recuperação integral — execução local somente leitura

Inventário de seis deployments confirmado em 04/12/2026. O UID dos arquivos de fonte é SHA-1 dos bytes originais (não SHA-1 de blob Git). Cada arquivo deve ser decodificado integralmente, confrontado com esse UID, gravado e relido com SHA-256. Identificadores compilados são opacos; a obtenção de bytes não certifica integridade do runtime. O script não altera Vercel, Cloudflare nem GitHub; não envia o token a terceiros e não imprime o token. Executar numa pasta local privada fora do repositório. Não publicar fontes antes de examinar possíveis segredos e direitos. Não usar o resultado como autorização de exclusão.

```powershell
git clone --branch migration/vercel-retirement-20261204 https://github.com/mesquita1991/observatorio-fiscal-brasil.git observatorio-migracao
Set-Location observatorio-migracao
python migration/test_recover_vercel.py
python migration/recover_vercel.py --output "$HOME\Observatorio-backup-20261204"
```

Fornecer token válido da equipe Social Academy apenas no prompt local protegido (ou variável de ambiente local existente). Se a pasta já existir, escolher uma nova; nada será sobrescrito. Verificar recovery-manifest.json. Exit 0 = fontes enumeradas verificadas, não equivalência funcional; exit 2 = recuperação incompleta. Depois, auditar privacidade dos arquivos, migrar motor e dossiê, executar testes comparativos em Cloudflare e só então redirecionar. O endpoint v8 é documentado em https://vercel.com/docs/rest-api/deployments/get-deployment-file-contents.
