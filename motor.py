"""Roda o motor (conferencia + analitico) contra cada IFC e classifica o resultado.

Classes de saida:
  OK            - conferencia exit 0 e orcamento com custo > 0
  RECUSA        - conferencia exit 2 (o gate funcionou)
  CRASH         - excecao nao tratada (traceback) em qualquer um dos dois
  ZERO          - exit 0 mas nenhum custo (modelo sem parede orcavel)
  TIMEOUT       - passou do limite
  SEM_PRECO     - falhou na etapa de preco (rede/SINAPI), nao no motor
"""
import csv, json, os, re, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).parent
MOTOR = Path.home() / "Dev" / "bim_orcamento"
DEST = Path(os.environ.get("IFC_DIR") or (RAIZ / "ifcs"))
SAIDA = Path(os.environ.get("RESULTADOS") or (RAIZ / "resultados.csv"))
PY = sys.executable
TIMEOUT = 300


def rodar(script: str, ifc: Path, extra: list[str] | None = None):
    cmd = [PY, str(MOTOR / script), str(ifc)] + (extra or [])
    t = time.perf_counter()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT, cwd=str(MOTOR))
        return {"rc": p.returncode, "out": p.stdout, "err": p.stderr,
                "seg": round(time.perf_counter() - t, 1), "timeout": False}
    except subprocess.TimeoutExpired:
        return {"rc": None, "out": "", "err": "TIMEOUT", "seg": TIMEOUT, "timeout": True}


def ultima_linha_traceback(err: str) -> str:
    linhas = [l.strip() for l in err.strip().splitlines() if l.strip()]
    if not linhas:
        return ""
    for l in reversed(linhas):
        if l.startswith(("File ", "  File")) or l.startswith("^"):
            continue
        return l[:120]
    return linhas[-1][:120]


RUIDO_DESTRUTOR = "Exception ignored while calling deallocator"


def tem_traceback(err: str) -> bool:
    """Traceback de verdade — não o ruído de GC do ifcopenshell.

    Em arquivo que não abre, o ifcopenshell imprime no stderr
    "Exception ignored while calling deallocator <function file.__del__>:
     ... KeyError: <n>". Isso acontece no coletor de lixo, depois de o gate já
    ter dado o veredito e saído com 2. Contar isso como CRASH inflou a contagem
    em 9 modelos do corpus novo, todos eles recusas corretas.
    """
    if not err or "Traceback" not in err:
        return False
    marca = "Traceback (most recent call last):"
    pos = 0
    while True:
        i = err.find(marca, pos)
        if i < 0:
            return False
        if RUIDO_DESTRUTOR not in err[max(0, i - 200):i]:
            return True
        pos = i + 1


def testar(nome: str) -> dict:
    ifc = DEST / nome
    r = {"arquivo": nome}
    conf = rodar("conferencia.py", ifc)
    r["conf_rc"] = conf["rc"]
    r["conf_seg"] = conf["seg"]
    m = re.search(r"(\d+)\s+BLOQUEIA\s*[·.\-]\s*(\d+)\s+ALERTA", conf["out"])
    r["bloqueia"] = int(m.group(1)) if m else ""
    r["alerta"] = int(m.group(2)) if m else ""
    r["veredito"] = "pode orcar" if "pode orcar" in conf["out"] else (
        "nao fechar preco" if "nao fechar preco" in conf["out"] else "")

    ana = rodar("analitico.py", ifc, ["--uf", "SP", "--bdi", "25"])
    r["ana_rc"] = ana["rc"]
    r["ana_seg"] = ana["seg"]
    mc = re.search(r"custo direto R\$\s*([\d.,]+)", ana["out"])
    r["custo_direto"] = mc.group(1) if mc else ""
    mp = re.search(r"paredes\s+(\d+)", ana["out"])
    r["paredes_motor"] = int(mp.group(1)) if mp else ""

    erros = []
    if conf["timeout"] or ana["timeout"]:
        classe = "TIMEOUT"
    elif (conf["rc"] not in (0, 2, 3) or ana["rc"] not in (0, 2, 3)
          or tem_traceback(conf["err"]) or tem_traceback(ana["err"])):
        classe = "CRASH"
        erros.append(ultima_linha_traceback(conf["err"] or ana["err"]))
    elif conf["rc"] == 2:
        classe = "RECUSA"
    elif ana["rc"] == 2:
        # gate aprovou e o orçamento recusou: o gate deixou passar um modelo
        # que não tem o que medir
        classe = "RECUSA_TARDIA"
        erros.append("gate rc=0, orcamento rc=2")
    elif ana["rc"] != 0:
        classe = "SEM_PRECO" if ("sinapi" in ana["err"].lower() or "urlopen" in ana["err"].lower()
                                 or "Connection" in ana["err"]) else "ERRO_SAIDA"
        erros.append(ultima_linha_traceback(ana["err"]))
    elif not r["custo_direto"] or r["custo_direto"] in ("0,00", "0.00"):
        classe = "ZERO"
    else:
        classe = "OK"
    r["classe"] = classe
    r["erro"] = " | ".join(e for e in erros if e)[:200]
    return r


def main():
    nomes = sorted(p.name for p in DEST.glob("*.ifc"))
    if len(sys.argv) > 1:
        nomes = [n for n in nomes if sys.argv[1] in n]
    print(f"testando {len(nomes)} modelos com {min(6, len(nomes))} processos...")
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=6) as ex:
        linhas = list(ex.map(testar, nomes))
    dur = time.perf_counter() - t0

    campos = ["arquivo", "classe", "conf_rc", "bloqueia", "alerta", "veredito",
              "ana_rc", "paredes_motor", "custo_direto", "conf_seg", "ana_seg", "erro"]
    with open(SAIDA, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=campos)
        w.writeheader()
        w.writerows({k: l.get(k, "") for k in campos} for l in linhas)

    print(f"\ntempo total: {dur:.0f} s\n")
    print(f"{'arquivo':46s} {'classe':11s} {'rc':>3s} {'blq':>4s} {'alr':>4s} {'parede':>7s} {'custo':>12s} {'seg':>6s}")
    for l in sorted(linhas, key=lambda x: (x["classe"], x["arquivo"])):
        print(f"{l['arquivo'][:46]:46s} {l['classe']:11s} {str(l['conf_rc']):>3s} "
              f"{str(l['bloqueia']):>4s} {str(l['alerta']):>4s} {str(l['paredes_motor']):>7s} "
              f"{str(l['custo_direto']):>12s} {l['conf_seg']+l['ana_seg']:6.1f}")
    print("\n=== resumo por classe ===")
    from collections import Counter
    for k, v in Counter(l["classe"] for l in linhas).most_common():
        print(f"  {k:12s} {v}")
    print("\nsalvo resultados.csv")


if __name__ == "__main__":
    main()
