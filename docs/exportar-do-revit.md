# Exportar do Revit para o motor — roteiro de verificação

O objetivo não é "exportar bonito": é produzir um arquivo em que o gate tenha o que conferir e o
motor tenha o que medir. Cada item abaixo corresponde a um código de recusa ou alerta que existe no
`conferencia.py` — se o arquivo não tiver o dado, o gate diz qual é.

## 1. O que o arquivo precisa ter — e quem reclama quando falta

| Precisa | Código quando falta | Bloqueia? |
|---|---|---|
| Representação de corpo (`Body`/`Facetation`) em cada parede | `PAREDE_SEM_GEOMETRIA` | **sim** |
| `IfcElementQuantity` (quantidades base) | `SEM_QTO` | não (o motor mede da geometria) |
| `IfcMaterialLayerSet` com nome de material por camada | `PAREDE_SEM_TIPO` e sistema `desconhecido` | não (mas o sistema vira palpite ou recusa) |
| Arquivo completo (terminador `END-ISO-10303-21`) | `ARQUIVO_INCOMPLETO` | **sim** |
| Laje que não seja pavimento | `LAJE_DE_PAVIMENTO` | **sim** |
| Porta/janela ligada ao vão | `SEM_VOES` | **sim** |

A unidade **não** precisa ser escolhida: o motor lê `LENGTHUNIT`, `AREAUNIT` e `VOLUMEUNIT` do
arquivo. Milímetro, metro ou pé — desde que declarado. O que ele não perdoa é quantidade declarada
em unidade diferente da declarada no cabeçalho (o caso dos litros).

## 2. Configuração no Revit

`Arquivo > Exportar > IFC` → **Modificar conjunto de configurações**. Os rótulos mudam entre
versões e idiomas; o que importa é o item, não o texto exato.

| Item a ligar | Por quê |
|---|---|
| **Quantidades base** (*Export base quantities*) | é o que gera `IfcElementQuantity`; sem ele o motor mede tudo da geometria — funciona, mas não é o que você declarou |
| **Materiais** (*Export materials*) | gera o `IfcMaterialLayerSet`; sem ele o sistema construtivo não é classificável |
| **Conjuntos de propriedades comuns do IFC** | traz camadas, materiais e classificação |
| **Dividir paredes por nível** (*Split walls by level*) | medição por pavimento correta em sobrado |
| Nível de detalhe **Médio** ou **Alto** | no detalhe baixo a geometria pode sair sem face, e a parede mede 0 m² |

| Item a deixar desligado | Por quê |
|---|---|
| Elementos de vista 2D, mobiliário, plantas | não entram em orçamento de alvenaria e inflam o arquivo |
| Geometria de contorno (*bounding box*) | o motor mede o corpo real; a caixa envolvente daria área errada |
| Vínculos como IFC separado | exporte o arquivo anfitrião; modelo vinculado vira modelo solto |

**Versão do IFC:** o motor lê IFC2X3, IFC4 e IFC4X3 com o mesmo resultado (custo idêntico ao centavo
entre os três, medido em 41 modelos). Use **IFC 4** — é onde há mais quantidade declarada. Use
IFC 2X3 só se o destino final for uma ferramenta antiga.

## 3. Nomes de material — é isto que estamos testando

O sistema construtivo não existe como código no IFC. Quem decide é o **nome do material** (ou, na
falta dele, o nome do tipo de parede). Nomes reconhecidos hoje:

| Sistema | Nomes que casam |
|---|---|
| Bloco cerâmico | `Bloco Cerâmico`, `Tijolo`, `Ceramic`, `Brick` |
| Bloco de concreto | `Bloco de Concreto`, `Bloco Vazado`, `Concrete Block`, `CMU` |
| Bloco estrutural | `Bloco Estrutural`, `Bloco de Concreto Estrutural`, `Structural Masonry` |
| Bloco celular / AAC | `Concreto Celular`, `Bloco Celular`, `Sical`, `Ytong`, `Kergplokk` |
| Concreto moldado | `Concreto Moldado`, `Parede de Concreto`, `Cast In Situ`; no nome do **tipo**: `Concrete`, `Beton` |
| Drywall | `Drywall`, `Gesso Acartonado`, `Placa de Gesso`, `Kipsplaat`, `Gipsplaat`, `Montante` |
| Silicato / Kalksandstein | `Silicato de Cálcio`, `Kalksandstein`, `Kalkzandsteen`, `Sand-Lime` |
| Steel frame / wood frame | `Light Steel Framing`, `Steel Frame`, `Wood Frame` (recusa com "preço por cotação") |

**Devem recusar — e é assim que sabemos que o gate está vivo:** `Concreto` isolado, `Concreto
Armado` (não distingue moldado de pré-moldado), `Argamassa`, `Reboco`, `Cerâmica` (revestimento),
`Isolamento`, `OSB`, `Forro`, `Montante` de divisória sem placa. Recusar aqui é acerto, não falha: o
nome não determina o sistema.

## 4. O ciclo

```bash
# 1. o arquivo pode ser orçado?
python conferencia.py obra.ifc

# 2. se o veredito for "pode orçar"
python analitico.py obra.ifc --uf SP --bdi 25
```

O gate imprime, para cada achado, três linhas: o que viu, **por que** importa e **o que fazer**.
Cada código da tabela do item 1 tem uma ação correspondente — não é preciso decorar nada.

## 5. O que fazer quando aparecer um nome novo

Se o gate classificar um material como `desconhecido` e você **sabe** qual é o sistema, esse nome é
vocabulário faltando. Anexar à tabela de padrões é seguro **desde que** a chave nova não seja um
genérico que já aparece dentro de outro sistema — foi assim que `bloco de concreto` quase virou
parede moldada. Regra: chave específica (a palavra que distingue), mais um teste com um nome
"isca" que **não** pode mudar de classificação.

## 6. O que não precisa

Não precisa de mobiliário, elétrica, hidráulica nem hidrossanitário: modelos de instalação são
recusados de propósito (`SO_INSTALACOES`), porque o motor não tem composição de tubo nem de
aparelho. Não precisa de acabamento fino modelado como parede — parede com menos de 5 cm entra como
acabamento (`MODELO_DE_ACABAMENTO`).
