# Limpar Pasta

Script em Python que apaga ambientes virtuais Python, `node_modules` e pastas de compilação Java (Maven/Gradle) de uma pasta de programação.

## Uso

```
python limpa_pastas.py CAMINHO            # simulação: só lista o que seria apagado
python limpa_pastas.py CAMINHO --apagar   # apaga após confirmar com "SIM"
```

## Pastas protegidas

Defina no `.env`, separadas por vírgula:

```
PASTAS_PROTEGIDAS=Pasta,Importante,Protegida
```

Essas pastas são ignoradas por completo.