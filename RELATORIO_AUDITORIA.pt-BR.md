# Auditoria externa do motor IFC → orçamento

**41 modelos · 3 schemas · 34,6 MB · 2 fabricantes + 2 projetos reais**
Executado em 2026-11-12 contra o motor IFC → orçamento ([ifc-takeoff-sinapi](https://github.com/martsamd/ifc-takeoff-sinapi))

---

## 1. Sumário

### 1.1 Na data da auditoria (2026-11-12) — registro histórico

| Classe | Modelos | % |
|---|---|---|
| **OK** — orçamento produzido | 17 | 41% |
| **CRASH** — exceção não tratada | 23 | 56% |
| **RECUSA** — gate bloqueou (exit 2) | 1 | 2% |
| Falha de leitura do arquivo | **0** | 0% |

### 1.2 Estado atual — re-executado em 2026-11-17

| Classe | Modelos | % |
|---|---|---|
| **OK** — orçamento produzido | 12 | 29% |
| **RECUSA** — gate bloqueou (exit 2) | 29 | 71% |
| **CRASH** — exceção não tratada | **0** | 0% |
| Falha de leitura do arquivo | **0** | 0% |

Comando: `python motor.py` (41 modelos, ~4 min). O `resultados.csv` de 2026-11-13 e o de hoje dão
o mesmo resultado — 12/29/0 não é oscilação, é o estado estável do motor depois das correções da §8.

**A queda de 17 para 12 orçados não é regressão: é o gate pegando o que antes passava calado.** O
caso concreto é `IFC2X3__Duplex_A_20110907`, o sobrado que a §2 lista como "100% das paredes
cobertas". Ele agora recusa:

```
[BLOQUEIA] ESTRUTURA_SEM_VOLUME
    29 elemento(s) de concreto (21 lajes, 0 pilares, 8 vigas) sem volume declarado
    porque: concreto, forma e aco saem do volume. Sem ele a estrutura custa R$ 0,00
            e o total fecha como se estivesse completo.
```

Na auditoria de 12/11 esse mesmo arquivo aparecia como **OK** — com 57 paredes orçadas e a
estrutura de concreto a R$ 0,00 dentro do total. Era o modo de falha que o README do projeto diz
existir para impedir, e o gate novo o impede. Cobertura menor, orçamento honesto.

### 1.3 Por que 71% de recusa é o número certo

Dos 29 recusados, **18 são modelos de infraestrutura** (`Infra-Road`, `Infra-Rail`, `Infra-Bridge`,
`Infra-Electrical`, `Infra-Plumbing`, `Infra-Landscaping` nos três schemas). Um motor de orçamento
de edificação **deve** recusar pavimento, ferrovia e ponte — foi exatamente o defeito D1 da §3 que
precisou ser fechado para que recusasse.

| Categoria no corpus | OK | RECUSA | Recusa é o comportamento correto? |
|---|---|---|---|
| Infra: ponte, rodovia, ferrovia, elétrica, hidráulica, paisagismo | 0 | 18 | **sim** — fora do escopo do motor |
| Building MVD (amostra de schema, inclui HVAC/Landscaping/tessellation) | 6 | 6 | **sim** — instalações e geometria sem edificação |
| Projeto real de arquitetura | 2 | 1 | **parcial** — o Duplex cai por estrutura sem volume |

Recortando o denominador para o que o motor se propõe a fazer (Building + projetos reais + demais),
são **12 de 23 = 52%**, e o único recusado que é uma casa de verdade é o Duplex do §1.2.

**Nenhum arquivo falhou ao abrir.** IFC2X3, IFC4 e IFC4X3 — inclusive a versão 4X3, que a maioria das
ferramentas comerciais ainda não lê. Esse é o resultado mais forte da auditoria e não deve ser
enterrado embaixo dos defeitos.

## 2. O que passou, com números

**Cobertura de paredes: 100% nos três projetos reais** (medição da auditoria de 12/11; hoje o
`Duplex_A` recusa por estrutura de concreto sem volume declarado — ver §1.2).

| Modelo | Paredes no IFC | Orçadas pelo motor | Área |
|---|---|---|---|
| `Duplex_A_20110907` (IFC2X3, sobrado) | 57 | **57** | 694,79 m² |
| `AC20-FZK-Haus` (IFC4, ArchiCAD) | 13 | **13** | 190,47 m² |
| `AC20-Institute-Var-2` (IFC4, ArchiCAD) | 121 | **121** | 2.378,62 m² |

**Independência de schema: idêntica ao centavo.** O mesmo edifício exportado nos três schemas:

| Cena | IFC2X3 | IFC4 | IFC4X3 |
|---|---|---|---|
| Building-Architecture | R$ 52.608,15 | R$ 52.608,16 | R$ 52.608,16 |
| Building-Structural | R$ 11.862,74 | R$ 11.862,74 | R$ 11.862,74 |
| Infra-Bridge | R$ 314.604,84 | R$ 314.604,84 | R$ 314.604,84 |

Um centavo de diferença em 52 mil é arredondamento de ponto flutuante. **O motor não depende do
schema do arquivo** — e isso é uma afirmação que quase nenhum concorrente consegue fazer.

**Modelos de instalação são barrados corretamente.** HVAC, Electrical e Plumbing receberam
`[BLOQUEIA] SO_INSTALACOES` com exit 2.

## 3. Defeitos encontrados, em ordem de gravidade

### D1 — CRÍTICO: modelo rodoviário orçado como edificação, com gate verde

`IFC4__Infra-Road.ifc` — cena de rodovia do buildingSMART.

```
conferencia.py → 0 BLOQUEIA · 0 ALERTA · "pode orcar"
analitico.py   → R$ 319.108,49 direto · R$ 398.885,61 com BDI 25%
   Concreto fck 25 MPa - lajes, vigas e pilares   158,24 m³   R$ 101.264,57
   Forma de madeira - estrutura                   949,46 m²   R$  96.218,20
   Aco CA-50 - estrutura                       14.241,89 kg   R$ 121.625,72
```

O arquivo tem **32 `IfcSlab` com `ObjectType` = `pavement`, `subgrade`, `subgradebed`, `core`** —
camadas de pavimento rodoviário. O motor lê todo `IfcSlab` como laje de edifício e aplica composição
de concreto, forma de madeira e aço CA-50. `PredefinedType` é `None` nos 32, então não há como
distinguir pelo atributo normalizado: o único sinal é `ObjectType`, texto livre.

**É a falha exata que o README do projeto diz existir para impedir**: um número plausível, grande,
com o gate aprovando. Um orçamento de R$ 398 mil de "obra" para um modelo de pavimento.

Correção mínima: o gate precisa de uma verificação que recuse `IfcSlab` cujo `ObjectType` contenha
`pavement|subgrade|core|course|road`, e o orçamento precisa emitir pendência em vez de aplicar
composição de edifício.

### D2 — GRAVE: o gate não é aplicado na linha de comando

`IFC2X3__Duplex_A_20110907.ifc` — projeto real, sobrado:

```
conferencia.py → exit 2 · "[BLOQUEIA] ESTRUTURA_SEM_VOLUME"
                 exit 2 · "[ALERTA] COBERTURA_SEM_COMPOSICAO"
                 "VEREDITO: nao fechar preco com este arquivo."
analitico.py   → R$ 255.251,67
```

O mesmo arquivo que o motor declara inseguro é orçado pelo script seguinte. O README afirma
"*the gate runs before the price*", mas isso só vale dentro de `servico/app.py`. Na linha de
comando — que é o que o **Quickstart do README ensina a rodar** — não existe acoplamento.

Consequência: o usuário segue a documentação, recebe um bloqueio que não impede nada, e sai com um
número. Correção: `analitico.py` deve chamar `conferir()` antes de orçar e sair com o veredito do
gate, ou exigir `--forcar` explícito.

### D3 — MÉDIO: 56% dos modelos terminam em traceback em vez de diagnóstico

23 de 41 modelos. Sempre o mesmo caminho:

```
File "analitico.py", line 136, in orcar
    raise ValueError("o modelo não tem quantitativo aproveitável — "
ValueError: o modelo não tem quantitativo aproveitável — verifique unidade,
            área de parede e tipos de elemento
```

A mensagem éboa e a detecção está certa. O **mecanismo** está errado: uma condição prevista
(modelo sem parede orçável) sai como exceção não tratada, com traceback, em vez de mensagem limpa e
exit 2 — a mesma convenção que o gate já usa.

Isso importa porque **esse não é o caminho excepcional, é o caminho comum**: a maioria dos IFCs do
mundo real são modelos de instalação, infraestrutura ou arquitetura sem alvenaria. Um usuário novo
vê traceback na segunda vez que usa a ferramenta.

### D4 — GRAVE: drywall e steel frame são orçados como alvenaria de bloco cerâmico

O motor tem **um único sistema de parede**. As composições em `analitico.py` são cinco:
`103346` alvenaria de vedação bloco cerâmico, `87878` chapisco, `103675` concreto,
`92419` forma de madeira, `92765` aço CA-50. Os blocos são quatro: 9×19×29, 14×19×29,
14×19×39, 19×19×39. Não existe composição de drywall, steel frame, wood frame ou parede de
concreto moldado.

A escolha do bloco é por espessura mais próxima
(`min(BLOCO_POR_ESPESSURA, key=lambda e: abs(e - espessura))`). **Não há detecção de sistema
construtivo em lugar nenhum.**

O corpus expôs isso. Os três modelos `Klassiqua Office` têm 240 camadas de
`GypsumBoard_Drywall_12.5mm`, 54 de `Metal - Stud Layer` e 60 de lã mineral. Saída real:

```
103346   97.05 x 402.00 =  39.014,10   DryWall_DoublePlanked_125mm - alvenaria bloco 14x19x29
103346   97.05 x  30.28 =   2.938,67   Attica_Insulation_Aluminium_269mm - alvenaria bloco 19x19x39
```

Duas coisas erradas na mesma linha de orçamento:

1. **A parede de drywall de 12,5 cm recebeu composição de bloco cerâmico 14×19×29.** São sistemas
   com custo, prazo e cadeia produtiva diferentes; o número sai errado em qualquer direção.
2. **`Attica_Insulation_Aluminium_269mm` — elemento de cobertura/isolamento — também virou
   alvenaria de bloco.** Não é parede.

O gate emitiu `[ALERTA] PAREDE_SEM_TIPO` ("64 de 88 paredes sem IfcMaterialLayerSet"), que trata
de *ausência de dado*, não de *sistema construtivo*. Com material declarado — e é o caso do
drywall — não há alerta nenhum. Veredito: "pode orçar".

**Correção:** tabela de sistema construtivo por material (`drywall|gypsum|plasterboard` →
composição de drywall, `metal stud|light steel` → steel frame, `concrete` → parede de concreto) e,
para material não reconhecido, **recusar com pendência em vez de assumir bloco cerâmico**. É a
mesma filosofia que o projeto já aplica ao resto: não inventar número.

**Alcance no corpus:** 3 modelos, 264 paredes, R$ 2,8 milhões orçados com sistema trocado.

## 4. Comparação por ferramenta autoral

| Origem | Modelo | Paredes | `IfcElementQuantity` | Resultado |
|---|---|---|---|---|
| **ArchiCAD 20** (KIT) | FZK-Haus | 13/13 (100%) | **176** | OK, R$ 188.930,98 |
| **ArchiCAD 20** (KIT) | Institute-Var-2 | 121/121 (100%) | **2.221** | OK, R$ 2.490.119,73 |
| **Revit** (buildingSMART) | Simple-Scene ×10 | 100% | 7–15 | OK |
| **Export sem classificação** | Infra-Rail, Infra-Landscaping | 0 (73 e 91 proxies) | 0 | cai no D3 |
| **SketchUp** | — | — | — | **não testado: não existe amostra pública** |

**A diferença que importa não é a classificação — é o quantitativo declarado.** O ArchiCAD exporta
quantidades em abundância (176 e 2.221 `IfcElementQuantity`); os samples de Revit quase não
declaram. O motor lê 100% em ambos porque mede da geometria quando o `Qto` não existe — que é a
decisão de projeto certa, e o teste confirma que ela funciona.

Não foi possível testar SketchUp: não há IFC público confiável dessa origem. O caso "geometria sem
classificação" foi coberto pelos modelos de proxy, e o resultado é o D3.

## 5. Um erro meu, registrado

A primeira leitura do inventário indicava que o motor lia **50% das paredes** nos três projetos
reais (13/26, 121/242, 57/113). Era erro de medição: eu somei `by_type("IfcWall")` com
`by_type("IfcWallStandardCase")`, e o primeiro **já inclui** o segundo — cada parede contada duas
vezes. É exatamente o erro que o próprio código documenta num comentário (`"Somar os dois duplicava
cada parede do modelo — 34 paredes onde existiam 17"`).

Fica no relatório porque é a demonstração prática de por que auditoria precisa de triagem: um
relatório que tivesse parado na primeira tabela teria acusado o motor de um defeito que é do
auditor.

## 6. Limites desta auditoria

- **12 dos 41 têm parede.** Os outros 29 testam o caminho de recusa ou de erro, não o de orçamento.
  A comparação de quantidade só é válida nos 12.
- **Amostra de projetos reais: 2** (Duplex e Institute-Var-2). São poucos para afirmar
  generalização; são suficientes para afirmar que não há erro grosseiro de medição.
- **Sem validação contra orçamento humano.** Nenhum destes modelos tem orçamento publicado. O que
  se mediu foi consistência (entre schemas, entre disciplinas), não correção absoluta.
- **Sem IFC4 real sem quantidades, sem IFC4X3 de edificação além dos 3 Klassiqua.**
- **Não testado:** SketchUp, modelos acima de 10,5 MB, arquivos corrompidos de propósito, e o
  serviço web (`servico/app.py`).

## 7. Recomendação

Três correções, em ordem de retorno:

1. **D1** — bloquear `IfcSlab` de pavimento no gate. Sem isso, o motor emite número grande e errado
   com aprovação, que é o pior modo de falha possível para um produto cujo argumento de venda é
   justamente não fazer isso.
2. **D2** — acoplar o gate ao `analitico.py`. Uma linha de chamada e um `--forcar`.
3. **D3** — trocar o `raise` por mensagem + exit 2. Cosmético em código, enorme em primeira
   impressão: é o que 56% dos usuários veem.

Depois disso, o README pode afirmar com números o que hoje afirma por convicção: 41 modelos, 3
schemas, 0 falhas de leitura, 100% de cobertura de parede em projeto real, e custo idêntico ao
centavo entre IFC2X3, IFC4 e IFC4X3.

---

### Anexos gerados

- `inventario.csv` — 41 modelos: schema, tamanho, entidades-chave, tempo de abertura
- `resultados.csv` — classe, código de saída, bloqueios, alertas, paredes, custo, tempo, erro
- `motor.py`, `inventario.py`, `baixar.py` — reproduzível em `C:\Users\amdre\Dev\_auditoria_ifc`

Licença dos modelos: CC BY 4.0 (buildingSMART / buildingsmart-community / KIT).

---

## 8. Atualização — defeitos fechados (mesmo dia)

Os quatro defeitos desta auditoria foram corrigidos em três commits
(`a7df6f9`, `780186f`, `c5c6cce`), cada um com teste. Estado do corpus depois:

| | Antes da correção | Depois |
|---|---|---|
| CRASH (traceback) | 23 a 24 | **0** |
| Orçados (OK) | 16–17 | 11 |
| Recusados (gate) | 1 | **30** |
| Falhas de leitura | 0 | 0 |

**D1 fechado** — `LAJE_DE_PAVIMENTO` bloqueia; a rodovia que saía por
R$ 319.108,49 agora não é orçada.

**D2 fechado** — `analitico.py` roda `conferir()` antes de orçar; o Duplex que
saía por R$ 255.251,67 com bloqueio ativo agora exige `--forcar`, e então sai
por R$ 148.004,72.

**D3 fechado** — `SemQuantitativo` (subclasse de `ValueError`) e mensagem com
exit 2. Zero tracebacks nos 41 modelos.

**D4 fechado** — `sistemas.py` decide composição por sistema construtivo, com
11 códigos SINAPI verificados (cerâmico 4 espessuras, bloco de concreto 3,
estrutural 2, celular 2, drywall 3). Drywall deixou de ser bloco cerâmico:
Klassiqua caiu de R$ 933.537,79 para R$ 520.020,15.

**Descoberto e fechado no processo** — função da parede. Muro de arrimo
(`PredefinedType RETAININGWALL`) era orçado como alvenaria de bloco; agora
recusa declarando que exige concreto armado, fôrma, drenagem e
impermeabilização.

**Aberto** — steel frame e wood frame seguem sem composição SINAPI (preço por
cotação; em edital viram "COTAÇÃO", não número). A fase 5, comparação de
quantidade contra o `Qto` declarado, segue não executada.

**Fechado depois** — parede de concreto. O código de fôrma foi localizado no
grupo SINAPI "Paredes de Concreto — Fôrmas": **102576** (unifamiliares,
R$ 6,18/m²) e **102573** (múltiplos pavimentos, R$ 7,33/m²), descrição oficial
conferida. Com 99432/99435 (concretagem, m³) e aço pela NBR 16055 §17.3.1, a
parede virou composição composta: VIVIENDA de R$ 5.204,60 (recusa) para
R$ 77.779,79.

**Consequência registrada:** o motor agora recusa 30 de 41 modelos. Isso é
correto — a maioria dos IFCs do mundo real não é edificação — mas muda o
discurso do produto: ele deixou de ser "orça qualquer IFC" e passou a ser "diz
o que não dá para orçar e por quê".

---

## 9. Fase 5 — quantidade do motor contra quantidade declarada

A fase que faltava, executada em `fase5.py`. Compara **elemento por elemento**,
não total contra total: mesma parede, mesma laje, mesma medida. Total igual pode
ser duas compensações; elemento igual é a mesma medida.

Modelos com `IfcElementQuantity` declarada (Revit IFC4, três arquivos públicos):

| modelo | paredes | mediana | ≤5% | volumes | mediana | ≤5% |
|---|---|---|---|---|---|---|
| Ifc4_Revit_STR | 9 | **0,00%** | **9/9** | 410 | **0,22%** | **410/410** |
| Ifc4_Revit_ARC | 47 | 0,06% | 31/47 | 37 | **0,00%** | **37/37** |
| Ifc4_SampleHouse | 2 | 18,10% | 1/2 | 2 | 0,00% | 2/2 |
| **total** | **58** | — | **41/58 (71%)** | **449** | — | **449/449** |

**Volume: o motor acerta em 449 de 449.** Mediana 0,22% e nenhum par acima de
5%. É a prova mais forte que este projeto tem sobre correção de número, e ela
só existe porque a unidade passou a ser lida e conferida.

**Parede: 41 de 58.** As 17 divergências não são erro de medição — são efeito de
vão. O `Revit_ARC` declara apenas `NetSideArea` (área já descontando aberturas),
e duas paredes recebem mais área de vão do que a própria área de parede. Em uma
delas o motor mede 6,404 m para uma `Length` declarada de 6.404 mm: exato.

**Erro do auditor, registrado:** a primeira versão desta fase comparou área
bruta medida contra área líquida declarada e "reprovou" 21 de 47 paredes,
inclusive as exatas. Parede com vão grande parece erro de 7× porque a diferença
É o vão. Suspeitar do auditor antes do auditado.

**Defeito aberto que a fase 5 expôs — CORRIGIDO.** Parede cujo vão medido excede
a própria área. No `Revit_ARC` são 2 grupos (48,8 m² e 21,5 m² de excesso).

Causa raiz diagnosticada: o mesmo `IfcOpeningElement` atravessa vários elementos
e o export vincula o vazio inteiro a cada um deles. Uma parede de 4,541 × 2,70 m
recebia vão de 12,446 × 3,90 m que **só encosta na esquina dela** — as aberturas
que de fato cabem somam 6,27 m², e o autor declara 6,35 m² deduzidos.

Correção: deduzir a **interseção** do vão com o retângulo da parede
(`geometria.sobreposicao_vao`), projetando o vão no eixo da parede e na vertical.
Distinção que importa: `None` = não deu para calcular (usa o medido); `0,0` =
calculou e não há sobreposição — e zero é resposta, não falha. Tratar zero como
"não sei" era o que deduzia 48,54 m² numa parede de 12,26 m² e a apagava do
orçamento.

O recorte é declarado: `N vão(s) maiores que a parede: X m² RECORTADOS`.

Depois da correção: parede dentro de 5% no `Revit_ARC` **32/47** (era 30/47 com a
recusa pura, 31/47 com nada deduzido). VIVIENDA: R$ 77.779,79 → R$ 79.869,35,
delta que fecha na aritmética (11,4 m² × 0,20 m = 2,28 m³).

**Limite declarado, verificado:** as 15 paredes restantes fora de 5% não são erro
de medição. Uma delas (`CL_W1:493612`) **não tem nenhuma abertura vinculada** e
ainda assim o autor declara 24,78 m² contra 34,97 m² brutos. O Revit desconta
juntas de parede e cortes de elementos vizinhos, e o IFC **não expressa isso**
como `IfcRelVoidsElement`. O motor não tem como reproduzir; a alternativa seria
adivinhar um desconto. Fica como limite escrito, não como defeito escondido.
