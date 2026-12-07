#!/usr/bin/env python3
# Le um arquivo inteiro do INMET (o professor disse que o arquivo
# cabe num bloco, entao o mapper recebe o arquivo completo) e
# calcula a temperatura minima e maxima de cada mes daquele ano.

import sys
import unicodedata


def simplificar(texto):
    texto = texto.upper()
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return texto


def numero(texto):
    # campo vazio ou -9999 = dado faltando, a gente ignora
    texto = texto.strip()
    if texto == "" or texto == "-9999":
        return None
    texto = texto.replace(",", ".")
    try:
        valor = float(texto)
    except ValueError:
        return None
    # temperatura absurda tambem e lixo de sensor
    if valor < -80 or valor > 60:
        return None
    return valor


def coordenada(texto):
    texto = texto.strip().replace(",", ".")
    if texto == "" or texto == "-9999":
        return None
    try:
        valor = float(texto)
    except ValueError:
        return None
    if valor < -90 or valor > 90:
        return None
    return valor


def achar_colunas(cabecalho):
    colunas = cabecalho.split(";")
    idx_min = None
    idx_max = None
    for i, coluna in enumerate(colunas):
        nome = simplificar(coluna)
        if "TEMPERATURA" not in nome:
            continue
        if "ORVALHO" in nome:
            continue
        if "MAXIMA" in nome:
            idx_max = i
        if "MINIMA" in nome:
            idx_min = i
    return idx_min, idx_max


def data_ano_mes(texto):
    texto = texto.strip()
    if "/" in texto:
        partes = texto.split("/")
    elif "-" in texto:
        partes = texto.split("-")
    else:
        return None
    if len(partes) < 3:
        return None
    try:
        ano = int(partes[0])
        mes = int(partes[1])
    except ValueError:
        return None
    if ano < 2000 or ano > 2026 or mes < 1 or mes > 12:
        return None
    return ano, mes


def limpar(texto):
    return texto.replace(";", " ").replace("|", " ").replace("\t", " ").strip()


def processar(texto):
    # devolve uma lista de linhas "codigo \t ano|lat|lon|uf|nome|min,max,..."
    codigo = ""
    nome = ""
    uf = ""
    lat = ""
    lon = ""
    idx_min = None
    idx_max = None
    viu_cabecalho = False

    # ano -> mes -> [min, max]
    por_ano = {}

    for bruta in texto.splitlines():
        linha = bruta.strip()
        if linha == "":
            continue

        if not viu_cabecalho:
            # o cabecalho de verdade tem varias colunas
            # "DATA DE FUNDACAO" tambem comeca com DATA, mas so tem um ";"
            if simplificar(linha).startswith("DATA") and linha.count(";") > 5:
                idx_min, idx_max = achar_colunas(linha)
                viu_cabecalho = True
                continue
            if ";" not in linha:
                continue
            esquerda, direita = linha.split(";", 1)
            chave = simplificar(esquerda).replace(":", "").strip()
            valor = direita.strip()
            if chave == "UF":
                uf = limpar(valor)
            elif "CODIGO" in chave:
                codigo = limpar(valor)
            elif "ESTACAO" in chave:
                nome = limpar(valor)
            elif chave == "LATITUDE":
                lat = valor
            elif chave == "LONGITUDE":
                lon = valor
            continue

        if idx_min is None or idx_max is None:
            continue

        colunas = linha.split(";")
        if len(colunas) <= max(idx_min, idx_max):
            continue
        quando = data_ano_mes(colunas[0])
        if quando is None:
            continue
        ano, mes = quando
        tmin = numero(colunas[idx_min])
        tmax = numero(colunas[idx_max])
        if tmin is None and tmax is None:
            continue

        if ano not in por_ano:
            por_ano[ano] = {}
        if mes not in por_ano[ano]:
            por_ano[ano][mes] = [None, None]
        if tmin is not None:
            atual = por_ano[ano][mes][0]
            if atual is None or tmin < atual:
                por_ano[ano][mes][0] = tmin
        if tmax is not None:
            atual = por_ano[ano][mes][1]
            if atual is None or tmax > atual:
                por_ano[ano][mes][1] = tmax

    if codigo == "" or not viu_cabecalho:
        return []

    # lat/lon podem vir com virgula
    lat_num = coordenada(lat)
    lon_num = coordenada(lon)
    lat_txt = "" if lat_num is None else ("%.6f" % lat_num)
    lon_txt = "" if lon_num is None else ("%.6f" % lon_num)

    saidas = []
    for ano in sorted(por_ano):
        pedacos = []
        for mes in range(1, 13):
            par = por_ano[ano].get(mes)
            if par is None or par[0] is None or par[1] is None:
                # mes incompleto: o reducer trata como faltando
                pedacos.append("")
                pedacos.append("")
            else:
                tmin, tmax = par
                if tmax < tmin:
                    tmin, tmax = tmax, tmin
                pedacos.append("%.4f" % tmin)
                pedacos.append("%.4f" % tmax)
        valor = "%d|%s|%s|%s|%s|%s" % (ano, lat_txt, lon_txt, uf, nome, ",".join(pedacos))
        saidas.append(codigo + "\t" + valor)
    return saidas


if __name__ == "__main__":
    bruto = sys.stdin.buffer.read()
    try:
        texto = bruto.decode("utf-8")
    except UnicodeDecodeError:
        texto = bruto.decode("latin-1")
    for linha in processar(texto):
        print(linha)
