"""
fase5.py — o quantitativo do motor contra o quantitativo que o autor declarou.

Por que esta fase existia em aberto e é a mais importante de todas: robustez
responde "o motor aguenta o modelo"; correção responde "o número está certo".
Comparar total contra total não serve — dois erros de sinais opostos dão o mesmo
total. Aqui é elemento por elemento: mesma parede, mesma laje, mesma medida.

A comparação tem de ser COISA COM COISA:
  área bruta do motor   x  GrossSideArea declarada       (sem vãos)
  área líquida do motor x  NetSideArea declarada         (bruta menos vãos)
  volume do motor       x  NetVolume/GrossVolume, já convertido de unidade

O primeiro erro desta fase foi MEU, não do motor: o Revit_ARC declara apenas
NetSideArea, e comparar área bruta medida contra área líquida declarada
"reprovou" 21 de 47 paredes — inclusive uma em que o motor mediu 6,404 m para
uma Length declarada de 6.404 mm, exato. Parede com vão grande parece erro de
7x porque a diferença É o vão. Fica registrado: suspeitar do auditor antes do
auditado.

Uso: python fase5.py <arquivo.ifc> [...]
"""
from __future__ import annotations

import statistics as st
import sys

sys.path.insert(0, "C:/Users/amdre/Dev/bim_orcamento")

import ifcopenshell
import ifcopenshell.util.element as ue

from estrutura_geom import volume as volume_geom
from extrator import _coerir_volume
from ficha import _vaos_por_parede
from geometria import retangulo_da_parede, vertices_mundo
from unidades import escala_do_ifc


def qtos_de(el) -> dict:
    out: dict = {}
    for pset in (ue.get_psets(el) or {}).values():
        out.update({k: v for k, v in (pset or {}).items()
                    if isinstance(v, (int, float)) and not isinstance(v, bool)})
    return out


def _relatorio(nome: str, pares: list[tuple[str, float, float]]) -> None:
    if not pares:
        print(f"  {nome:28s} sem pares comparáveis")
        return
    desvios = [abs((m / d - 1) * 100) for _, m, d in pares if d]
    if not desvios:
        print(f"  {nome:28s} declarado zerado em todos os pares")
        return
    order = sorted(desvios)
    print(f"  {nome:28s} n={len(pares):4d}  mediana {st.median(desvios):6.2f}%  "
          f"p90 {order[int(len(order) * 0.9)]:7.2f}%  "
          f"<=5% {sum(1 for x in desvios if x <= 5):3d}/{len(desvios):3d}  "
          f"<=20% {sum(1 for x in desvios if x <= 20):3d}/{len(desvios):3d}")
    for n, m, d in sorted(pares, key=lambda p: -abs((p[1] / p[2] - 1) * 100))[:3]:
        if abs((m / d - 1) * 100) > 5:
            print(f"      pior: {n[:36]:36s} motor {m:9.2f} | declarado {d:9.2f}")


def analisar(caminho: str) -> None:
    m = ifcopenshell.open(caminho)
    escala, unidade = escala_do_ifc(m)
    print(f"\n=== {caminho}  |  {m.schema}  |  comprimento {unidade}")

    vaos = _vaos_por_parede(m, escala)
    brutas, liquidas = [], []
    for w in m.by_type("IfcWall"):
        v = vertices_mundo(w)
        r = retangulo_da_parede(v, escala) if v is not None else {}
        if not r:
            continue
        a_bruta = r["comprimento"] * r["altura"]
        a_vaos = sum(x.get("area_efetiva_m2", x["largura_m"] * x["altura_m"])
                     for x in vaos.get(w.GlobalId, []))
        nome = w.Name or w.GlobalId[:8]
        q = qtos_de(w)
        if q.get("GrossSideArea"):
            brutas.append((nome, a_bruta, float(q["GrossSideArea"])))
        if q.get("NetSideArea"):
            liquidas.append((nome, a_bruta - a_vaos, float(q["NetSideArea"])))
    _relatorio("parede bruta (sem vão)", brutas)
    _relatorio("parede líquida (com vão)", liquidas)

    volumes = []
    for tipo in ("IfcSlab", "IfcColumn", "IfcBeam", "IfcFooting"):
        try:
            elementos = m.by_type(tipo)
        except RuntimeError:
            continue
        for el in elementos:
            q = qtos_de(el)
            declarado = q.get("NetVolume") or q.get("GrossVolume")
            if not declarado:
                continue
            r = volume_geom(el)
            v_geom = r.get("volume")
            if v_geom:
                convertido, _ = _coerir_volume(float(declarado), q, tipo, escala)
                volumes.append((f"{tipo[3:]}: {el.Name or el.GlobalId[:8]}",
                                v_geom, convertido))
    _relatorio("volume", volumes)


if __name__ == "__main__":
    for caminho in sys.argv[1:]:
        try:
            analisar(caminho)
        except Exception as e:                        # noqa: BLE001
            print(f"\n=== {caminho}: falhou {type(e).__name__}: {e}")
