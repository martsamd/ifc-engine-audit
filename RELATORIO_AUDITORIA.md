# External audit of the IFC → budget engine

**41 models · 3 schemas · 34,6 MB · 2 vendors + 2 real projects**
Run on 2026-11-12 against the IFC → budget engine ([ifc-takeoff-sinapi](https://github.com/martsamd/ifc-takeoff-sinapi))

---

## 1. Summary

### 1.1 As of the audit date (2026-11-12) — historical record

| Class | Models | % |
|---|---|---|
| **OK** — budget produced | 17 | 41% |
| **CRASH** — unhandled exception | 23 | 56% |
| **RECUSA** — gate blocked (exit 2) | 1 | 2% |
| File read failure | **0** | 0% |

### 1.2 Current state — re-run on 2026-11-17

| Class | Models | % |
|---|---|---|
| **OK** — budget produced | 12 | 29% |
| **RECUSA** — gate blocked (exit 2) | 29 | 71% |
| **CRASH** — unhandled exception | **0** | 0% |
| File read failure | **0** | 0% |

Command: `python motor.py` (41 models, ~4 min). The `resultados.csv` from 2026-11-13 and today's give
the same result — 12/29/0 is not fluctuation, it is the engine's stable state after the §8 fixes.

**The drop from 17 to 12 budgeted is not a regression: it is the gate catching what used to pass
silently.** The concrete case is `IFC2X3__Duplex_A_20110907`, the two-storey house that §2 lists as
"100% of walls covered". It now refuses:

```
[BLOQUEIA] ESTRUTURA_SEM_VOLUME
    29 elemento(s) de concreto (21 lajes, 0 pilares, 8 vigas) sem volume declarado
    porque: concreto, forma e aco saem do volume. Sem ele a estrutura custa R$ 0,00
            e o total fecha como se estivesse completo.
```

In the 12/11 audit that same file appeared as **OK** — with 57 walls budgeted and the concrete
structure at R$ 0,00 inside the total. That was the failure mode the project's README says it exists to
prevent, and the new gate prevents it. Less coverage, an honest budget.

### 1.3 Why 71% refusal is the right number

Of the 29 refused, **18 are infrastructure models** (`Infra-Road`, `Infra-Rail`, `Infra-Bridge`,
`Infra-Electrical`, `Infra-Plumbing`, `Infra-Landscaping` in the three schemas). A building budget
engine **must** refuse pavement, railway and bridge — it was exactly defect D1 in §3 that had to be
closed for it to refuse them.

| Category in the corpus | OK | RECUSA | Is refusal the correct behaviour? |
|---|---|---|---|
| Infra: bridge, road, railway, electrical, plumbing, landscaping | 0 | 18 | **yes** — outside the engine's scope |
| Building MVD (schema sample, includes HVAC/Landscaping/tessellation) | 6 | 6 | **yes** — MEP and geometry with no building |
| Real architecture project | 2 | 1 | **partially** — the Duplex fails on structure without volume |

Narrowing the denominator to what the engine sets out to do (Building + real projects + the rest),
it is **12 of 23 = 52%**, and the only refusal that is a real house is the Duplex from §1.2.

**No file failed to open.** IFC2X3, IFC4 and IFC4X3 — including 4X3, which most commercial tools still
do not read. That is the audit's strongest result and should not be buried under the defects.

## 2. What passed, with numbers

**Wall coverage: 100% in the three real projects** (measurement from the 12/11 audit; today
`Duplex_A` refuses for concrete structure with no declared volume — see §1.2).

| Model | Walls in the IFC | Budgeted by the engine | Area |
|---|---|---|---|
| `Duplex_A_20110907` (IFC2X3, two-storey house) | 57 | **57** | 694,79 m² |
| `AC20-FZK-Haus` (IFC4, ArchiCAD) | 13 | **13** | 190,47 m² |
| `AC20-Institute-Var-2` (IFC4, ArchiCAD) | 121 | **121** | 2.378,62 m² |

**Schema independence: identical to the cent.** The same building exported in the three schemas:

| Scene | IFC2X3 | IFC4 | IFC4X3 |
|---|---|---|---|
| Building-Architecture | R$ 52.608,15 | R$ 52.608,16 | R$ 52.608,16 |
| Building-Structural | R$ 11.862,74 | R$ 11.862,74 | R$ 11.862,74 |
| Infra-Bridge | R$ 314.604,84 | R$ 314.604,84 | R$ 314.604,84 |

One cent of difference in 52 thousand is floating-point rounding. **The engine does not depend on the
file's schema** — and that is a claim almost no competitor can make.

**MEP models are blocked correctly.** HVAC, Electrical and Plumbing received
`[BLOQUEIA] SO_INSTALACOES` with exit 2.

## 3. Defects found, in order of severity

### D1 — CRITICAL: a road model budgeted as a building, with a green gate

`IFC4__Infra-Road.ifc` — buildingSMART's road scene.

```
conferencia.py → 0 BLOQUEIA · 0 ALERTA · "pode orcar"
analitico.py   → R$ 319.108,49 direto · R$ 398.885,61 com BDI 25%
   Concreto fck 25 MPa - lajes, vigas e pilares   158,24 m³   R$ 101.264,57
   Forma de madeira - estrutura                   949,46 m²   R$  96.218,20
   Aco CA-50 - estrutura                       14.241,89 kg   R$ 121.625,72
```

The file has **32 `IfcSlab` with `ObjectType` = `pavement`, `subgrade`, `subgradebed`, `core`** —
road pavement layers. The engine reads every `IfcSlab` as a building slab and applies a concrete, wood
formwork and CA-50 steel build-up. `PredefinedType` is `None` in all 32, so there is no way to tell by
the normalized attribute: the only signal is `ObjectType`, free text.

**It is the exact failure the project's README says it exists to prevent**: a plausible, large number,
with the gate approving. A R$ 398 thousand "job" budget for a pavement model.

Minimum fix: the gate needs a check that refuses any `IfcSlab` whose `ObjectType` contains
`pavement|subgrade|core|course|road`, and the budget must emit a pending item instead of applying a
building build-up.

### D2 — SEVERE: the gate is not applied on the command line

`IFC2X3__Duplex_A_20110907.ifc` — real project, two-storey house:

```
conferencia.py → exit 2 · "[BLOQUEIA] ESTRUTURA_SEM_VOLUME"
                 exit 2 · "[ALERTA] COBERTURA_SEM_COMPOSICAO"
                 "VEREDITO: nao fechar preco com este arquivo."
analitico.py   → R$ 255.251,67
```

The same file the engine declares unsafe is budgeted by the next script. The README states
"*the gate runs before the price*", but that only holds inside `servico/app.py`. On the command
line — which is what **the README's Quickstart teaches you to run** — there is no coupling.

Consequence: the user follows the documentation, receives a block that stops nothing, and leaves with
a number. Fix: `analitico.py` must call `conferir()` before budgeting and exit with the gate's verdict,
or require an explicit `--forcar`.

### D3 — MEDIUM: 56% of the models end in a traceback instead of a diagnosis

23 of 41 models. Always the same path:

```
File "analitico.py", line 136, in orcar
    raise ValueError("o modelo não tem quantitativo aproveitável — "
ValueError: o modelo não tem quantitativo aproveitável — verifique unidade,
            área de parede e tipos de elemento
```

The message is good and the detection is right. The **mechanism** is wrong: a foreseen condition
(a model with no budgetable wall) comes out as an unhandled exception, with a traceback, instead of a
clean message and exit 2 — the same convention the gate already uses.

This matters because **that is not the exceptional path, it is the common one**: most real-world IFCs
are MEP, infrastructure or architecture without masonry models. A new user sees a traceback the second
time they use the tool.

### D4 — SEVERE: drywall and steel frame are budgeted as ceramic block masonry

The engine has **a single wall system**. The build-ups in `analitico.py` are five: `103346` ceramic
block partition masonry, `87878` render coat (chapisco), `103675` concrete, `92419` wood formwork,
`92765` CA-50 steel. The blocks are four: 9×19×29, 14×19×29, 14×19×39, 19×19×39. There is no build-up
for drywall, steel frame, wood frame or cast-in-place concrete wall.

The block is chosen by nearest thickness
(`min(BLOCO_POR_ESPESSURA, key=lambda e: abs(e - espessura))`). **There is no construction-system
detection anywhere.**

The corpus exposed this. The three `Klassiqua Office` models have 240 layers of
`GypsumBoard_Drywall_12.5mm`, 54 of `Metal - Stud Layer` and 60 of mineral wool. Real output:

```
103346   97.05 x 402.00 =  39.014,10   DryWall_DoublePlanked_125mm - alvenaria bloco 14x19x29
103346   97.05 x  30.28 =   2.938,67   Attica_Insulation_Aluminium_269mm - alvenaria bloco 19x19x39
```

Two things wrong in the same budget line:

1. **The 12,5 cm drywall wall received a 14×19×29 ceramic block build-up.** They are systems with
   different cost, schedule and supply chain; the number comes out wrong in either direction.
2. **`Attica_Insulation_Aluminium_269mm` — a roofing/insulation element — also became block
   masonry.** It is not a wall.

The gate emitted `[ALERTA] PAREDE_SEM_TIPO` ("64 de 88 walls without IfcMaterialLayerSet"), which is
about *missing data*, not *construction system*. With the material declared — and that is the drywall
case — there is no alert at all. Verdict: "pode orçar".

**Fix:** a construction-system table by material (`drywall|gypsum|plasterboard` → drywall build-up,
`metal stud|light steel` → steel frame, `concrete` → concrete wall) and, for unrecognised material,
**refuse with a pending item instead of assuming ceramic block**. It is the same philosophy the project
already applies to the rest: do not invent a number.

**Scope in the corpus:** 3 models, 264 walls, R$ 2,8 million budgeted with the wrong system.

## 4. Comparison by authoring tool

| Origin | Model | Walls | `IfcElementQuantity` | Result |
|---|---|---|---|---|
| **ArchiCAD 20** (KIT) | FZK-Haus | 13/13 (100%) | **176** | OK, R$ 188.930,98 |
| **ArchiCAD 20** (KIT) | Institute-Var-2 | 121/121 (100%) | **2.221** | OK, R$ 2.490.119,73 |
| **Revit** (buildingSMART) | Simple-Scene ×10 | 100% | 7–15 | OK |
| **Export without classification** | Infra-Rail, Infra-Landscaping | 0 (73 and 91 proxies) | 0 | falls into D3 |
| **SketchUp** | — | — | — | **not tested: no public sample exists** |

**The difference that matters is not the classification — it is the declared quantity.** ArchiCAD
exports quantities in abundance (176 and 2.221 `IfcElementQuantity`); the Revit samples barely declare
any. The engine reads 100% in both because it measures from the geometry when the `Qto` does not
exist — which is the right design decision, and the test confirms that it works.

SketchUp could not be tested: there is no trustworthy public IFC from that origin. The "geometry
without classification" case was covered by the proxy models, and the result is D3.

## 5. One mistake of mine, on the record

The first reading of the inventory indicated the engine read **50% of the walls** in the three real
projects (13/26, 121/242, 57/113). It was a measurement error: I added `by_type("IfcWall")` to
`by_type("IfcWallStandardCase")`, and the first **already includes** the second — every wall counted
twice. It is exactly the error the code itself documents in a comment (`"Somar os dois duplicava
cada parede do modelo — 34 paredes onde existiam 17"`).

It stays in the report because it is the practical demonstration of why an audit needs triage: a report
that had stopped at the first table would have accused the engine of a defect that belongs to the
auditor.

## 6. Limits of this audit

- **12 of the 41 have walls.** The other 29 test the refusal or error path, not the budgeting path.
  Quantity comparison is valid only on the 12.
- **Real-project sample: 2** (Duplex and Institute-Var-2). Too few to claim generalization; enough to
  claim there is no gross measurement error.
- **No validation against a human budget.** None of these models has a published budget. What was
  measured was consistency (across schemas, across disciplines), not absolute correctness.
- **No real IFC4 without quantities, no building IFC4X3 beyond the 3 Klassiqua.**
- **Not tested:** SketchUp, models above 10,5 MB, deliberately corrupted files, and the web service
  (`servico/app.py`).

## 7. Recommendation

Three fixes, in order of return:

1. **D1** — block pavement `IfcSlab` in the gate. Without that, the engine emits a large, wrong number
   with approval, which is the worst possible failure mode for a product whose selling point is
   precisely not doing that.
2. **D2** — couple the gate to `analitico.py`. One call line and one `--forcar`.
3. **D3** — replace the `raise` with a message + exit 2. Cosmetic in code, huge in first
   impression: it is what 56% of users see.

After that, the README can state with numbers what today it states out of conviction: 41 models, 3
schemas, 0 read failures, 100% wall coverage in a real project, and cost identical to the cent across
IFC2X3, IFC4 and IFC4X3.

---

### Generated attachments

- `inventario.csv` — 41 models: schema, size, key entities, open time
- `resultados.csv` — class, exit code, blocks, alerts, walls, cost, time, error
- `motor.py`, `inventario.py`, `baixar.py` — reproducible in `C:\Users\amdre\Dev\_auditoria_ifc`

Model license: CC BY 4.0 (buildingSMART / buildingsmart-community / KIT).

---

## 8. Update — defects closed (same day)

The four defects in this audit were fixed in three commits
(`9ba0e48`, `7852ab6`, `991750a`), each with a test. Corpus state afterwards:

| | Before the fix | After |
|---|---|---|
| CRASH (traceback) | 23 to 24 | **0** |
| Budgeted (OK) | 16–17 | 11 |
| Refused (gate) | 1 | **30** |
| Read failures | 0 | 0 |

**D1 closed** — `LAJE_DE_PAVIMENTO` blocks; the road that came out at
R$ 319.108,49 is now not budgeted.

**D2 closed** — `analitico.py` runs `conferir()` before budgeting; the Duplex that
came out at R$ 255.251,67 with an active block now requires `--forcar`, and then comes out
at R$ 148.004,72.

**D3 closed** — `SemQuantitativo` (subclass of `ValueError`) and a message with
exit 2. Zero tracebacks in the 41 models.

**D4 closed** — `sistemas.py` decides the build-up by construction system, with
11 verified SINAPI codes (ceramic 4 thicknesses, concrete block 3,
structural 2, cellular 2, drywall 3). Drywall is no longer ceramic block:
Klassiqua dropped from R$ 933.537,79 to R$ 520.020,15.

**Found and closed in the process** — wall function. A retaining wall
(`PredefinedType RETAININGWALL`) was budgeted as block masonry; it now
refuses, declaring that it requires reinforced concrete, formwork, drainage and
waterproofing.

**Open** — steel frame and wood frame still have no SINAPI build-up (priced by
quotation; in a tender they become "COTAÇÃO", not a number). Phase 5, quantity comparison
against the declared `Qto`, has still not been run.

**Closed later** — concrete wall. The formwork code was located in the
SINAPI group "Paredes de Concreto — Fôrmas" (Concrete Walls — Formwork): **102576** (single-family,
R$ 6,18/m²) and **102573** (multi-storey, R$ 7,33/m²), official description
checked. With 99432/99435 (concreting, m³) and steel per NBR 16055 §17.3.1, the
wall became a composite build-up: VIVIENDA from R$ 5.204,60 (refusal) to
R$ 77.779,79.

**Recorded consequence:** the engine now refuses 30 of 41 models. That is
correct — most real-world IFCs are not buildings — but it changes the product's
pitch: it is no longer "budgets any IFC" and has become "tells you
what cannot be budgeted and why".

---

## 9. Phase 5 — engine quantity against declared quantity

The phase that was missing, run in `fase5.py`. It compares **element by element**,
not total against total: same wall, same slab, same measurement. An equal total can
be two compensating errors; an equal element is the same measurement.

Models with a declared `IfcElementQuantity` (Revit IFC4, three public files):

| model | walls | median | ≤5% | volumes | median | ≤5% |
|---|---|---|---|---|---|---|
| Ifc4_Revit_STR | 9 | **0,00%** | **9/9** | 410 | **0,22%** | **410/410** |
| Ifc4_Revit_ARC | 47 | 0,06% | 31/47 | 37 | **0,00%** | **37/37** |
| Ifc4_SampleHouse | 2 | 18,10% | 1/2 | 2 | 0,00% | 2/2 |
| **total** | **58** | — | **41/58 (71%)** | **449** | — | **449/449** |

**Volume: the engine gets 449 of 449 right.** Median 0,22% and no pair above
5%. It is the strongest proof this project has about numerical correctness, and it
exists only because the unit came to be read and checked.

**Walls: 41 of 58.** The 17 divergences are not measurement error — they are the
opening effect. `Revit_ARC` declares only `NetSideArea` (area already discounting openings),
and two walls receive more opening area than their own wall area. In one
of them the engine measures 6,404 m against a declared `Length` of 6.404 mm: exact.

**Auditor error, on the record:** the first version of this phase compared gross
area measured against declared net area and "failed" 21 of 47 walls,
including the exact ones. A wall with a large opening looks like a 7× error because the difference
IS the opening. Suspect the auditor before the audited.

**Open defect that phase 5 exposed — FIXED.** A wall whose measured opening exceeds
its own area. In `Revit_ARC` there are 2 groups (48,8 m² and 21,5 m² of excess).

Root cause diagnosed: the same `IfcOpeningElement` passes through several elements
and the export links the whole void to each of them. A 4,541 × 2,70 m wall
received an opening of 12,446 × 3,90 m that **only touches its corner** — the openings
that actually fit add up to 6,27 m², and the author declares 6,35 m² deducted.

Fix: deduct the **intersection** of the opening with the wall rectangle
(`geometria.sobreposicao_vao`), projecting the opening onto the wall axis and vertically.
A distinction that matters: `None` = could not be calculated (use the measured value); `0,0` =
calculated and there is no overlap — and zero is an answer, not a failure. Treating zero as
"don't know" was what deducted 48,54 m² from a 12,26 m² wall and erased it from the
budget.

The clipping is declared: `N vão(s) maiores que a parede: X m² RECORTADOS`.

After the fix: walls within 5% in `Revit_ARC` **32/47** (it was 30/47 with pure
refusal, 31/47 with nothing deducted). VIVIENDA: R$ 77.779,79 → R$ 79.869,35,
a delta that closes arithmetically (11,4 m² × 0,20 m = 2,28 m³).

**Declared limit, verified:** the 15 remaining walls outside 5% are not
measurement error. One of them (`CL_W1:493612`) **has no linked opening** and
still the author declares 24,78 m² against 34,97 m² gross. Revit deducts wall joints
and cuts from neighbouring elements, and the IFC **does not express that**
as `IfcRelVoidsElement`. The engine has no way to reproduce it; the alternative would be
to guess a deduction. It stays as a written limit, not as a hidden defect.
