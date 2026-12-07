#!/usr/bin/env python3
# Junta os varios anos da mesma estacao
# e monta o ponto de 648 valores: de 2000 ate 2026,
# 12 meses, minima e maxima. 27 * 12 * 2 = 648.

import io
import sys

ANO_INICIO = 2000
ANO_FIM = 2026


def reduzir_grupo(codigo, valores):
    # (ano, mes) -> [min, max]
    dados = {}
    nome = ""
    uf = ""
    lat = ""
    lon = ""
    melhor_ano = None

    for valor in valores:
        partes = valor.split("|")
        if len(partes) < 6:
            continue
        try:
            ano = int(partes[0])
        except ValueError:
            continue
        if ano < ANO_INICIO or ano > ANO_FIM:
            continue

        lat_arq = partes[1].strip()
        lon_arq = partes[2].strip()
        uf_arq = partes[3].strip()
        nome_arq = partes[4].strip()
        if lat_arq != "" and lon_arq != "" and (melhor_ano is None or ano >= melhor_ano):
            melhor_ano = ano
            lat = lat_arq
            lon = lon_arq
            uf = uf_arq or uf
            nome = nome_arq or nome
        elif nome == "" and nome_arq != "":
            nome = nome_arq
            uf = uf_arq or uf

        nums = partes[5].split(",")
        while len(nums) < 24:
            nums.append("")
        for mes in range(1, 13):
            tmin_txt = nums[(mes - 1) * 2].strip()
            tmax_txt = nums[(mes - 1) * 2 + 1].strip()
            if tmin_txt == "" or tmax_txt == "":
                continue
            tmin = float(tmin_txt)
            tmax = float(tmax_txt)
            if tmax < tmin:
                tmin, tmax = tmax, tmin
            chave = (ano, mes)
            if chave not in dados:
                dados[chave] = [tmin, tmax]
            else:
                if tmin < dados[chave][0]:
                    dados[chave][0] = tmin
                if tmax > dados[chave][1]:
                    dados[chave][1] = tmax

    # Criosfera fica com latitude -84. O Brasil nao passa de uns 34 S.
    if lat != "":
        try:
            lat_f = float(lat)
        except ValueError:
            lat_f = None
        if lat_f is not None and (lat_f < -40 or lat_f > 8):
            return None, [-1]

    soma_min = [0.0] * 13
    soma_max = [0.0] * 13
    qtd = [0] * 13
    for (ano, mes), par in dados.items():
        soma_min[mes] += par[0]
        soma_max[mes] += par[1]
        qtd[mes] += 1

    # se algum mes (jan..dez) nao aparece em ano nenhum, elimina a estacao
    meses_vazios = []
    for mes in range(1, 13):
        if qtd[mes] == 0:
            meses_vazios.append(mes)
    if meses_vazios:
        return None, meses_vazios

    media_min = [0.0] * 13
    media_max = [0.0] * 13
    for mes in range(1, 13):
        media_min[mes] = soma_min[mes] / qtd[mes]
        media_max[mes] = soma_max[mes] / qtd[mes]

    vetor = []
    for ano in range(ANO_INICIO, ANO_FIM + 1):
        for mes in range(1, 13):
            if (ano, mes) in dados:
                tmin, tmax = dados[(ano, mes)]
            else:
                # ano sem esse mes: preenche com a media desse mes
                tmin = media_min[mes]
                tmax = media_max[mes]
            vetor.append(tmin)
            vetor.append(tmax)

    if lat == "":
        lat = "NA"
    if lon == "":
        lon = "NA"
    if nome == "":
        nome = "?"
    if uf == "":
        uf = "?"

    texto_vetor = ",".join("%.4f" % v for v in vetor)
    linha = "%s;%s;%s;%s;%s\t%s" % (codigo, nome, uf, lat, lon, texto_vetor)
    return linha, []


def main():
    entrada = io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8", errors="replace")
    atual = None
    valores = []

    def despeja():
        if atual is None:
            return
        linha, _vazios = reduzir_grupo(atual, valores)
        if linha is not None:
            print(linha)

    for bruta in entrada:
        bruta = bruta.strip()
        if bruta == "" or "\t" not in bruta:
            continue
        codigo, valor = bruta.split("\t", 1)
        if atual is None:
            atual = codigo
        if codigo != atual:
            despeja()
            atual = codigo
            valores = [valor]
        else:
            valores.append(valor)
    despeja()


if __name__ == "__main__":
    main()
