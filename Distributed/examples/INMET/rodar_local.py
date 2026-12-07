#!/usr/bin/env python3
# Roda o mesmo mapper e o mesmo reducer aqui na maquina,
# sem o cluster. Serve para testar e gerar os graficos.
# No NPAD o script e o INMET_kmeans.sh.

import os
import sys
import time
import random
import tarfile
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import timeline_mapper
import timeline_reducer
import kmeans_mapper
import kmeans_reducer

K = 8
MAX_ITER = 20
SEED = 10


def achar_tar():
    if len(sys.argv) > 1:
        return sys.argv[1]
    aqui = os.path.dirname(os.path.abspath(__file__))
    return os.path.abspath(os.path.join(aqui, "..", "..", "..", "INMET.tar.gz"))


def pasta_saida():
    aqui = os.path.dirname(os.path.abspath(__file__))
    pasta = os.path.abspath(os.path.join(aqui, "..", "..", "..", "resultados"))
    os.makedirs(pasta, exist_ok=True)
    return pasta


def preprocessar(caminho_tar):
    grupos = defaultdict(list)
    arquivos = 0
    linhas = 0
    inicio = time.time()
    tar = tarfile.open(caminho_tar, "r")
    for membro in tar:
        if not membro.isfile():
            continue
        if not membro.name.upper().endswith(".CSV"):
            continue
        bruto = tar.extractfile(membro).read()
        try:
            texto = bruto.decode("utf-8")
        except UnicodeDecodeError:
            texto = bruto.decode("latin-1")
        for linha in timeline_mapper.processar(texto):
            codigo, valor = linha.split("\t", 1)
            grupos[codigo].append(valor)
            linhas += 1
        arquivos += 1
        if arquivos % 1000 == 0:
            print("  li %d arquivos..." % arquivos, flush=True)
    print("arquivos %d, linhas do mapper %d, estacoes %d, tempo %.0fs" % (
        arquivos, linhas, len(grupos), time.time() - inicio))

    pontos = []
    descartadas = []
    faltou = Counter()
    for codigo in sorted(grupos):
        linha, meses_vazios = timeline_reducer.reduzir_grupo(codigo, grupos[codigo])
        if linha is None:
            descartadas.append((codigo, meses_vazios))
            for mes in meses_vazios:
                faltou[mes] += 1
            continue
        chave, vetor_txt = linha.split("\t", 1)
        vetor = [float(x) for x in vetor_txt.split(",")]
        if len(vetor) != 648:
            raise SystemExit("vetor com %d valores, esperado 648" % len(vetor))
        pontos.append((chave, vetor, linha))
    return pontos, descartadas, faltou


def kmeans(pontos, k):
    random.seed(SEED)
    escolhidos = random.sample(range(len(pontos)), k)
    centroides = [pontos[i][1][:] for i in escolhidos]

    iteracoes = 0
    for it in range(1, MAX_ITER + 1):
        grupos = defaultdict(list)
        for _chave, vetor, _linha in pontos:
            gid = kmeans_mapper.mais_proximo(vetor, centroides)
            grupos[gid].append(vetor)
        novos = kmeans_reducer.calcular_novos(grupos, centroides)
        # igual ao arquivo do HDFS: 4 casas, para o diff do script poder parar
        novos = [[float("%.4f" % v) for v in c] for c in novos]
        iteracoes = it
        igual = True
        for a, b in zip(centroides, novos):
            for x, y in zip(a, b):
                if abs(x - y) > 1e-9:
                    igual = False
                    break
            if not igual:
                break
        tamanhos = [len(grupos.get(i, [])) for i in range(k)]
        print("  iter %d tamanhos %s" % (it, tamanhos), flush=True)
        centroides = novos
        if igual:
            break
    return centroides, iteracoes


def inercia(pontos, centroides):
    total = 0.0
    for _chave, vetor, _linha in pontos:
        gid = kmeans_mapper.mais_proximo(vetor, centroides)
        centro = centroides[gid]
        for a, b in zip(vetor, centro):
            dif = a - b
            total += dif * dif
    return total


def main():
    caminho = achar_tar()
    pasta = pasta_saida()
    print("lendo", caminho)
    pontos, descartadas, faltou = preprocessar(caminho)
    print("estacoes usadas", len(pontos), "descartadas", len(descartadas))
    print("meses que causaram descarte", dict(faltou))

    print("k-means k=%d" % K)
    centroides, iters = kmeans(pontos, K)
    print("parou na iteracao", iters, "inercia", "%.1f" % inercia(pontos, centroides))

    arq = open(os.path.join(pasta, "preprocess.txt"), "w", encoding="utf-8")
    for _chave, _vetor, linha in pontos:
        arq.write(linha + "\n")
    arq.close()

    arq = open(os.path.join(pasta, "centroides.txt"), "w", encoding="utf-8")
    for i, centro in enumerate(centroides):
        arq.write("%d\t%s\n" % (i, kmeans_reducer.formatar(centro)))
    arq.close()

    arq = open(os.path.join(pasta, "descartadas.txt"), "w", encoding="utf-8")
    for codigo, meses in descartadas:
        arq.write("%s\t%s\n" % (codigo, ",".join(str(m) for m in meses)))
    arq.close()

    info = open(os.path.join(pasta, "resumo.txt"), "w", encoding="utf-8")
    info.write("usadas %d\n" % len(pontos))
    info.write("descartadas %d\n" % len(descartadas))
    info.write("k %d\n" % K)
    info.write("iteracoes %d\n" % iters)
    info.write("inercia %.1f\n" % inercia(pontos, centroides))
    info.write("descarte_por_mes %s\n" % dict(faltou))
    info.close()

    import plotar
    plotar.plotar(pasta)


if __name__ == "__main__":
    main()
