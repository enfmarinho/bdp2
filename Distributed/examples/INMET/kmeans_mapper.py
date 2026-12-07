#!/usr/bin/env python3
# Para cada estacao, acha o centroide mais proximo e emite
# o numero do grupo e o vetor da estacao.
# Os centroides estao no HDFS, em /iterations/<iteracao>/part-*

import io
import os
import sys


def ler_hdfs(caminho):
    comando = "/opt/hadoop/bin/hdfs dfs -cat " + caminho
    return os.popen(comando).read()


def parse_centroides(texto):
    centroides = []
    for linha in texto.splitlines():
        linha = linha.strip()
        if linha == "":
            continue
        # a iteracao 0 nao tem id; as outras vem "id \t numeros"
        if "\t" in linha:
            linha = linha.split("\t", 1)[1]
        numeros = []
        for pedaco in linha.split(","):
            pedaco = pedaco.strip()
            if pedaco == "":
                continue
            numeros.append(float(pedaco))
        if numeros:
            centroides.append(numeros)
    return centroides


def mais_proximo(ponto, centroides):
    melhor = 0
    melhor_dist = None
    for i, centro in enumerate(centroides):
        dist = 0.0
        for a, b in zip(ponto, centro):
            dif = a - b
            dist += dif * dif
        if melhor_dist is None or dist < melhor_dist:
            melhor_dist = dist
            melhor = i
    return melhor


def main():
    if len(sys.argv) < 2:
        sys.stderr.write("uso: kmeans_mapper.py <iteracao>\n")
        sys.exit(1)
    iteracao = sys.argv[1]
    centroides = parse_centroides(ler_hdfs("/iterations/%s/part-*" % iteracao))
    if not centroides:
        sys.stderr.write("nao achei centroides da iteracao %s\n" % iteracao)
        sys.exit(1)

    entrada = io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8", errors="replace")
    for bruta in entrada:
        bruta = bruta.strip()
        if bruta == "" or "\t" not in bruta:
            continue
        _chave, vetor_txt = bruta.split("\t", 1)
        ponto = [float(x) for x in vetor_txt.split(",") if x != ""]
        grupo = mais_proximo(ponto, centroides)
        print("%d\t%s" % (grupo, vetor_txt))


if __name__ == "__main__":
    main()
