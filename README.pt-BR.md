# Auditoria externa de um motor IFC → orçamento

**[PT]** Um engenheiro construiu um motor que transforma modelo IFC em orçamento com a tabela SINAPI.
Depois tentou destruí-lo com **41 modelos IFC reais**, de terceiros, em três schemas. Este repositório
é o registro dessa tentativa: os quatro defeitos que ela achou, os commits que fecharam cada um, os
dois erros do próprio auditor, e o que continua aberto.

**[EN]** An engineer built an IFC → budget engine (Brazilian SINAPI cost base) and then tried to break
it with **41 real third-party IFC models** across three schemas. This repo records that attempt: the
four defects it found, the commits that closed each one, the auditor's own two mistakes, and what is
still open.

O motor auditado está em [ifc-takeoff-sinapi](https://github.com/martsamd/ifc-takeoff-sinapi) (clone ao lado como `../bim_orcamento`). Aqui só existe o auditor: corpus, harness e veredito.

_English version: [README.md](README.md) · [RELATORIO_AUDITORIA.md](RELATORIO_AUDITORIA.md)_

---

## 1. Por que auditar o próprio motor

Porque o modo de falha caro em orçamento não é errar a multiplicação. É **um número plausível,
calculado sobre um modelo que não dizia o que precisava dizer** — uma parede orçada maciça porque a
porta nunca foi vinculada como abertura tem exatamente a cara de um orçamento correto.

Um motor assim só pode ser avaliado de duas formas: contra orçamento humano (não existe, nenhum
destes modelos tem orçamento publicado) ou **contra um corpus adversário que ninguém escolheu para
agradá-lo**. Este repositório é a segunda.

## 2. O corpus

| | |
|---|---|
| Modelos | **41** |
| Schemas | IFC4 **17** · **IFC4X3 13** · IFC2X3 **11** |
| Volume | 34,6 MB |
| Origem | buildingSMART, buildingSMART-community, KIT/ArchiCAD, obras reais |
| Fabricantes representados | Revit, ArchiCAD (2 de 3 fabricantes testáveis; SketchUp sem amostra pública) |
| Execução | ~4 min, 6 processos paralelos |
| **Falhas de abertura de arquivo** | **0** |

IFC4X3 é o resultado mais forte e não deve ser enterrado embaixo dos defeitos: é o schema que a
maioria das ferramentas comerciais ainda não lê, e ele abre.

**Independência de schema, ao centavo.** O mesmo edifício exportado nos três schemas:

| Cena | IFC2X3 | IFC4 | IFC4X3 |
|---|---|---|---|
| Building-Architecture | R$ 52.608,15 | R$ 52.608,16 | R$ 52.608,16 |
| Building-Structural | R$ 11.862,74 | R$ 11.862,74 | R$ 11.862,74 |
| Infra-Bridge | R$ 314.604,84 | R$ 314.604,84 | R$ 314.604,84 |

Um centavo em 52 mil é arredondamento de ponto flutuante. O motor não depende do schema do arquivo.

**Cobertura de parede em projeto real: 100%.**

| Modelo | Paredes no IFC | Orçadas | Área |
|---|---|---|---|
| `Duplex_A_20110907` (IFC2X3, sobrado) | 57 | **57** | 694,79 m² |
| `AC20-FZK-Haus` (IFC4, ArchiCAD) | 13 | **13** | 190,47 m² |
| `AC20-Institute-Var-2` (IFC4, ArchiCAD) | 121 | **121** | 2.378,62 m² |

## 3. Os quatro defeitos

### D1 — CRÍTICO: rodovia orçada como edificação, com o gate aprovando

`IFC4__Infra-Road.ifc`. O arquivo tem **32 `IfcSlab` com `ObjectType` = `pavement`, `subgrade`,
`subgradebed`, `core`** — camadas de pavimento. O motor lê todo `IfcSlab` como laje de edifício.

```
conferencia.py → 0 BLOQUEIA · 0 ALERTA · "pode orcar"
analitico.py   → R$ 319.108,49 direto · R$ 398.885,61 com BDI 25%
    Concreto fck 25 MPa — lajes, vigas e pilares   158,24 m³
    Forma de madeira — estrutura                   949,46 m²
    Aço CA-50 — estrutura                       14.241,89 kg
```

`PredefinedType` é `None` nos 32, então não há atributo normalizado que separe pavimento de laje: o
único sinal é `ObjectType`, texto livre. É **a falha exata que o README do projeto diz existir para
impedir**.

### D2 — GRAVE: o gate não rodava na linha de comando

O mesmo arquivo que o gate declarava inseguro era orçado pelo script seguinte. O README afirmava
*"the gate runs before the price"* — verdade dentro de `servico/app.py`, falso na linha de comando,
que é o que o **próprio Quickstart do README ensinava a rodar**.

```
conferencia.py → exit 2 · "[BLOQUEIA] ESTRUTURA_SEM_VOLUME"
                           "VEREDITO: nao fechar preco com este arquivo."
analitico.py   → R$ 255.251,67
```

O usuário seguia a documentação, recebia um bloqueio que não bloqueava nada e saía com um número.

### D3 — MÉDIO: 23 de 41 modelos terminavam em traceback

A detecção estava certa, o mecanismo não: uma condição **prevista** (modelo sem parede orçável) saía
como exceção não tratada. E esse não é o caminho excepcional, é o comum — a maioria dos IFCs do mundo
real é instalação, infraestrutura ou arquitetura sem alvenaria.

### D4 — GRAVE: drywall e steel frame orçados como bloco cerâmico

O motor tinha **um único sistema de parede**, escolhido por espessura mais próxima. O corpus expôs:

```
103346   97.05 x 402.00 =  39.014,10   DryWall_DoublePlanked_125mm - alvenaria bloco 14x19x29
103346   97.05 x  30.28 =   2.938,67   Attica_Insulation_Aluminium_269mm - alvenaria bloco 19x19x39
```

Dois erros numa linha: drywall recebendo composição de bloco cerâmico, e um elemento de
cobertura/isolamento virando parede. O gate emitiu `[ALERTA] PAREDE_SEM_TIPO`, que trata de *ausência
de dado* — com material declarado, como no drywall, não havia alerta nenhum.

Alcance: 3 modelos, 264 paredes, **R$ 2,8 milhões orçados com o sistema trocado**.

### D5 — CRÍTICO: arquivo pela metade orçado com veredito verde

Este não apareceu no corpus — apareceu quando fui testar o que o relatório declarava não testado:
*arquivos corrompidos de propósito*.

`ifcopenshell` **não reclama** de um IFC truncado. O parser para onde o texto acaba e devolve um
modelo menor — e modelo menor, para o gate, é indistinguível de um edifício mais simples.

`casa_vaos.ifc` cortado na metade (6.182 de 12.364 bytes):

```
4 paredes | 0 lajes | 0 pilares | 0 vigas
0 portas | 0 janelas | 0 vaos | 1 niveis

  0 BLOQUEIA  ·  0 ALERTA
  VEREDITO: pode orcar.
custo direto R$ 19.900,94 - BDI 25% - TOTAL R$ 24.876,17
```

O arquivo inteiro custa **R$ 43.573,23**. O truncado saiu 54% mais barato, sem um único alerta, e
nem sequer disparou o `SEM_VOES` — porque o filtro exige porta presente sem vão, e a truncagem
tinha apagado as portas também.

**Correção:** o gate lê o terminador `END-ISO-10303-21` antes de medir qualquer coisa. Sem ele →
`ARQUIVO_INCOMPLETO`, exit 2. Arquivo que termina certo mas não abre → `ARQUIVO_ILEGIVEL`. Arquivo
inexistente deixou de imprimir traceback. Cinco testes novos (`TestArquivoIncompleto`).

**Falso positivo? Nenhum.** Os 41 modelos do corpus terminam com o terminador, e a reexecução
completa depois da correção deu **exatamente as mesmas classes** — 29 recusas, 12 orçados, arquivo
por arquivo.

## 4. Antes e depois

Os quatro defeitos foram fechados no mesmo dia, em três commits com teste cada:

| | Antes | Depois |
|---|---|---|
| CRASH (traceback) | 23–24 | **0** |
| Orçados (OK) | 16–17 | 12 |
| Recusados pelo gate | 1 | **29** |
| Falhas de leitura | 0 | 0 |

- **D1** — `LAJE_DE_PAVIMENTO` bloqueia. A rodovia que saía por R$ 319.108,49 não é mais orçada.
- **D2** — `analitico.py` roda `conferir()` antes de orçar. O Duplex exige `--forcar`; e então sai por
  R$ 148.004,72, não R$ 255.251,67.
- **D3** — `SemQuantitativo` (subclasse de `ValueError`), mensagem limpa e exit 2. Zero tracebacks.
- **D4** — `sistemas.py` decide composição por sistema construtivo, com 11 códigos SINAPI
  verificados. Drywall deixou de ser bloco: Klassiqua caiu de R$ 933.537,79 para R$ 520.020,15.

**Descoberto no processo:** `RETAININGWALL` era orçado como alvenaria de bloco. Muro de arrimo exige
concreto armado, fôrma, drenagem e impermeabilização — agora recusa e declara isso.

**Consequência que muda o produto:** o motor passou a recusar **29 de 41** modelos (o número final,
em `resultados.csv`; a tabela do relatório registrou 30/11 antes da correção da parede de concreto,
que devolveu o VIVIENDA ao caminho de orçamento). Isso está certo — a maioria dos IFCs reais não é
edificação — mas o discurso muda. Ele deixou de ser *"orça qualquer IFC"* e passou a ser *"diz o que
não dá para orçar e por quê"*.

## 5. A prova que o corpus deu: volume

A fase 5 compara **elemento por elemento** contra o quantitativo declarado pelo autor do modelo.
Total igual pode ser duas compensações; elemento igual é a mesma medida.

| modelo | volumes | mediana | ≤ 5% |
|---|---|---|---|
| `Ifc4_Revit_STR` | 410 | **0,22%** | **410/410** |
| `Ifc4_Revit_ARC` | 37 | **0,00%** | **37/37** |
| `Ifc4_SampleHouse` | 2 | 0,00% | 2/2 |
| **total** | **449** | — | **449/449** |

**Volume: 449 de 449 dentro de 5%, mediana 0,22%.** É a afirmação mais forte que o projeto tem sobre
correção de número — e ela só existe porque a unidade passou a ser lida e conferida em vez de
presumida.

Parede: **41 de 58**. As 17 divergências não são erro de medição, são efeito de vão — o `Revit_ARC`
declara só `NetSideArea`, área já líquida, e o motor mede bruta.

## 6. Os dois erros do auditor

Ficam no relatório porque são a razão de existir auditoria de auditoria.

**Erro 1 — o motor lia "50%" das paredes.** Falso. Eu somei `by_type("IfcWall")` com
`by_type("IfcWallStandardCase")`, e o primeiro **já inclui** o segundo. Cada parede contada duas
vezes. A cobertura real era 100%. O próprio código já documentava esse erro num comentário.

**Erro 2 — a fase 5 "reprovou" 21 de 47 paredes.** Falso. Eu comparava **área bruta medida contra área
líquida declarada**. Parede com vão grande parece erro de 7× porque a diferença *é* o vão. Uma das
"reprovadas" media 6,404 m para uma `Length` declarada de 6.404 mm — exata.

**Regra que saiu disso: suspeitar do auditor antes do auditado.** Um relatório que tivesse parado na
primeira tabela teria acusado o motor de um defeito que era do auditor.

## 7. Limites declarados

- **12 dos 41 têm parede.** Os outros 29 testam o caminho de recusa, não o de orçamento. Comparação
  de quantidade só vale nos 12.
- **Projetos reais: 2.** Pouco para generalizar; suficiente para afirmar que não há erro grosseiro.
- **Nenhuma comparação contra orçamento humano.** O que foi medido é *consistência* entre schemas e
  entre disciplinas, e aderência ao `Qto` declarado — não correção absoluta. Um número consistente
  com o modelo pode continuar errado contra a obra.
- **Não testado:** SketchUp (sem amostra pública confiável), modelos acima de 10,5 MB, arquivos
  corrompidos de propósito, o serviço web.
- **Aberto:** steel frame e wood frame seguem sem composição SINAPI — preço por cotação, e em edital
  isso vira "COTAÇÃO", não número.

## 8. Reproduzir

```bash
cd _auditoria_ifc

python baixar.py          # baixa o corpus (público, CC BY 4.0)
python inventario.py      # schema, entidades-chave, tempo de abertura por arquivo
python motor.py           # roda gate + orçamento nos 41 e classifica
                          # (OK / RECUSA / CRASH / ZERO / TIMEOUT / SEM_PRECO)
python motor.py Infra     # filtra por nome: roda só os modelos que casam
python fase5.py ifcs/Ifc4_Revit_ARC.ifc   # compara elemento por elemento contra o Qto
```

Saídas: `inventario.csv` (41 linhas), `resultados.csv` (41 linhas), `RELATORIO_AUDITORIA.md`.

Requisições: `ifcopenshell`. O motor auditado ([ifc-takeoff-sinapi](https://github.com/martsamd/ifc-takeoff-sinapi)) precisa ser clonado ao lado deste repo como `../bim_orcamento`.

**Segundo corpus e varredura de vocabulário:**

```bash
python baixar_extra.py --listar   # 53 modelos de autores/exportadores diferentes
python baixar_extra.py            # baixa para ifcs_extra/
python varredura.py ifcs_extra    # vocabulário: material, ObjectType, laje
IFC_DIR=./ifcs_extra RESULTADOS=./resultados_extra.csv python motor.py
```

**Não versionado neste repositório** (binário grande, e o downloader regenera):
`ifcs/` (35 MB), `ifcs_extra/` (109 MB) e `br_novos/` (34 MB — os três exports públicos
do Revit usados na fase 5: `Ifc4_Revit_ARC`, `Ifc4_Revit_STR`, `Ifc4_SampleHouse`).
O `br_novos/` tem 81 nomes distintos e o mesmo comportamento: 4 materiais orçáveis e
17 recusas corretas (montante de madeira, painel SIP/OSB, revestimento, gesso, ar).

## 10. Varredura de nomenclatura (depois do D5)

O IFC **não tem código de sistema construtivo**. `IfcWall.PredefinedType` é enum de função
(`SOLIDWALL`, `PARTITIONING`, `SHEAR`, `RETAININGWALL`), não de sistema: não existe `CAST_CONCRETE`
nem `MASONRY`. Medido no corpus: **0 de 492 paredes** têm o atributo preenchido — 423 com `None` e
69 em IFC2X3, onde o atributo não existe no schema. `IfcClassificationReference` existe e é usado
(133 referências em 29 modelos), mas classifica produto por sistema externo, não a parede por
sistema construtivo.

O que existe é o vocabulário da biblioteca do exportador, com estrutura `família_atributo`:
`concrete_reinforced_in-situ` contra `concrete_reinforced_prefab`. Varri **todo** o vocabulário dos
41 modelos — 19 nomes distintos em camada de parede, 10 `ObjectType` de parede, 17 combinações de
`IfcSlab`, 30 materiais em qualquer elemento estrutural — e adjudiquei nome por nome:

| # | Nome | Antes | Depois | Estado |
|---|---|---|---|---|
| E1 | `concrete_reinforced_in-situ` | recusa (desconhecido) | concreto moldado (composta) | latente: 0 camadas de parede |
| E2 | `stone_sand-lime` | recusa | bloco de concreto, `aprox` declarada | latente |
| E3 | `Bloco de Concreto Estrutural` | bloco de **vedação** (R$ 141,46/m²) | estrutural (R$ 165,63/m²) | latente: −14,6% |
| E4 | `bridge deck` / `approach slab` sem a palavra "road" | **laje de edificação** | pavimento → gate bloqueia | latente |
| E5 | `CMU Residential Unit` | recusa | bloco de concreto, `aprox` | latente |

**Zero preço errado ativo nos 41 modelos.** Todos os cinco estavam **latentes**: o corpus nunca
exercita esses nomes em parede orçada. Fechar os cinco exigiu 68 testes → **81**.

**O que ficou aberto de propósito:**

- `deck` fora da lista de pavimento: deck de madeira de área de lazer é laje de edificação.
- `Foundation - Concrete (417mm)` cai em bloco de concreto por causa do token `concrete` e depois é
  recusado pela espessura fora da faixa (>4 cm do bloco mais próximo). Resultado certo, motivo
  errado. Sem modelo que prove o conserto, não se mexe.
- `Basic Wall:Exterior - Brick on Block` é parede composta (tijolo sobre bloco) e é orçada como
  cerâmico sem declarar aproximação.
- `Insulation_MineralWool_InDryWall` casa com `drywall` por substring (`inDryWall`). Inofensivo hoje,
  acidental.

O vocabulário aqui é o **deste corpus** (19 materiais de parede), não o do mundo. A varredura é
reproduzível: `_vocabulario.json` e `_mats_por_tipo.json` guardam a extração.

## 11. Segundo corpus — 53 modelos novos (varredura de vocabulário)

O vocabulário do primeiro corpus era pequeno: 19 materiais de parede. Foi baixado um segundo
lote da mesma fonte com **autores e exportadores diferentes** — 53 modelos, 109 MB, incluindo
subcontratados holandeses (XELLA, YTONG, GEELEN, WILLEMSEN, BERTNS, WAARDO), um modelo estoniano,
Revit NL, Clinic, Esplanades e o arquivo de desenvolvimento do IFC4X3.

| | antes | depois |
|---|---|---|
| Material de parede desconhecido | 23 de 30 | **16 de 30** |
| `ObjectType` de parede desconhecido | 25 de 34 | **11 de 34** |
| Modelos com classe CRASH | 9 | **0** |
| Gate verde + orçamento recusado | 11 | **0** |
| Recusas limpas | 27 | **47** |

**E6 — `beton` virava bloco de concreto.** `Basic Wall:CL_28_beton_214mm_(C20/25)` era
classificado como bloco de concreto de 19 cm (R$ 139,94/m²) sendo parede de concreto moldado
(R$ 172,42/m²): **−18,8%**. A causa: `concrete`/`beton` estavam na lista de tokens de *bloco* no
fallback por tipo. Agora `concrete block`/`bloco`/`CMU` ficam com o bloco e `concrete`/`beton`
sozinhos vão para concreto moldado. `Foundation - Concrete (417mm)` também mudou.

**E7 — vocabulário em holandês e estoniano.** `Kipsplaat`, `gipsplaat`, `kalkzandsteen`, `Silka`,
`metselwerk`, `kergplokk` — **161 paredes** de silicato de cálcio (269 camadas de material) e
**150 paredes** de alvenaria de tijolo eram recusadas por idioma, não por ambiguidade. Mais 417
camadas de gesso acartonado em estoniano/holandês.

**E8 — gate verde com preço impossível.** Os 11 modelos YTONG têm 30 paredes com representação
**apenas `Axis`** (curva de 2 pontos, sem área) e nenhuma `IfcQuantity`. O gate dizia "pode orçar"
e o orçamento respondia "não tem quantitativo aproveitável". Novo bloqueio `PAREDE_SEM_GEOMETRIA`.

**E9 — erro do auditor, de novo.** Os 9 "CRASH" eram o destrutor do `ifcopenshell` imprimindo
`Exception ignored while calling deallocator ... KeyError` no stderr depois de o gate já ter
saído com 2. O classificador contava qualquer `Traceback` como crash. Corrigido com
`tem_traceback()`, que ignora o bloco do destrutor, e uma classe nova `RECUSA_TARDIA` para o caso
gate-verde + orçamento-recusa.

**O que continua desconhecido, e é recusa correta:** montante metálico, isolamento (3 grafias
estonianas), OSB, barreira de vapor, forro, laminado, telha de parede, divisória sanitária,
`Raudbetoon`/`beton_C20/25` (concreto armado sem distinguir moldado de pré-moldado) e `hout`
(madeira sem distinguir acabamento de estrutura). Recusar é a resposta certa: o nome não decide
o sistema.

**Limite desta varredura:** o vocabulário agora é EN/NL/ET/DE/PT. **Nenhum modelo brasileiro** —
Revit pt-BR, TQS, AltoQi, Eberick continuam sem amostra pública. É o próximo furo, e o único que
importa para quem vai orçar obra em São Paulo.

---

## Licença dos modelos

CC BY 4.0 — buildingSMART, buildingSMART-community e KIT. Uso aqui é validação, não redistribuição
comercial.
