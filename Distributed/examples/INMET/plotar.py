#!/usr/bin/env python3
# Le o preprocessamento e os centroides finais e faz dois graficos:
# o mapa das estacoes coloridas pelo grupo, e a curva de
# minima/maxima de cada grupo (media dos 27 anos).

import os
import sys

ANO_INICIO = 2000
ANO_FIM = 2026
N_ANOS = ANO_FIM - ANO_INICIO + 1

MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def ler_pontos(caminho):
    pontos = []
    for bruta in open(caminho, encoding="utf-8"):
        bruta = bruta.strip()
        if bruta == "" or "\t" not in bruta:
            continue
        chave, vetor_txt = bruta.split("\t", 1)
        partes = chave.split(";")
        if len(partes) < 5:
            continue
        codigo, nome, uf, lat_txt, lon_txt = partes[:5]
        try:
            lat = float(lat_txt)
            lon = float(lon_txt)
        except ValueError:
            lat = None
            lon = None
        vetor = [float(x) for x in vetor_txt.split(",") if x != ""]
        pontos.append({
            "codigo": codigo,
            "nome": nome,
            "uf": uf,
            "lat": lat,
            "lon": lon,
            "vetor": vetor,
        })
    return pontos


def ler_centroides(caminho):
    centroides = []
    for bruta in open(caminho, encoding="utf-8"):
        bruta = bruta.strip()
        if bruta == "":
            continue
        if "\t" in bruta:
            bruta = bruta.split("\t", 1)[1]
        centroides.append([float(x) for x in bruta.split(",") if x != ""])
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
    return melhor, melhor_dist


def ciclo_anual(vetor):
    # media da minima e da maxima de cada mes, ao longo dos anos
    soma_min = [0.0] * 12
    soma_max = [0.0] * 12
    for ano in range(N_ANOS):
        for mes in range(12):
            base = (ano * 12 + mes) * 2
            soma_min[mes] += vetor[base]
            soma_max[mes] += vetor[base + 1]
    return [v / N_ANOS for v in soma_min], [v / N_ANOS for v in soma_max]


def plotar(pasta):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    pontos = ler_pontos(os.path.join(pasta, "preprocess.txt"))
    centroides = ler_centroides(os.path.join(pasta, "centroides.txt"))
    k = len(centroides)

    cores = [
        "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728",
        "#9467bd", "#8c564b", "#e377c2", "#7f7f7f",
        "#bcbd22", "#17becf",
    ]

    for ponto in pontos:
        gid, dist = mais_proximo(ponto["vetor"], centroides)
        ponto["grupo"] = gid
        ponto["dist"] = dist

    # mapa
    fig, ax = plt.subplots(figsize=(9, 8))
    for gid in range(k):
        do_grupo = [p for p in pontos if p["grupo"] == gid and p["lat"] is not None]
        ax.scatter(
            [p["lon"] for p in do_grupo],
            [p["lat"] for p in do_grupo],
            s=18,
            c=cores[gid % len(cores)],
            label="Grupo %d (%d)" % (gid + 1, len(do_grupo)),
            alpha=0.85,
        )
    ax.set_xlim(-75, -32)
    ax.set_ylim(-35, 6)
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_title("Estacoes do INMET por grupo (k = %d)" % k)
    ax.set_aspect("equal", adjustable="box")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower left", fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(pasta, "mapa.png"), dpi=120)
    plt.close(fig)

    # curvas: um grafico por grupo
    colunas = 4
    linhas = (k + colunas - 1) // colunas
    fig, eixos = plt.subplots(linhas, colunas, figsize=(12, 2.8 * linhas), sharex=True)
    eixos = list(eixos.ravel()) if k > 1 else [eixos]
    for gid in range(k):
        ax = eixos[gid]
        tmin, tmax = ciclo_anual(centroides[gid])
        n = sum(1 for p in pontos if p["grupo"] == gid)
        ax.plot(range(1, 13), tmax, color=cores[gid % len(cores)], label="maxima")
        ax.plot(range(1, 13), tmin, color=cores[gid % len(cores)], linestyle="--", label="minima")
        ax.set_title("Grupo %d (n=%d)  min %.0f / max %.0f" % (gid + 1, n, sum(tmin) / 12.0, sum(tmax) / 12.0), fontsize=9)
        ax.set_xticks(range(1, 13))
        ax.set_xticklabels(MESES, fontsize=7)
        ax.grid(True, alpha=0.3)
        if gid == 0:
            ax.legend(fontsize=7)
    for j in range(k, len(eixos)):
        eixos[j].axis("off")
    fig.suptitle("Temperatura minima e maxima media de cada mes, por grupo", fontsize=12)
    fig.tight_layout()
    fig.savefig(os.path.join(pasta, "curvas.png"), dpi=120)
    plt.close(fig)

    # texto para eu montar o relatorio
    resumo = open(os.path.join(pasta, "resumo_grupos.txt"), "w", encoding="utf-8")
    grupos_arq = open(os.path.join(pasta, "grupos.txt"), "w", encoding="utf-8")
    grupos_arq.write("grupo\tcodigo\tnome\tuf\tlat\tlon\tdist\n")
    for gid in range(k):
        membros = [p for p in pontos if p["grupo"] == gid]
        membros.sort(key=lambda p: p["dist"])
        tmin, tmax = ciclo_anual(centroides[gid])
        media_min = sum(tmin) / 12.0
        media_max = sum(tmax) / 12.0
        resumo.write("GRUPO %d\n" % (gid + 1))
        resumo.write("n %d\n" % len(membros))
        resumo.write("media_min %.2f\n" % media_min)
        resumo.write("media_max %.2f\n" % media_max)
        resumo.write("ciclo_min %s\n" % " ".join("%.1f" % v for v in tmin))
        resumo.write("ciclo_max %s\n" % " ".join("%.1f" % v for v in tmax))
        resumo.write("mais_proximos:\n")
        for p in membros[:12]:
            resumo.write("  %s | %s | %s | %.3f %.3f\n" % (p["codigo"], p["nome"], p["uf"], p["lat"] or 0, p["lon"] or 0))
        # algumas capitais / nomes conhecidos, se cairam aqui
        resumo.write("alguns:\n")
        for p in membros:
            resumo.write("  %s-%s" % (p["nome"], p["uf"]))
            resumo.write("\n")
        resumo.write("\n")
        for p in membros:
            grupos_arq.write("%d\t%s\t%s\t%s\t%s\t%s\t%.4f\n" % (
                gid + 1, p["codigo"], p["nome"], p["uf"], p["lat"], p["lon"], p["dist"]))
    resumo.close()
    grupos_arq.close()
    print("graficos em", pasta)


if __name__ == "__main__":
    pasta = sys.argv[1] if len(sys.argv) > 1 else "resultados"
    plotar(pasta)
