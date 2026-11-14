"""Varre a nomenclatura de um diretório de IFCs e diz o que o classificador faz.

Extrai o vocabulário real — material em camada de parede, ObjectType de parede,
ObjectType/PredefinedType de laje — e roda cada nome pelo classificador do motor.

    python varredura.py ifcs            # corpus original (41)
    python varredura.py ifcs_extra      # lote novo

Saída: vocabulario.csv (nome, onde aparece, uso, sistema decidido, código) e um
resumo no terminal. Nome que cai em 'desconhecido' é candidato a padrão faltando;
não é erro por si só — é recusa, que é a direção segura.
"""
import collections
import csv
import sys
from pathlib import Path

import ifcopenshell

RAIZ = Path(__file__).parent
MOTOR = Path.home() / "Dev" / "bim_orcamento"

sys.path.insert(0, str(MOTOR))
import sistemas  # noqa: E402


def camadas(el):
    """[(nome do material, espessura)] das camadas associadas ao elemento."""
    saida = []
    for rel in getattr(el, "HasAssociations", []) or []:
        mat = getattr(rel, "RelatingMaterial", None)
        if mat is None:
            continue
        if mat.is_a("IfcMaterialLayerSetUsage"):
            mat = mat.ForLayerSet
        if mat is not None and mat.is_a("IfcMaterialLayerSet"):
            for L in mat.MaterialLayers:
                if L.Material and L.Material.Name:
                    saida.append((L.Material.Name.strip(), L.LayerThickness))
    return saida


def varrer(diretorio: Path) -> list[dict]:
    materiais = collections.Counter()
    tipos = collections.Counter()
    lajes = collections.Counter()
    arquivos = sorted(diretorio.glob("*.ifc"))
    for p in arquivos:
        try:
            m = ifcopenshell.open(str(p))
        except Exception:                                   # noqa: BLE001
            print(f"  NAO ABRIU: {p.name}")
            continue
        for w in m.by_type("IfcWall"):
            for nome, _esp in camadas(w):
                materiais[nome] += 1
            ot = (getattr(w, "ObjectType", None) or "").strip()
            if ot:
                tipos[ot] += 1
        for s in m.by_type("IfcSlab"):
            ot = (getattr(s, "ObjectType", None) or "").strip()
            pt = str(getattr(s, "PredefinedType", None) or "") if hasattr(s, "PredefinedType") else ""
            nome = (getattr(s, "Name", None) or "").strip()
            if ot or pt or nome:
                lajes[(ot, pt, nome)] += 1

    linhas = []
    for nome, uso in materiais.most_common():
        sis, _casou, aprox = sistemas.classificar([(nome, 10.0)])
        dec = sistemas.decidir([(nome, 10.0)], 10.0)
        linhas.append({"onde": "material de parede", "nome": nome, "uso": uso,
                       "sistema": sis, "codigo": dec.codigo or "",
                       "aproximado": "sim" if aprox else ""})
    for nome, uso in tipos.most_common():
        sis, aprox = sistemas.classificar_por_tipo(nome)
        linhas.append({"onde": "ObjectType de parede", "nome": nome, "uso": uso,
                       "sistema": f"fallback:{sis}", "codigo": "",
                       "aproximado": "sim" if aprox else ""})
    for (ot, pt, nome), uso in lajes.most_common():
        sis = sistemas.classificar_laje(ot, pt, nome)
        linhas.append({"onde": "laje (OT|PT|nome)", "nome": f"{ot}|{pt}|{nome}",
                       "uso": uso, "sistema": sis, "codigo": "", "aproximado": ""})
    return linhas


def main():
    diretorio = RAIZ / (sys.argv[1] if len(sys.argv) > 1 else "ifcs")
    linhas = varrer(diretorio)
    saida = RAIZ / f"vocabulario_{diretorio.name}.csv"
    with open(saida, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["onde", "nome", "uso", "sistema",
                                           "codigo", "aproximado"])
        w.writeheader()
        w.writerows(linhas)

    desconhecidos = [l for l in linhas
                     if l["sistema"] in ("desconhecido", "fallback:desconhecido")]
    print(f"{len(linhas)} nomes distintos em {diretorio.name}")
    print(f"  orcaveis:    {sum(1 for l in linhas if l['codigo'])}")
    print(f"  recusados:   {len(desconhecidos)}")
    print(f"  pavimento:   {sum(1 for l in linhas if l['sistema'] == 'pavimento')}")
    print(f"\n=== nomes que caem em 'desconhecido' ===")
    for l in sorted(desconhecidos, key=lambda x: -x["uso"]):
        print(f"  {l['uso']:>5}  [{l['onde'][:22]:<22}] {l['nome'][:70]}")
    print(f"\nsalvo {saida.name}")


if __name__ == "__main__":
    main()
