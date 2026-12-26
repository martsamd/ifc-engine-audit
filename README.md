# External audit of an IFC → budget engine

An engineer built an IFC → budget engine (Brazilian SINAPI cost base) and then tried to break
it with **41 real third-party IFC models** across three schemas. This repo records that attempt: the
four defects it found, the commits that closed each one, the auditor's own two mistakes, and what is
still open.

The audited engine is at [ifc-takeoff-sinapi](https://github.com/martsamd/ifc-takeoff-sinapi).
Here there is only the auditor: corpus, harness and verdict.

_Em português: [README.pt-BR.md](README.pt-BR.md) · [RELATORIO_AUDITORIA.pt-BR.md](RELATORIO_AUDITORIA.pt-BR.md) · Relatório: [RELATORIO_AUDITORIA.md](RELATORIO_AUDITORIA.md)_

---

## 1. Why audit your own engine

Because the expensive failure mode in budgeting is not getting the multiplication wrong. It is **a
plausible number, computed over a model that did not say what it needed to say** — a wall budgeted as
solid because the door was never linked as an opening looks exactly like a correct budget.

An engine like this can only be evaluated in two ways: against a human budget (which does not exist —
none of these models has a published budget) or **against an adversarial corpus that nobody chose to
please it**. This repository is the second one.

## 2. The corpus

| | |
|---|---|
| Models | **41** |
| Schemas | IFC4 **17** · **IFC4X3 13** · IFC2X3 **11** |
| Size | 34,6 MB |
| Source | buildingSMART, buildingSMART-community, KIT/ArchiCAD, real-world projects |
| Vendors represented | Revit, ArchiCAD (2 of 3 testable vendors; SketchUp has no public sample) |
| Run | ~4 min, 6 parallel processes |
| **File-open failures** | **0** |

IFC4X3 is the strongest result and should not be buried under the defects: it is the schema most
commercial tools still cannot read, and it opens.

**Schema independence, to the cent.** The same building exported in the three schemas:

| Scene | IFC2X3 | IFC4 | IFC4X3 |
|---|---|---|---|
| Building-Architecture | R$ 52.608,15 | R$ 52.608,16 | R$ 52.608,16 |
| Building-Structural | R$ 11.862,74 | R$ 11.862,74 | R$ 11.862,74 |
| Infra-Bridge | R$ 314.604,84 | R$ 314.604,84 | R$ 314.604,84 |

One cent in 52 thousand is floating-point rounding. The engine does not depend on the file's schema.

**Wall coverage in a real project: 100%.**

| Model | Walls in the IFC | Budgeted | Area |
|---|---|---|---|
| `Duplex_A_20110907` (IFC2X3, two-storey house) | 57 | **57** | 694,79 m² |
| `AC20-FZK-Haus` (IFC4, ArchiCAD) | 13 | **13** | 190,47 m² |
| `AC20-Institute-Var-2` (IFC4, ArchiCAD) | 121 | **121** | 2.378,62 m² |

## 3. The four defects

### D1 — CRITICAL: a road budgeted as a building, with the gate approving

`IFC4__Infra-Road.ifc`. The file has **32 `IfcSlab` with `ObjectType` = `pavement`, `subgrade`,
`subgradebed`, `core`** — pavement layers. The engine reads every `IfcSlab` as a building slab.

```
conferencia.py → 0 BLOQUEIA · 0 ALERTA · "pode orcar"
analitico.py   → R$ 319.108,49 direto · R$ 398.885,61 com BDI 25%
    Concreto fck 25 MPa — lajes, vigas e pilares   158,24 m³
    Forma de madeira — estrutura                   949,46 m²
    Aço CA-50 — estrutura                       14.241,89 kg
```

`PredefinedType` is `None` in all 32, so there is no normalized attribute separating pavement from slab:
the only signal is `ObjectType`, free text. It is **the exact failure the project's README says it
exists to prevent**.

### D2 — SEVERE: the gate did not run on the command line

The same file the gate declared unsafe was budgeted by the next script. The README stated
*"the gate runs before the price"* — true inside `servico/app.py`, false on the command line, which is
what **the README's own Quickstart taught you to run**.

```
conferencia.py → exit 2 · "[BLOQUEIA] ESTRUTURA_SEM_VOLUME"
                           "VEREDITO: nao fechar preco com este arquivo."
analitico.py   → R$ 255.251,67
```

The user followed the documentation, got a block that blocked nothing, and walked away with a number.

### D3 — MEDIUM: 23 of 41 models ended in a traceback

The detection was right, the mechanism was not: a **foreseen** condition (a model with no budgetable
wall) came out as an unhandled exception. And that is not the exceptional path, it is the common one —
most real-world IFCs are MEP, infrastructure or architecture without masonry.

### D4 — SEVERE: drywall and steel frame budgeted as ceramic block

The engine had **a single wall system**, chosen by nearest thickness. The corpus exposed it:

```
103346   97.05 x 402.00 =  39.014,10   DryWall_DoublePlanked_125mm - alvenaria bloco 14x19x29
103346   97.05 x  30.28 =   2.938,67   Attica_Insulation_Aluminium_269mm - alvenaria bloco 19x19x39
```

Two errors in one line: drywall getting a ceramic-block build-up, and a roofing/insulation element
becoming a wall. The gate emitted `[ALERTA] PAREDE_SEM_TIPO`, which is about *missing data* — with the
material declared, as in drywall, there was no alert at all.

Scope: 3 models, 264 walls, **R$ 2,8 million budgeted with the wrong system**.

### D5 — CRITICAL: a half file budgeted with a green verdict

This one did not show up in the corpus — it showed up when I went to test what the report listed as
untested: *deliberately corrupted files*.

`ifcopenshell` **does not complain** about a truncated IFC. The parser stops where the text ends and
returns a smaller model — and a smaller model, to the gate, is indistinguishable from a simpler building.

`casa_vaos.ifc` cut in half (6.182 of 12.364 bytes):

```
4 paredes | 0 lajes | 0 pilares | 0 vigas
0 portas | 0 janelas | 0 vaos | 1 niveis

  0 BLOQUEIA  ·  0 ALERTA
  VEREDITO: pode orcar.
custo direto R$ 19.900,94 - BDI 25% - TOTAL R$ 24.876,17
```

The whole file costs **R$ 43.573,23**. The truncated one came out 54% cheaper, without a single alert,
and did not even trigger `SEM_VOES` — because the filter requires a door present with no opening,
and the truncation had erased the doors too.

**Fix:** the gate reads the `END-ISO-10303-21` terminator before measuring anything. Without it →
`ARQUIVO_INCOMPLETO`, exit 2. A file that ends correctly but does not open → `ARQUIVO_ILEGIVEL`. A
nonexistent file no longer prints a traceback. Five new tests (`TestArquivoIncompleto`).

**False positives? None.** All 41 models in the corpus end with the terminator, and the full re-run
after the fix gave **exactly the same classes** — 29 refusals, 12 budgeted, file by file.

## 4. Before and after

The four defects were closed on the same day, in three commits with a test each:

| | Before | After |
|---|---|---|
| CRASH (traceback) | 23–24 | **0** |
| Budgeted (OK) | 16–17 | 12 |
| Refused by the gate | 1 | **29** |
| Read failures | 0 | 0 |

- **D1** — `LAJE_DE_PAVIMENTO` blocks. The road that came out at R$ 319.108,49 is no longer budgeted.
- **D2** — `analitico.py` runs `conferir()` before budgeting. The Duplex requires `--forcar`; and then it
  comes out at R$ 148.004,72, not R$ 255.251,67.
- **D3** — `SemQuantitativo` (subclass of `ValueError`), clean message and exit 2. Zero tracebacks.
- **D4** — `sistemas.py` decides the build-up by construction system, with 11 verified SINAPI codes.
  Drywall is no longer block: Klassiqua dropped from R$ 933.537,79 to R$ 520.020,15.

**Found in the process:** `RETAININGWALL` was budgeted as block masonry. A retaining wall requires
reinforced concrete, formwork, drainage and waterproofing — it now refuses and says so.

**A consequence that changes the product:** the engine now refuses **29 of 41** models (the final number,
in `resultados.csv`; the report's table recorded 30/11 before the concrete-wall fix, which returned
VIVIENDA to the budgeting path). That is correct — most real IFCs are not buildings — but the pitch
changes. It is no longer *"budgets any IFC"*; it is *"tells you what cannot be budgeted and why"*.

## 5. The proof the corpus gave: volume

Phase 5 compares **element by element** against the quantities declared by the model's author. An equal
total can be two compensating errors; an equal element is the same measurement.

| model | volumes | median | ≤ 5% |
|---|---|---|---|
| `Ifc4_Revit_STR` | 410 | **0,22%** | **410/410** |
| `Ifc4_Revit_ARC` | 37 | **0,00%** | **37/37** |
| `Ifc4_SampleHouse` | 2 | 0,00% | 2/2 |
| **total** | **449** | — | **449/449** |

**Volume: 449 of 449 within 5%, median 0,22%.** It is the strongest claim the project has about
numerical correctness — and it exists only because the unit came to be read and checked instead of
assumed.

Walls: **41 of 58**. The 17 divergences are not measurement error, they are the opening effect —
`Revit_ARC` declares only `NetSideArea`, an already net area, and the engine measures gross.

## 6. The auditor's two mistakes

They stay in the report because they are the reason an audit of the audit exists.

**Mistake 1 — the engine read "50%" of the walls.** False. I added `by_type("IfcWall")` to
`by_type("IfcWallStandardCase")`, and the first **already includes** the second. Every wall counted twice.
The real coverage was 100%. The code itself already documented this mistake in a comment.

**Mistake 2 — phase 5 "failed" 21 of 47 walls.** False. I was comparing **measured gross area against
declared net area**. A wall with a large opening looks like a 7× error because the difference *is* the
opening. One of the "failed" walls measured 6,404 m against a declared `Length` of 6.404 mm — exact.

**The rule that came out of it: suspect the auditor before the audited.** A report that had stopped at
the first table would have accused the engine of a defect that belonged to the auditor.

## 7. Declared limits

- **12 of the 41 have walls.** The other 29 test the refusal path, not the budgeting path. Quantity
  comparison is only valid on the 12.
- **Real projects: 2.** Too few to generalize; enough to state that there is no gross error.
- **No comparison against a human budget.** What was measured is *consistency* across schemas and
  across disciplines, and adherence to the declared `Qto` — not absolute correctness. A number
  consistent with the model can still be wrong against the job.
- **Not tested:** SketchUp (no trustworthy public sample), models above 10,5 MB, deliberately corrupted
  files, the web service.
- **Open:** steel frame and wood frame still have no SINAPI build-up — priced by quotation, and in a
  tender that becomes "COTAÇÃO", not a number.

## 8. Reproducing

```bash
cd _auditoria_ifc

python baixar.py          # baixa o corpus (público, CC BY 4.0)
python inventario.py      # schema, entidades-chave, tempo de abertura por arquivo
python motor.py           # roda gate + orçamento nos 41 e classifica
                          # (OK / RECUSA / CRASH / ZERO / TIMEOUT / SEM_PRECO)
python motor.py Infra     # filtra por nome: roda só os modelos que casam
python fase5.py ifcs/Ifc4_Revit_ARC.ifc   # compara elemento por elemento contra o Qto
```

Outputs: `inventario.csv` (41 lines), `resultados.csv` (41 lines), `RELATORIO_AUDITORIA.md`.

Requirements: `ifcopenshell`. The audited engine ([ifc-takeoff-sinapi](https://github.com/martsamd/ifc-takeoff-sinapi)) must be cloned next to this repo as `../bim_orcamento` (the path the harness expects).

**Second corpus and vocabulary sweep:**

```bash
python baixar_extra.py --listar   # 53 modelos de autores/exportadores diferentes
python baixar_extra.py            # baixa para ifcs_extra/
python varredura.py ifcs_extra    # vocabulário: material, ObjectType, laje
IFC_DIR=./ifcs_extra RESULTADOS=./resultados_extra.csv python motor.py
```

**Not versioned in this repository** (large binaries, and the downloader regenerates them):
`ifcs/` (35 MB), `ifcs_extra/` (109 MB) and `br_novos/` (34 MB — the three public Revit exports
used in phase 5: `Ifc4_Revit_ARC`, `Ifc4_Revit_STR`, `Ifc4_SampleHouse`).
`br_novos/` has 81 distinct names and the same behaviour: 4 budgetable materials and
17 correct refusals (wood studs, SIP/OSB panel, cladding, gypsum, air).

## 10. Naming sweep (after D5)

IFC **has no construction-system code**. `IfcWall.PredefinedType` is an enum of function
(`SOLIDWALL`, `PARTITIONING`, `SHEAR`, `RETAININGWALL`), not of system: there is no `CAST_CONCRETE`
and no `MASONRY`. Measured in the corpus: **0 of 492 walls** have the attribute filled — 423 with `None` and
69 in IFC2X3, where the attribute does not exist in the schema. `IfcClassificationReference` exists and is used
(133 references in 29 models), but it classifies the product by an external system, not the wall by
construction system.

What exists is the exporter library's vocabulary, structured as `family_attribute`:
`concrete_reinforced_in-situ` versus `concrete_reinforced_prefab`. I swept **all** the vocabulary of the
41 models — 19 distinct names in wall layers, 10 wall `ObjectType`s, 17 `IfcSlab` combinations, 30 materials in any structural element — and adjudicated name by name:

| # | Name | Before | After | State |
|---|---|---|---|---|
| E1 | `concrete_reinforced_in-situ` | refuses (unknown) | cast-in-place concrete (composite) | latent: 0 wall layers |
| E2 | `stone_sand-lime` | refuses | concrete block, `aprox` declared | latent |
| E3 | `Bloco de Concreto Estrutural` | **partition** block (R$ 141,46/m²) | structural (R$ 165,63/m²) | latent: −14,6% |
| E4 | `bridge deck` / `approach slab` without the word "road" | **building slab** | pavement → gate blocks | latent |
| E5 | `CMU Residential Unit` | refuses | concrete block, `aprox` | latent |

**Zero active wrong prices in the 41 models.** All five were **latent**: the corpus never
exercises those names on a budgeted wall. Closing the five moved the suite from 68 tests to **81**.

**What was left open on purpose:**

- `deck` outside the pavement list: a wooden deck on a leisure area is a building slab.
- `Foundation - Concrete (417mm)` falls into concrete block because of the `concrete` token and is then
  refused for thickness out of range (>4 cm from the nearest block). Right result, wrong reason. With
  no model to prove the fix, it is left alone.
- `Basic Wall:Exterior - Brick on Block` is a composite wall (brick on block) and is budgeted as
  ceramic without declaring an approximation.
- `Insulation_MineralWool_InDryWall` matches `drywall` by substring (`inDryWall`). Harmless today,
  accidental.

The vocabulary here is **this corpus's** (19 wall materials), not the world's. The sweep is
reproducible: `_vocabulario.json` and `_mats_por_tipo.json` hold the extraction.

## 11. Second corpus — 53 new models (vocabulary sweep)

The first corpus's vocabulary was small: 19 wall materials. A second batch was downloaded from the same
source with **different authors and exporters** — 53 models, 109 MB, including Dutch subcontractors (XELLA, YTONG, GEELEN, WILLEMSEN, BERTNS, WAARDO), one Estonian model,
Revit NL, Clinic, Esplanades and the IFC4X3 development file.

| | before | after |
|---|---|---|
| Unknown wall material | 23 of 30 | **16 of 30** |
| Unknown wall `ObjectType` | 25 of 34 | **11 of 34** |
| Models with class CRASH | 9 | **0** |
| Green gate + refused budget | 11 | **0** |
| Clean refusals | 27 | **47** |

**E6 — `beton` became concrete block.** `Basic Wall:CL_28_beton_214mm_(C20/25)` was
classified as 19 cm concrete block (R$ 139,94/m²) while being a cast-in-place concrete wall
(R$ 172,42/m²): **−18,8%**. The cause: `concrete`/`beton` were in the *block* token list in the
type fallback. Now `concrete block`/`bloco`/`CMU` keep the block and bare `concrete`/`beton` go to
cast-in-place concrete. `Foundation - Concrete (417mm)` changed too.

**E7 — Dutch and Estonian vocabulary.** `Kipsplaat`, `gipsplaat`, `kalkzandsteen`, `Silka`,
`metselwerk`, `kergplokk` — **161 walls** of calcium silicate (269 material layers) and
**150 walls** of brick masonry were refused because of language, not ambiguity. Plus 417
drywall layers in Estonian/Dutch.

**E8 — green gate with an impossible price.** The 11 YTONG models have 30 walls represented
**only as `Axis`** (a 2-point curve, no area) and no `IfcQuantity`. The gate said "pode orçar"
and the budget answered "não tem quantitativo aproveitável". New block `PAREDE_SEM_GEOMETRIA`.

**E9 — auditor error, again.** The 9 "CRASH" entries were `ifcopenshell`'s destructor printing
`Exception ignored while calling deallocator ... KeyError` to stderr after the gate had already
exited with 2. The classifier counted any `Traceback` as a crash. Fixed with
`tem_traceback()`, which ignores the destructor block, and a new class `RECUSA_TARDIA` for the
green-gate + refused-budget case.

**What remains unknown, and is a correct refusal:** metal studs, insulation (3 Estonian
spellings), OSB, vapour barrier, ceiling, laminate, wall tile, toilet partition,
`Raudbetoon`/`beton_C20/25` (reinforced concrete without distinguishing cast-in-place from precast) and `hout`
(wood without distinguishing finish from structure). Refusing is the right answer: the name does not decide
the system.

**Limit of this sweep:** the vocabulary is now EN/NL/ET/DE/PT. **No Brazilian model** —
Revit pt-BR, TQS, AltoQi, Eberick still have no public sample. That is the next gap, and the only one that
matters to anyone budgeting a job in São Paulo.

---

## Model license

CC BY 4.0 — buildingSMART, buildingSMART-community and KIT. Use here is validation, not commercial
redistribution.
