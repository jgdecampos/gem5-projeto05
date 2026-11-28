import subprocess
import os
import sys

MODOS = ["uniforme", "desbalanceado", "corrigido"]
NUCLEOS = [2, 4, 8]
BARREIRAS = {"futex": "bin/triang", "ativa": "bin/triang_ativa"}
PERIODOS = ["100ns", "300ns", "1us", "10us", "100us"]
SEMENTES = [1, 2, 3]

# Ajuste N conforme o tempo disponível (10000 pode demorar horas no gem5)
N_PROBLEMA = "1000"
RODADAS = "1"

GEM5 = "./build/X86/gem5.opt"
SISTEMA = "configs/projetos/p05/sistema_p05.py"
SAIDA = "resultados"


def combinacoes():
    combs = []
    # Parte A: 3 modos x nucleos x barreiras x sementes
    for modo in MODOS:
        for n in NUCLEOS:
            for b in BARREIRAS:
                for s in SEMENTES:
                    combs.append({
                        "parte": "A",
                        "modo": modo,
                        "cores": n,
                        "barreira": b,
                        "seed": s,
                        "period": "10us",
                        "detector": True,
                    })
    # Parte B: sensibilidade ao período (apenas desbalanceado, 4 núcleos)
    for p in PERIODOS:
        combs.append({
            "parte": "B",
            "modo": "desbalanceado",
            "cores": 4,
            "barreira": "futex",
            "seed": 1,
            "period": p,
            "detector": True,
        })
    # Parte C: custo com/sem detector (4 núcleos, desbalanceado)
    combs.append({
        "parte": "C",
        "modo": "desbalanceado",
        "cores": 4,
        "barreira": "futex",
        "seed": 1,
        "period": "10us",
        "detector": True,
    })
    combs.append({
        "parte": "C",
        "modo": "desbalanceado",
        "cores": 4,
        "barreira": "futex",
        "seed": 1,
        "period": "10us",
        "detector": False,
    })
    return combs


def comando(comb):
    modo_num = {"uniforme": 0, "desbalanceado": 1, "corrigido": 2}[comb["modo"]]
    prog = BARREIRAS[comb["barreira"]]

    pasta_seed = "s%d" % comb["seed"]
    if comb["parte"] == "C":
        pasta_seed += "_det" if comb["detector"] else "_nodet"

    direcao = os.path.join(SAIDA, comb["parte"],
                           comb["modo"], "c%d" % comb["cores"],
                           comb["barreira"], "p%s" % comb["period"],
                           pasta_seed)
    os.makedirs(direcao, exist_ok=True)

    cmd = [
        GEM5,
        "-d", direcao,
        SISTEMA,
        "--cores", str(comb["cores"]),
        "--period", comb["period"],
    ]
    if comb["detector"]:
        cmd += ["--series", "serie.csv"]
    else:
        cmd.append("--no-detector")

    if comb["parte"] == "C":
        cmd += ["--max-ticks", "1000000000"]

    cmd += ["--", prog, str(comb["cores"]), N_PROBLEMA, RODADAS, str(modo_num)]
    return cmd, direcao


def main():
    combs = combinacoes()
    print("Total de combinacoes: %d" % len(combs))

    for i, comb in enumerate(combs, 1):
        cmd, direcao = comando(comb)
        stats_path = os.path.join(direcao, "stats.txt")

        # Pula se já foi executada com sucesso
        if os.path.exists(stats_path) and os.path.getsize(stats_path) > 0:
            print("[%d/%d] PULANDO (ja existe): %s" % (i, len(combs), direcao))
            continue

        print("[%d/%d] Executando: %s" % (i, len(combs), direcao))
        try:
            resultado = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
            if resultado.returncode != 0:
                print("  ERRO: codigo de saida %d" % resultado.returncode)
                print("  Stderr: %s" % resultado.stderr[-500:])
            else:
                linhas = resultado.stdout.strip().splitlines()
                saida_ultima = linhas[-1] if linhas else "sem saida"
                print("  OK: %s" % saida_ultima)
        except subprocess.TimeoutExpired:
            print("  ERRO: timeout apos 1 hora")
        except FileNotFoundError:
            print("  ERRO: gem5.opt nao encontrado em %s" % GEM5)
            break


if __name__ == "__main__":
    main()
