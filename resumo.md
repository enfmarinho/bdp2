# Resumo para revisão — Agrupamento de estações do INMET com k-means

Sistemas Big Data (DIM0198), UFRN, 2026.2. Documento de apoio à apresentação do relatório. Os grupos citados aqui são os do PDF, do mapa e das curvas: **1 a 8**.

## O que o trabalho responde

Quais estações do INMET têm o mesmo ritmo de temperatura mínima e máxima mensal entre 2000 e 2026. A localização fica de fora da conta e só aparece depois, no mapa. Com \(k = 8\), o mapa desenha climas reconhecíveis: litoral e Amazônia quase sem estação, interior quente, planalto, serra e Sul.

## Pré-processamento

Cada CSV é uma estação em um ano. O mapper lê o arquivo inteiro, porque os arquivos são menores que um bloco do HDFS. A chave que junta os anos é o código WMO. A latitude não serve para isso: no Farol de Santana, o arquivo de 2019 traz \(-2{,}270811\) e o de 2021 traz \(-2{,}27083332\). É o mesmo ponto, com arredondamento diferente.

De cada mês ficam a menor temperatura mínima da hora anterior e a maior temperatura máxima da hora anterior. O ponto da estação tem \(27 \times 12 \times 2 = 648\) valores, todos em °C.

Há três regras para dado faltante:

- Hora vazia ou \(-9999\): a hora é ignorada.
- Mês ausente em parte dos anos: o buraco recebe a média daquele mês nos anos em que a estação tem dado.
- Mês sem dado em ano nenhum: a estação sai do conjunto.

Detalhes de leitura que valem saber: a data aparece como `2003-02-24` nos arquivos antigos e como `2020/01/01` nos novos; o decimal usa vírgula; em parte dos arquivos de 2019 o cabeçalho vem como `ESTAC?O`, e o nome da estação ainda é lido.

Funil dos dados:

| Etapa | Quantidade |
|---|---:|
| Arquivos lidos | 10.687 |
| Sem temperatura mínima nem máxima (o mapper não emite linha) | 398 |
| Estações formadas | 704 |
| Descartadas | 79 |
| Usadas no k-means | 625 |

Das 79 descartadas, 78 não têm algum mês em ano nenhum. Novembro falta em 70 e dezembro em 67: o arquivo de 2026 termina em 31 de outubro, e uma estação nova pode falhar nos dois ao mesmo tempo. A estação restante é a Criosfera, com latitude \(-84\), fora do Brasil.

## K-means

A distância é a euclidiana, sem normalizar, porque os 648 valores já estão em graus Celsius. Foi usado \(k = 8\). Os centróides iniciais são 8 estações sorteadas, com semente fixa (no código, semente 10).

O mapper envia cada estação ao centróide mais próximo. Um único reducer substitui o centróide pela média do grupo e grava os oito no mesmo arquivo, na ordem. Se um grupo fica vazio, o centróide anterior é repetido, para o valor de \(k\) não cair. O laço para quando o centróide, impresso com 4 casas decimais, não muda. Isso ocorreu na iteração 14, com teto de 20.

## Organização do código

Os programas ficam em `Distributed/examples/INMET/`. O Hadoop executa quatro deles:

- `timeline_mapper.py` lê um CSV inteiro e emite uma linha por ano. A chave é o código WMO.
- `timeline_reducer.py` junta os anos da mesma estação e monta o ponto de 648 valores.
- `kmeans_mapper.py` lê os centróides da iteração anterior e emite o número do grupo e o vetor da estação.
- `kmeans_reducer.py` troca cada centróide pela média do grupo.

Fora do cluster:

- `initial_centroids.py` sorteia as \(k\) estações da iteração 0.
- `plotar.py` gera o mapa e as curvas.

O laço está em `Distributed/INMET_kmeans.sh`. No NPAD, a submissão é `sbatch INMET_kmeans.sh`, de dentro de `Distributed/`. O mesmo cálculo, sem o cluster, está em `rodar_local.py`. As figuras do relatório saíram dessa execução local.

## Resultados

A mínima e a máxima da tabela são a média dos doze meses do centróide.

| Grupo | Estações | Mínima | Máxima | Leitura |
|---|---:|---:|---:|---|
| 1 | 71 | 12 °C | 31 °C | Planalto. São Paulo, Brasília, Belo Horizonte na Pampulha e no Cercadinho. A noite de inverno esfria e a máxima continua alta. |
| 2 | 134 | 19 °C | 36 °C | Interior quente. A máxima de setembro passa de 38 °C: Palmas, Teresina, Petrolina e Cuiabá. |
| 3 | 106 | 13 °C | 35 °C | Interior de São Paulo, Mato Grosso do Sul e o entorno: Presidente Prudente, Barretos e Campo Grande. Mínima de inverno perto de 6 °C; máxima de primavera passa de 37 °C. |
| 4 | 33 | 6 °C | 28 °C | Serra do Sul e do Sudeste. Mínima de julho abaixo de 0 °C: São Joaquim, Lages e Campos do Jordão. A Barra do Chuí também caiu neste grupo. |
| 5 | 18 | 8 °C | 32 °C | Série curta, concentrada no Rio Grande do Sul. A máxima de junho cai para cerca de 24 °C. |
| 6 | 86 | 21 °C | 33 °C | Quase sem variação no ano. Manaus, Belém, Fortaleza, Natal, Recife e Salvador. |
| 7 | 125 | 17 °C | 34 °C | Rio de Janeiro, Vitória e Goiânia. |
| 8 | 52 | 8 °C | 32 °C | Sul fora da serra, com inverno frio e verão quente: Curitiba, Passo Fundo e Pelotas. |

A latitude e a longitude entram só no mapa. O agrupamento usou apenas as 648 temperaturas, e mesmo assim os grupos formam regiões no mapa.

## O caso da série curta

O ano sem medição é preenchido com a média do mês. Um mês atípico de uma série curta é então repetido de 2000 a 2026, e a estação se separa da estação antiga ao lado.

Porto Alegre — Belém Novo tem dois códigos. O B825 só tem 2025 e 2026 e caiu no grupo 5. O B807 e o Jardim Botânico (A801, com dados desde 2000) caíram no grupo 8. A máxima de junho do grupo 5 cai para cerca de 24 °C.

Santo Agostinho, também em Belo Horizonte, tem cerca de dois anos de medição e caiu no grupo 7. Pampulha e Cercadinho ficaram no grupo 1.

## Alinhar antes da apresentação

- \(k = 8\) foi a escolha usada no trabalho. O relatório não compara outros valores de \(k\). Se perguntarem o motivo, a resposta segura é: oito grupos couberam na leitura do mapa, e o algoritmo parou na iteração 14.
- Um ponto isolado no mapa foi para o grupo da curva de temperatura mais parecida. Série curta desloca a estação do lugar esperado.
- As figuras são do `rodar_local.py`, com o mesmo pré-processamento, a mesma distância e a mesma regra de parada do job do cluster (`INMET_kmeans.sh`).
- A inércia (1.595.587) está em `resultados/resumo.txt` e não está no PDF. Só citar se perguntarem.
