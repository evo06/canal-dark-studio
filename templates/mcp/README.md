# Conexão de MCPs e Ferramentas Externas (Opcional)

Este estúdio funciona **100% em código local** por padrão. Só configure `.mcp.json` se durante o onboarding você optar por usar ferramentas externas para geração de imagens, vídeos ou áudio.

## 1. OpenArt MCP (Imagens e Vídeos)
Se você escolheu `openart` no onboarding (`init_channel.py --image-tool openart` ou `--video-tool openart`), o arquivo `.mcp.json` é criado na raiz com:

```json
{
  "mcpServers": {
    "openart": {
      "type": "http",
      "url": "https://mcp.openart.ai/mcp"
    }
  }
}
```

### Como ativar:
1. Reinicie/recarregue a janela do **Antigravity** ou **Claude Code** para ler `.mcp.json`.
2. Faça login na sua conta OpenArt quando solicitado pela extensão/CLI MCP.
3. Peça ao agente para checar `openart_account_get` antes da primeira geração e registrar os créditos gastos em `COSTS.md`.

## 2. Outras Ferramentas (Ex.: ElevenLabs, Flux, etc.)
- Nunca grave chaves de API ou tokens diretamente em `channel.json` ou no Git.
- Use variáveis de ambiente no arquivo `.env` (ignorado pelo `.gitignore`) ou a configuração oficial do servidor MCP escolhido em `.mcp.json`.
