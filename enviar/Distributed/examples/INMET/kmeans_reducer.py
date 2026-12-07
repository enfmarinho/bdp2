#!/usr/bin/env python3
# Recebe as estacoes de cada grupo e calcula a media,
# que vira o centroide novo. Se um grupo ficar vazio,
# repete o centroide antigo para o k nao diminuir.

import io
import os
import sys


def ler_hdfs(caminho):
    comando = "/opt/hadoop/bin/hdfs dfs -cat '" + caminho + "'"
    return os.popen(comando).read()


def parse_centroides(texto):
    centroides = []
    for linha in texto.splitlines():
        linha = linha.strip()
        if linha == "":
            continue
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


def media_do_grupo(pontos, antigo):
    if not pontos:
        return antigo[:]
    dim = len(antigo)
    soma = [0.0] * dim
    for ponto in pontos:
        for j in range(dim):
            soma[j] += ponto[j]
    n = float(len(pontos))
    return [soma[j] / n for j in range(dim)]


def calcular_novos(grupos, anteriores):
    novos = []
    for i, antigo in enumerate(anteriores):
        novos.append(media_do_grupo(grupos.get(i, []), antigo))
    return novos


def formatar(vetor):
    return ",".join("%.4f" % v for v in vetor)


def main():
    if len(sys.argv) < 2:
        sys.stderr.write("uso: kmeans_reducer.py <iteracao_anterior>\n")
        sys.exit(1)
    iteracao = sys.argv[1]
    anteriores = parse_centroides(ler_hdfs("/iterations/%s/part-*" % iteracao))
    if not anteriores:
        sys.stderr.write("nao achei centroides da iteracao %s\n" % iteracao)
        sys.exit(1)

    grupos = {}
    entrada = io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8", errors="replace")
    for bruta in entrada:
        bruta = bruta.strip()
        if bruta == "" or "\t" not in bruta:
            continue
        gid_txt, vetor_txt = bruta.split("\t", 1)
        gid = int(gid_txt)
        ponto = [float(x) for x in vetor_txt.split(",") if x != ""]
        if gid not in grupos:
            grupos[gid] = []
        grupos[gid].append(ponto)

    novos = calcular_novos(grupos, anteriores)
    # imprime na ordem 0..k-1, porque a proxima iteracao le nessa ordem
    for i, vetor in enumerate(novos):
        print("%d\t%s" % (i, formatar(vetor)))


if __name__ == "__main__":
    main()
