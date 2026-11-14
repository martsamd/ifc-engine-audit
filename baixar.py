"""Baixa os IFCs do manifesto + extras (ArchiCAD/KIT e projetos reais da comunidade)."""
import json, os, re, sys, urllib.request, hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).parent
DEST = RAIZ / "ifcs"
DEST.mkdir(parents=True, exist_ok=True)
HDR = {"User-Agent": "Mozilla/5.0 (auditoria-ifc)"}


def baixar(url: str, destino: Path) -> tuple[str, str, int]:
    if destino.exists() and destino.stat().st_size > 2000:
        return destino.name, "ja existia", destino.stat().st_size
    try:
        req = urllib.request.Request(url, headers=HDR)
        with urllib.request.urlopen(req, timeout=180) as r:
            dados = r.read()
        if dados[:40].startswith(b"version https://git-lfs"):
            return destino.name, "LFS pointer (nao e o arquivo)", 0
        destino.write_bytes(dados)
        return destino.name, "ok", len(dados)
    except Exception as e:
        return destino.name, f"ERRO {type(e).__name__}: {str(e)[:60]}", 0


def main():
    itens = json.load(open(RAIZ / "manifest.json", encoding="utf-8"))
    if isinstance(itens, dict):
        itens = itens.get("files", [])
    alvos = []
    for f in itens:
        schema = f["file_schema"].split("_")[0]
        nome = f"{schema}__{Path(f['path']).stem}.ifc"
        alvos.append((f["url"], DEST / nome))

    # extras: KIT / ArchiCAD vem da pagina da steptools (links achados por regex)
    BASE = "https://www.steptools.com/docs/stpfiles/ifc/"
    extras = [
        (BASE + "AC20-FZK-Haus.ifc", "ArchiCAD20__FZK-Haus.ifc"),
        (BASE + "AC20-Institute-Var-2.ifc", "ArchiCAD20__Institute-Var-2.ifc"),
    ]
    # projetos reais da comunidade (LFS -> media.githubusercontent)
    MEDIA = ("https://media.githubusercontent.com/media/buildingsmart-community/"
             "Community-Sample-Test-Files/main/")
    extras += [
        (MEDIA + "IFC%204.0.2.1%20(IFC%204)/Clinic/Clinic_Architectural.ifc",
         "IFC4__Clinic_Architectural.ifc"),
        (MEDIA + "IFC%202.3.0.1%20(IFC%202x3)/Schependomlaan/Schependomlaan.ifc",
         "IFC2X3__Schependomlaan.ifc"),
    ]
    alvos += [(u, DEST / n) for u, n in extras]

    print(f"{len(alvos)} arquivos a baixar")
    with ThreadPoolExecutor(max_workers=8) as ex:
        res = list(ex.map(lambda t: baixar(*t), alvos))
    ok = [r for r in res if r[1] == "ok"]
    print(f"ok: {len(ok)} | ja existiam: {sum(1 for r in res if r[1]=='ja existia')} | falhas: {len(res)-len(ok)-sum(1 for r in res if r[1]=='ja existia')}")
    for n, st, sz in res:
        if st not in ("ok", "ja existia"):
            print(f"  FALHOU {n}: {st}")
    total = sum(p.stat().st_size for p in DEST.glob("*.ifc"))
    print(f"total em disco: {total/1024/1024:.1f} MB, {len(list(DEST.glob('*.ifc')))} arquivos")


if __name__ == "__main__":
    main()
