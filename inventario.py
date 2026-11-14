"""Inventario dos IFCs: schema, entidades-chave e tempo de abertura.

Roda em paralelo (cada arquivo e um processo independente). Serve para montar a
matriz de cobertura antes de testar o motor.
"""
import csv, sys, time, traceback
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import ifcopenshell

DEST = Path(__file__).parent / "ifcs"
TIPOS = ["IfcWall", "IfcWallStandardCase", "IfcSlab", "IfcOpeningElement",
         "IfcWindow", "IfcDoor", "IfcBuildingElementProxy", "IfcElementQuantity",
         "IfcReinforcingBar", "IfcCovering", "IfcColumn", "IfcBeam", "IfcMember",
         "IfcBuildingStorey", "IfcMaterialLayerSet", "IfcSpace"]


def contar(nome: str) -> dict:
    p = DEST / nome
    linha = {"arquivo": nome, "kb": round(p.stat().st_size / 1024)}
    t = time.perf_counter()
    try:
        m = ifcopenshell.open(str(p))
    except Exception as e:
        linha["erro_abertura"] = f"{type(e).__name__}: {str(e)[:70]}"
        linha["seg"] = round(time.perf_counter() - t, 2)
        return linha
    linha["seg"] = round(time.perf_counter() - t, 2)
    try:
        linha["schema"] = m.schema
        for tp in TIPOS:
            try:
                linha[tp] = len(m.by_type(tp))
            except Exception:
                linha[tp] = 0
        projetos = m.by_type("IfcProject")
        linha["unidade"] = ""
        if projetos and projetos[0].UnitsInContext:
            for u in projetos[0].UnitsInContext.Units:
                if u.is_a("IfcSIUnit") and u.UnitType == "LENGTHUNIT":
                    linha["unidade"] = f"{u.Prefix or ''}{u.Name}"
        linha["n_paredes_qto"] = sum(
            1 for w in m.by_type("IfcWall") + m.by_type("IfcWallStandardCase")
            if getattr(w, "IsDefinedBy", None) and any(
                d.is_a("IfcRelDefinesByProperties") for d in w.IsDefinedBy))
    except Exception as e:
        linha["erro_leitura"] = f"{type(e).__name__}: {str(e)[:70]}"
    return linha


def main():
    nomes = sorted(p.name for p in DEST.glob("*.ifc"))
    with ProcessPoolExecutor(max_workers=6) as ex:
        linhas = list(ex.map(contar, nomes))
    campos = ["arquivo", "schema", "kb", "seg", "unidade"] + TIPOS + ["n_paredes_qto",
                                                                     "erro_abertura", "erro_leitura"]
    for l in linhas:
        for c in campos:
            l.setdefault(c, "")
    with open(Path(__file__).parent / "inventario.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=campos)
        w.writeheader()
        w.writerows(linhas)

    print(f"{'arquivo':46s} {'schema':11s} {'kB':>6s} {'parede':>7s} {'vão':>5s} {'proxy':>6s} {'qto':>5s} {'seg':>5s}")
    for l in sorted(linhas, key=lambda x: str(x.get("schema"))):
        if l.get("erro_abertura"):
            print(f"{l['arquivo'][:46]:46s} ERRO: {l['erro_abertura'][:50]}")
            continue
        print(f"{l['arquivo'][:46]:46s} {l['schema']:11s} {l['kb']:6d} "
              f"{l['IfcWall']+l['IfcWallStandardCase']:7d} {l['IfcOpeningElement']:5d} "
              f"{l['IfcBuildingElementProxy']:6d} {l['IfcElementQuantity']:5d} {l['seg']:5.2f}")
    print("\nsalvo inventario.csv")


if __name__ == "__main__":
    main()
