# Roteiro — 15 minutos, 4 integrantes

Apresentação pelo próprio relatório (PDF). Uma pessoa controla o scroll e deixa a seção aberta antes de cada fala. Os grupos são os do documento: **1 a 8**.

| Integrante | Tempo | Seção do PDF |
|---|---|---|
| 1 | 0:00–3:30 | Capa e pré-processamento |
| 2 | 3:30–7:00 | K-means e organização |
| 3 | 7:00–11:00 | Tabela, mapa, curvas e grupos 6, 2 e 3 |
| 4 | 11:00–15:00 | Grupos 4, 8, 1, 7 e 5, e o fecho |

## Integrante 1 — capa e pré-processamento (3 min 30 s)

Abrir na capa e seguir para a seção Metodologia, no pré-processamento.

O trabalho procura estações do INMET com temperatura mínima e máxima parecidas, de 2000 a 2026. Cada arquivo é uma estação em um ano, e o mapper recebe o CSV inteiro porque o arquivo é menor que um bloco. A chave que junta os anos é o código WMO. A latitude muda de arredondamento de um ano para o outro, como no Farol de Santana, então não junta os anos. De cada mês ficam a menor mínima e a maior máxima. São 27 anos, 12 meses e duas medidas: 648 atributos.

Hora vazia ou \(-9999\) é ignorada. Mês faltando em parte dos anos recebe a média daquele mês. Mês sem dado em ano nenhum tira a estação. Foram 10.687 arquivos, 704 estações, 79 de fora e 625 no agrupamento. Novembro e dezembro são os meses que mais faltam, porque 2026 termina em 31 de outubro. A Criosfera saiu porque a latitude do arquivo é \(-84\).

Passagem: “Com esses 625 pontos de 648 valores, o agrupamento.”

## Integrante 2 — k-means e organização (3 min 30 s)

Seção *K-means*, depois Organização.

A distância é a euclidiana, sem normalizar, porque tudo já está em graus Celsius. Usamos \(k = 8\), com oito estações sorteadas como centróides iniciais e semente fixa. O mapper manda cada estação ao centróide mais próximo. Um único reducer substitui o centróide pela média e grava os oito no mesmo arquivo, na ordem. Se um grupo fica vazio, o centróide anterior se repete. O laço para quando o centróide, com 4 casas decimais, não muda. Isso ocorreu na iteração 14.

O Hadoop roda os dois pares mapper/reducer: pré-processamento e k-means. O sorteio inicial e os gráficos ficam fora do cluster. O laço está no `INMET_kmeans.sh`, submetido com `sbatch` no NPAD. As figuras deste relatório saíram do `rodar_local.py`, que repete o mesmo cálculo.

Passagem: “O que esses oito grupos mostram está na tabela e nas duas figuras.”

## Integrante 3 — tabela, figuras e grupos 6, 2 e 3 (4 min)

Tabela de grupos, figura do mapa e figura das curvas. Ler os grupos na ordem do texto.

A tabela é a média dos doze meses de cada centróide. O mapa usa a latitude e a longitude só para leitura: elas não entraram na distância, e mesmo assim os grupos formam regiões. As curvas são a mínima e a máxima médias de cada mês.

O grupo 6, com 86 estações, quase não varia no ano: mínima em torno de 21 °C e máxima em torno de 33 °C. Nele estão Manaus, Belém, Fortaleza, Natal, Recife e Salvador. O grupo 2 é o maior, com 134 estações: o interior quente. A máxima de setembro passa de 38 °C, como em Palmas, Teresina, Petrolina e Cuiabá. O grupo 3, com 106 estações, junta o interior de São Paulo, Mato Grosso do Sul e o entorno: Presidente Prudente, Barretos e Campo Grande. A mínima de inverno fica perto de 6 °C e a máxima de primavera ainda passa de 37 °C.

Passagem: “Os grupos frios e o caso da série curta.”

## Integrante 4 — grupos 4, 8, 1, 7 e 5, e o fecho (4 min)

Continuar o parágrafo de resultados até o último, o do grupo 5. Fechar nessa página.

O grupo 4, com 33 estações, é a serra do Sul e do Sudeste. A mínima de julho fica abaixo de 0 °C, em São Joaquim, Lages e Campos do Jordão. A Barra do Chuí também caiu nesse grupo. O grupo 8, com 52 estações, é o Sul fora dessa serra, com inverno frio e verão quente: Curitiba, Passo Fundo e Pelotas. São Paulo, Brasília e Belo Horizonte, na Pampulha e no Cercadinho, ficaram no grupo 1: a noite de inverno esfria e a máxima continua alta. Rio de Janeiro, Vitória e Goiânia ficaram no grupo 7.

O grupo 5, com 18 estações, é o efeito da série curta. Em Porto Alegre — Belém Novo, o código B825 só tem 2025 e 2026 e caiu no grupo 5. O B807 e o Jardim Botânico, com dados desde 2000, caíram no grupo 8. O mês sem medição é preenchido com a média, então um junho atípico se repete de 2000 a 2026 e a máxima de junho desse grupo cai para cerca de 24 °C. Santo Agostinho, também em Belo Horizonte, tem cerca de dois anos e caiu no grupo 7 pelo mesmo motivo.

Fecho: o agrupamento, feito só com temperatura, separou litoral equatorial, interior quente, planalto, serra e Sul.

Se apontarem um ponto isolado no mapa: a estação foi para o grupo da curva de temperatura mais parecida, e uma série curta desloca a estação do lugar esperado.
