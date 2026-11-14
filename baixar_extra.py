"""Baixa um segundo lote de IFCs para varredura de nomenclatura.

Fonte: buildingsmart-community/Community-Sample-Test-Files (LFS -> media).
Critério: modelos de edificação de autores/exportadores diferentes dos 41 do
corpus original, com teto de tamanho para caber em disco e em tempo.

    python baixar_extra.py            # baixa o lote
    python baixar_extra.py --listar   # só mostra o que baixaria
"""
import json
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).parent
DEST = RAIZ / "ifcs_extra"
MEDIA = ("https://media.githubusercontent.com/media/buildingsmart-community/"
         "Community-Sample-Test-Files/main/")
HDR = {"User-Agent": "Mozilla/5.0 (auditoria-ifc)"}

# Teto: arquivo grande não agrega vocabulário novo, só tempo de execução.
MAX_MB = 14.0
ORCAMENTO_MB = 130.0

# Fora de escopo: geometria pura, terreno, arquivo de conformidade do schema.
EXCLUIR = ("nurbs", "iso spec", "tin_", "georeferencing", ".facet", ".ifczip")


def escolher() -> list[dict]:
    tamanhos = json.load(open(RAIZ / "_sizes.json", encoding="utf-8"))
    vistos, escolhidos, total = set(), [], 0.0
    for item in tamanhos:
        caminho, tamanho = item["path"], item["size"] / 1e6
        baixo = caminho.lower()
        if any(x in baixo for x in EXCLUIR):
            continue
        if tamanho > MAX_MB:
            continue
        nome = Path(caminho).stem
        if nome.lower() in vistos:          # mesmo arquivo em duas pastas
            continue
        if total + tamanho > ORCAMENTO_MB:
            continue
        vistos.add(nome.lower())
        escolhidos.append({"path": caminho, "mb": round(tamanho, 2)})
        total += tamanho
    return escolhidos


def baixar(item: dict) -> tuple[str, str, int]:
    caminho = item["path"]
    schema = "IFC4X3" if "4.3" in caminho else ("IFC4" if "IFC 4" in caminho else "IFC2X3")
    destino = DEST / f"{schema}__{Path(caminho).stem.replace(' ', '_')[:70]}.ifc"
    if destino.exists() and destino.stat().st_size > 2000:
        return destino.name, "ja existia", destino.stat().st_size
    try:
        url = MEDIA + urllib.parse.quote(caminho)
        req = urllib.request.Request(url, headers=HDR)
        with urllib.request.urlopen(req, timeout=300) as r:
            dados = r.read()
        if dados[:40].startswith(b"version https://git-lfs"):
            return destino.name, "LFS pointer", 0
        destino.write_bytes(dados)
        return destino.name, "ok", len(dados)
    except Exception as e:                                  # noqa: BLE001
        return destino.name, f"ERRO {type(e).__name__}: {str(e)[:60]}", 0


def main():
    DEST.mkdir(exist_ok=True)
    itens = escolher()
    print(f"{len(itens)} arquivos, {sum(i['mb'] for i in itens):.1f} MB")
    if "--listar" in sys.argv:
        for i in itens:
            print(f"  {i['mb']:6.2f} MB  {i['path']}")
        return
    with ThreadPoolExecutor(max_workers=6) as ex:
        res = list(ex.map(baixar, itens))
    ok = sum(1 for r in res if r[1] == "ok")
    ja = sum(1 for r in res if r[1] == "ja existia")
    print(f"baixados: {ok} | ja existiam: {ja} | falhas: {len(res) - ok - ja}")
    for n, st, _sz in res:
        if st not in ("ok", "ja existia"):
            print(f"  FALHOU {n}: {st}")
    total = sum(p.stat().st_size for p in DEST.glob("*.ifc"))
    print(f"em disco: {total / 1e6:.1f} MB, {len(list(DEST.glob('*.ifc')))} arquivos")


if __name__ == "__main__":
    main()
