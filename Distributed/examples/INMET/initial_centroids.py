#!/usr/bin/env python3
# Sorteia k estacoes do preprocessamento para serem
# os centroides da iteracao 0. Roda dentro do container.

import os
import sys
import random

k = int(sys.argv[1])
random.seed(10)

bruto = os.popen("/opt/hadoop/bin/hdfs dfs -cat /preprocess/part-*").read().split("\n")

pontos = []
for linha in bruto:
    linha = linha.strip()
    if linha == "":
        continue
    if "\t" in linha:
        linha = linha.split("\t", 1)[1]
    pontos.append(linha)

if k > len(pontos):
    k = len(pontos)

# sample para nao cair o mesmo ponto duas vezes
for centro in random.sample(pontos, k):
    print(centro)
