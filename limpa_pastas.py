#!/usr/bin/env python3
"""
Limpa ambientes Python (venv), node_modules e arquivos de compilação Java.

Uso:
    python limpa_pastas.py CAMINHO            -> só LISTA o que seria apagado (simulação)
    python limpa_pastas.py CAMINHO --apagar   -> lista e pede confirmação para apagar
"""

import argparse
import os
import shutil
import stat
import sys
from pathlib import Path



def carregar_env(arquivo: Path):
    """Lê um .env simples (CHAVE=valor) e preenche os.environ sem sobrescrever o que já existe."""
    if not arquivo.is_file():
        return
    for linha in arquivo.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        chave, valor = linha.split("=", 1)
        os.environ.setdefault(chave.strip(), valor.strip().strip("\"'"))


carregar_env(Path(__file__).resolve().parent / ".env")

PASTAS_PROTEGIDAS = {
    nome.strip().lower()
    for nome in os.environ.get("PASTAS_PROTEGIDAS", "").split(",")
    if nome.strip()
}

GRADLE_ARQUIVOS = ("build.gradle", "build.gradle.kts", "settings.gradle", "settings.gradle.kts")


def classificar(pasta: Path):
    """Retorna o tipo de lixo se a pasta for removível, senão None."""
    nome = pasta.name
    pai = pasta.parent

    if nome == "node_modules":
        return "node_modules"
    if (pasta / "pyvenv.cfg").is_file():
        return "ambiente Python"
    if nome == "target" and (pai / "pom.xml").is_file():
        return "Java (Maven target)"
    if nome == "build" and any((pai / g).is_file() for g in GRADLE_ARQUIVOS):
        return "Java (Gradle build)"
    if nome == ".gradle" and any((pai / g).is_file() for g in GRADLE_ARQUIVOS):
        return "Java (cache Gradle)"
    return None


def tamanho(pasta: Path) -> int:
    total = 0
    for raiz, _, arquivos in os.walk(pasta):
        for a in arquivos:
            try:
                total += os.lstat(os.path.join(raiz, a)).st_size
            except OSError:
                pass
    return total


def formatar(bytes_):
    for unidade in ("B", "KB", "MB", "GB", "TB"):
        if bytes_ < 1024:
            return f"{bytes_:.1f} {unidade}"
        bytes_ /= 1024
    return f"{bytes_:.1f} PB"


def varrer(raiz: Path):
    """Percorre a árvore, podando pastas protegidas e sem entrar nas que serão apagadas."""
    achados = []
    for atual, subpastas, _ in os.walk(raiz, followlinks=False):
        restantes = []
        for d in subpastas:
            caminho = Path(atual) / d
            if d.lower() in PASTAS_PROTEGIDAS:
                print(f"[protegida] {caminho}")
                continue
            if caminho.is_symlink():
                continue
            tipo = classificar(caminho)
            if tipo:
                achados.append((caminho, tipo))
                continue  # não entra dentro do que será apagado
            restantes.append(d)
        subpastas[:] = restantes
    return achados


def _forcar_remocao(func, caminho, _exc):
    """Trata arquivos somente leitura (comum no Windows, ex.: .git e node_modules)."""
    os.chmod(caminho, stat.S_IWRITE)
    func(caminho)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("caminho", help="Pasta raiz de programação")
    ap.add_argument("--apagar", action="store_true", help="Apaga de verdade (padrão é só simular)")
    args = ap.parse_args()

    if not PASTAS_PROTEGIDAS:
        print("Aviso: nenhuma pasta protegida definida (PASTAS_PROTEGIDAS no .env).\n")

    raiz = Path(args.caminho).expanduser().resolve()
    if not raiz.is_dir():
        sys.exit(f"Pasta não encontrada: {raiz}")
    if raiz == Path(raiz.anchor) or raiz == Path.home():
        sys.exit("Por segurança, escolha uma pasta de programação específica, não a raiz ou a home.")

    print(f"Varrendo {raiz} ...\n")
    achados = varrer(raiz)

    if not achados:
        print("Nada para limpar.")
        return

    print("\nEncontrado:")
    total = 0
    itens = []
    for caminho, tipo in achados:
        tam = tamanho(caminho)
        total += tam
        itens.append((caminho, tam))
        print(f"  {formatar(tam):>10}  [{tipo}]  {caminho}")
    print(f"\nTotal: {formatar(total)} em {len(achados)} pastas.")

    if not args.apagar:
        print("\nModo simulação: nada foi apagado. Rode novamente com --apagar para remover.")
        return

    if input("\nDigite SIM para apagar tudo isso: ").strip() != "SIM":
        print("Cancelado.")
        return

    liberado = 0
    for caminho, tam in itens:
        try:
            shutil.rmtree(caminho, onexc=_forcar_remocao)
            liberado += tam
            print(f"apagada: {caminho}")
        except Exception as e:
            print(f"ERRO em {caminho}: {e}")

    print(f"\nConcluído. Espaço liberado: {formatar(liberado)}.")


if __name__ == "__main__":
    main()