import sys
import os
import glob
import csv


def extrai_stats(caminho_stats):
    """Lê apenas o 1 bloco (ROI) do stats.txt e retorna métricas do detector + hostSeconds."""
    dados = {}
    dentro_bloco = False
    with open(caminho_stats) as f:
        for linha in f:
            linha = linha.strip()
            if "Begin Simulation Statistics" in linha:
                dentro_bloco = True
                continue
            if "End Simulation Statistics" in linha and dentro_bloco:
                break
            if not linha or linha.startswith("#"):
                continue
            partes = linha.split()
            if len(partes) < 2:
                continue
            chave, valor = partes[0], partes[1]
            if chave.startswith("system.detector") or chave in ("hostSeconds", "simTicks", "simSeconds"):
                dados[chave] = valor
    return dados


def conta_intervalos_csv(caminho_csv):
    """Conta intervalos únicos no serie.csv"""
    intervalos = set()
    with open(caminho_csv) as f:
        f.readline()  # pula cabeçalho
        for linha in f:
            valores = linha.strip().split(",")
            if len(valores) >= 3:
                # colunas 1 e 2 são (tick_ini, tick_fim) tanto no formato de 6 quanto de 9 colunas
                intervalos.add((valores[1], valores[2]))
    return len(intervalos)


def main():
    if len(sys.argv) < 2:
        print("Uso: extrai_p05.py <diretorio_de_resultados> [arquivo_saida.csv]")
        sys.exit(1)

    raiz = os.path.normpath(sys.argv[1])
    saida = sys.argv[2] if len(sys.argv) > 2 else "resultados_consolidados.csv"

    linhas_consolidadas = []

    for stats in sorted(glob.glob(os.path.join(raiz, "**", "stats.txt"), recursive=True)):
        rel = os.path.relpath(stats, raiz)
        partes_caminho = rel.split(os.sep)
        # Esperado: [parte, modo, cX, barreira, pY, sZ, 'stats.txt']
        if len(partes_caminho) < 7:
            continue

        parte = partes_caminho[0]
        modo = partes_caminho[1]
        nucleos = partes_caminho[2].replace("c", "")
        barreira = partes_caminho[3]
        periodo = partes_caminho[4].replace("p", "")
        seed = partes_caminho[5].replace("s", "")

        dados = extrai_stats(stats)
        tem_detector = any(k.startswith("system.detector") for k in dados)

        linha = {
            "parte": parte,
            "modo": modo,
            "nucleos": nucleos,
            "barreira": barreira,
            "periodo": periodo,
            "seed": seed,
            "detector": tem_detector,
        }

        for chave, valor in dados.items():
            nome_chave = chave.replace("system.detector.", "")
            linha[nome_chave] = valor

        diretorio = os.path.dirname(stats)
        csv_serie = os.path.join(diretorio, "serie.csv")
        linha["intervalos_csv"] = conta_intervalos_csv(csv_serie) if os.path.exists(csv_serie) else ""

        linhas_consolidadas.append(linha)

    if linhas_consolidadas:
        fixas = ["parte", "modo", "nucleos", "barreira", "periodo", "seed", "detector"]
        todas_chaves = set()
        for l in linhas_consolidadas:
            todas_chaves.update(l.keys())
        colunas = fixas + sorted([c for c in todas_chaves if c not in fixas])

        with open(saida, "w", newline="") as f:
            escritor = csv.DictWriter(f, fieldnames=colunas)
            escritor.writeheader()
            for linha in linhas_consolidadas:
                escritor.writerow(linha)

        print("Consolidado %d execucoes em %s" % (len(linhas_consolidadas), saida))
    else:
        print("Nenhum stats.txt encontrado em %s" % raiz)


if __name__ == "__main__":
    main()
