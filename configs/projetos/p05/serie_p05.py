import sys
import os
import pandas as pd


def carrega(caminho):
    """Carrega o CSV consolidado gerado pelo extrai_p05.py."""
    df = pd.read_csv(caminho)
    if "nucleos" in df.columns:
        df["nucleos"] = df["nucleos"].astype(str)
    return df


def periodo_para_us(texto):
    """Converte '100ns', '10us', '1ms' para float em microssegundos."""
    t = str(texto).strip().lower()
    if t.endswith("ns"):
        return float(t[:-2]) / 1000.0
    if t.endswith("us"):
        return float(t[:-2])
    if t.endswith("ms"):
        return float(t[:-2]) * 1000.0
    try:
        return float(t)
    except ValueError:
        return float("nan")


def grafico_ipc_por_nucleo(s, saida):
    """Gráfico 1: IPC por núcleo no modo desbalanceado (4 núcleos)."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib não instalado, pulando gráficos")
        return

    os.makedirs(saida, exist_ok=True)

    sub = s[(s["parte"] == "A") & (s["modo"] == "desbalanceado") & (s["nucleos"] == "4")]
    if sub.empty:
        print("Sem dados para gráfico IPC por núcleo")
        return

    plt.figure(figsize=(8, 5))
    colunas_cpu = [c for c in s.columns if c.startswith("ipcEff::cpu")]
    if colunas_cpu:
        for cpu in range(4):
            col = "ipcEff::cpu%d" % cpu
            if col in sub.columns:
                plt.plot(sub["seed"].astype(str), pd.to_numeric(sub[col], errors="coerce"),
                         marker="o", label="CPU %d" % cpu)
        plt.title("IPC efetivo por núcleo - desbalanceado (4 núcleos)")
        plt.xlabel("Seed")
        plt.ylabel("IPC")
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.savefig(os.path.join(saida, "grafico1_ipc_por_nucleo.png"), dpi=150)
        plt.close()
        print("Gráfico 1 salvo: %s/grafico1_ipc_por_nucleo.png" % saida)
    else:
        print("Colunas ipcEff::cpu não encontradas no CSV")


def grafico_cv_por_modo(s, saida):
    """Gráfico 2: CV do IPC por modo (uniforme, desbalanceado, corrigido)."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return

    os.makedirs(saida, exist_ok=True)

    sub = s[(s["parte"] == "A") & (s["nucleos"] == "4")]
    if sub.empty:
        print("Sem dados para gráfico CV por modo")
        return

    plt.figure(figsize=(8, 5))
    modos = ["uniforme", "desbalanceado", "corrigido"]
    cores = ["green", "red", "orange"]
    for modo, cor in zip(modos, cores):
        sub_m = sub[sub["modo"] == modo]
        if not sub_m.empty and "ipcCV" in sub_m.columns:
            valores = pd.to_numeric(sub_m["ipcCV"], errors="coerce")
            plt.plot([modo] * len(valores), valores, "o", color=cor, label=modo, alpha=0.6)

    plt.title("CV do IPC por modo de carga (4 núcleos)")
    plt.xlabel("Modo")
    plt.ylabel("CV do IPC")
    plt.grid(True, alpha=0.3)
    plt.savefig(os.path.join(saida, "grafico2_cv_por_modo.png"), dpi=150)
    plt.close()
    print("Gráfico 2 salvo: %s/grafico2_cv_por_modo.png" % saida)


def grafico_ocupacao_por_modo(s, saida):
    """Gráfico 3: Ocupação por núcleo comparando os 3 modos."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import numpy as np
    except ImportError:
        return

    os.makedirs(saida, exist_ok=True)

    sub = s[(s["parte"] == "A") & (s["nucleos"] == "4")]
    if sub.empty:
        print("Sem dados para gráfico ocupação")
        return

    plt.figure(figsize=(8, 5))
    modos = ["uniforme", "desbalanceado", "corrigido"]
    x = np.arange(len(modos))
    largura = 0.2

    for cpu in range(4):
        col = "occupancy::cpu%d" % cpu
        valores = []
        for modo in modos:
            sub_m = sub[sub["modo"] == modo]
            if not sub_m.empty and col in sub_m.columns:
                v = pd.to_numeric(sub_m[col], errors="coerce").mean()
                valores.append(v if not pd.isna(v) else 0)
            else:
                valores.append(0)
        plt.bar(x + cpu * largura, valores, largura, label="CPU %d" % cpu, alpha=0.8)

    plt.title("Ocupação por núcleo - 4 núcleos")
    plt.xlabel("Modo")
    plt.ylabel("Ocupação")
    plt.xticks(x + 1.5 * largura, modos)
    plt.ylim(0, 1.1)
    plt.legend()
    plt.grid(True, alpha=0.3, axis="y")
    plt.savefig(os.path.join(saida, "grafico3_ocupacao.png"), dpi=150)
    plt.close()
    print("Gráfico 3 salvo: %s/grafico3_ocupacao.png" % saida)


def grafico_cv_vs_periodo(s, saida):
    """Gráfico 4: CV vs período de amostragem."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return

    os.makedirs(saida, exist_ok=True)

    sub = s[(s["parte"] == "B") & (s["modo"] == "desbalanceado") & (s["nucleos"] == "4")].copy()
    if sub.empty:
        print("Sem dados para gráfico CV vs período")
        return

    sub["periodo_us"] = sub["periodo"].apply(periodo_para_us)
    sub = sub.sort_values("periodo_us")

    plt.figure(figsize=(8, 5))
    if "intervalCV::mean" in sub.columns:
        cvs_int = pd.to_numeric(sub["intervalCV::mean"], errors="coerce")
        plt.plot(sub["periodo_us"], cvs_int, "o-", color="blue", linewidth=2, markersize=8,
                 label="CV médio por intervalo (intervalCV::mean)")
    if "ipcCV" in sub.columns:
        cvs_glob = pd.to_numeric(sub["ipcCV"], errors="coerce")
        plt.plot(sub["periodo_us"], cvs_glob, "s--", color="gray", linewidth=1.5, markersize=6,
                 label="CV global da ROI (ipcCV)")

    plt.xscale("log")
    plt.title("CV do IPC vs Período de amostragem")
    plt.xlabel("Período (µs)")
    plt.ylabel("CV")
    plt.legend()
    plt.grid(True, alpha=0.3, which="both")
    plt.savefig(os.path.join(saida, "grafico4_cv_vs_periodo.png"), dpi=150)
    plt.close()
    print("Gráfico 4 salvo: %s/grafico4_cv_vs_periodo.png" % saida)


def grafico_custo_instrumentacao(s, saida):
    """Gráfico 5: Custo da instrumentação (hostSeconds com/sem detector)."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return

    os.makedirs(saida, exist_ok=True)

    sub = s[(s["parte"] == "C") & (s["modo"] == "desbalanceado") & (s["nucleos"] == "4")]
    if sub.empty:
        print("Sem dados para gráfico custo instrumentação")
        return

    colunas_host = [c for c in s.columns if "host" in c.lower() or "second" in c.lower()]
    if not colunas_host:
        print("Coluna hostSeconds não encontrada no CSV consolidado")
        return

    plt.figure(figsize=(8, 5))
    col = "hostSeconds" if "hostSeconds" in sub.columns else colunas_host[0]
    det_str = sub["detector"].astype(str).str.lower()
    com = sub[det_str == "true"]
    sem = sub[det_str == "false"]

    valores_com = pd.to_numeric(com[col], errors="coerce").mean() if not com.empty else 0
    valores_sem = pd.to_numeric(sem[col], errors="coerce").mean() if not sem.empty else 0

    plt.bar([0, 1], [valores_sem, valores_com], color=["green", "red"], alpha=0.7)
    plt.xticks([0, 1], ["Sem detector", "Com detector"])
    plt.ylabel("hostSeconds (tempo de simulação)")
    plt.title("Custo da instrumentação - overhead do detector")
    plt.grid(True, alpha=0.3, axis="y")
    plt.savefig(os.path.join(saida, "grafico5_custo_instrumentacao.png"), dpi=150)
    plt.close()
    print("Gráfico 5 salvo: %s/grafico5_custo_instrumentacao.png" % saida)


def main():
    if len(sys.argv) < 2:
        print("Uso: serie_p05.py <arquivo_csv_consolidado> [diretorio_saida_graficos]")
        print("Exemplo: serie_p05.py resultados_consolidados.csv graficos/")
        sys.exit(1)

    caminho_csv = sys.argv[1]
    saida = sys.argv[2] if len(sys.argv) > 2 else "graficos"

    if not os.path.exists(caminho_csv):
        print("Arquivo não encontrado: %s" % caminho_csv)
        sys.exit(1)

    s = carrega(caminho_csv)
    print("Carregado %d linhas, %d colunas" % (len(s), len(s.columns)))

    grafico_ipc_por_nucleo(s, saida)
    grafico_cv_por_modo(s, saida)
    grafico_ocupacao_por_modo(s, saida)
    grafico_cv_vs_periodo(s, saida)
    grafico_custo_instrumentacao(s, saida)

    print("Todos os gráficos gerados em: %s/" % saida)


if __name__ == "__main__":
    main()
