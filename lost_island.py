import json
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="LOST ISLAND", layout="wide")

st.markdown(
    """
    <style>
        .block-container { padding-top: 0.5rem; padding-bottom: 0rem; max-width: 1060px; }
        header, footer { visibility: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)

GAME_CODE = r'''
import tkinter as tk
import random
import math
import time

# LOST ISLAND - aventura 2D em Tkinter (sem bibliotecas extras)
# Controles:
# WASD ou setas = mover | ESPACO = atacar
# E = coletar / falar / abrir bau / portal / embarcar
# 1 ou 2 = escolhas no dialogo com o Chefe da Vila
# F = comer | G = beber | C = criar fogueira (3 madeira)
# R = chamar helicoptero (apos achar a caixa-preta) | ENTER = reiniciar
# ============================================================

LARGURA, ALTURA = 1000, 650
MUNDO_W, MUNDO_H = 2800, 2100
ILHA_BOSS_W, ILHA_BOSS_H = 1500, 1200
FPS = 60

# Ciclo de dia/noite mais rapido
DURACAO_DIA_FASE = 14.0
DURACAO_ENTARDECER = 3.0
DURACAO_NOITE_FASE = 14.0
DURACAO_AMANHECER = 3.0
DURACAO_CICLO_TOTAL = DURACAO_DIA_FASE + DURACAO_ENTARDECER + DURACAO_NOITE_FASE + DURACAO_AMANHECER
DURACAO_DIA_JOGO = 26.0

CLASSES = {
    "1": {"nome": "Pescador", "arma": "Tridente", "dano": 28, "alcance": 95, "vel": 220, "bonus": "coleta mais comida"},
    "2": {"nome": "Lenhador", "arma": "Machado", "dano": 43, "alcance": 85, "vel": 205, "bonus": "coleta mais madeira"},
    "3": {"nome": "Construtor", "arma": "Martelo", "dano": 48, "alcance": 90, "vel": 195, "bonus": "coleta mais pedra"},
    "4": {"nome": "Coletor", "arma": "Estilingue", "dano": 21, "alcance": 270, "vel": 215, "bonus": "coleta recursos extras"},
    "5": {"nome": "Caçador", "arma": "Arco", "dano": 34, "alcance": 330, "vel": 245, "bonus": "mais rápido e bom de caça"},
}

ARMAS_ESPECIAIS = [
    {"nome": "Lâmina Solar", "tipo": "espada", "dano": 78, "alcance": 125, "cor": "#ffd166", "borda": "#ff7b00"},
    {"nome": "Espada Celestial", "tipo": "espada", "dano": 84, "alcance": 130, "cor": "#72efdd", "borda": "#4361ee"},
    {"nome": "Canhão Estelar", "tipo": "arma_ranged", "dano": 74, "alcance": 390, "cor": "#ff5d8f", "borda": "#ffd166"},
    {"nome": "Arco Prismático", "tipo": "arma_ranged", "dano": 70, "alcance": 410, "cor": "#c77dff", "borda": "#4cc9f0"},
]

root = tk.Tk()
root.title("LOST ISLAND")
root.resizable(False, False)
canvas = tk.Canvas(root, width=LARGURA, height=ALTURA, bg="#75b95b", highlightthickness=0)
canvas.pack()

estado = "menu"
cinematica = {"tempo": 0.0, "duracao": 8.5, "tipo": "intro"}
classe = None
jogador = {}
recursos = []
criaturas = []
lacaios_boss = []
morcegos_caverna = []
aldeoes_hostis = []
macacos_banana = []
golems_ilha = []
chefe_vila = None
bau_vila = {"x": 1620, "y": 470, "visivel": False, "aberto": False}
dialogo_vila = {"aberto": False}
portal_boss_ilha = {"visivel": False, "x": 860, "y": 390, "pulso": 0.0}
portal_retorno_ilha = {"x": 260, "y": 950, "pulso": 0.0}
boss_ilha = None
recompensa_boss = {"escolha": None}
vila = {"x": 1620, "y": 470, "raio": 390}
ferreiro = {"x": 1770, "y": 650}
castelo = {"x": 2180, "y": 470}
chefe_castelo = None
soldados_castelo = []
puzzle_castelo = {"sequencia":, "progresso": 0, "escudo_aberto": 0.0, "feito": False}
fogueiras = []
projetis_jogador = []
projetis_inimigos = []
particulas = []
efeitos_ataque = []
caverna = {"x": 1730, "y": 1280}
chefe = None
bau = {"x": 520, "y": 390, "visivel": False, "aberto": False}
estatua_cosmica = {"x": 760, "y": 390, "visivel": False, "ativa": False, "pulso": 0.0}
caixa_preta = {"x": 2140, "y": 260, "spawnada": False, "encontrada": False}
rei_macaco = None
helicoptero = {"x": 900, "y": 600, "visivel": False, "rotor": 0.0, "pouso": 0.0}
mensagem = "Escolha uma classe para começar."
mensagem_ate = 0.0
ultimo_frame = time.perf_counter()
tempo_global = 0.0
tempo_dia = 0.0
dia_atual = 1
spawn_noturno_cd = 4.5
era_noite_anterior = False
teclas = set()
camera_x = camera_y = 0.0


def limitar(v, minimo, maximo):
    return max(minimo, min(maximo, v))


def distancia(x1, y1, x2, y2):
    return math.hypot(x2 - x1, y2 - y1)


def avisar(txt, duracao=3.0):
    global mensagem, mensagem_ate
    mensagem = txt
    mensagem_ate = time.perf_counter() + duracao


def criar_particulas(x, y, cor, n, vel_min=35, vel_max=140, vida_min=0.25, vida_max=0.6):
    limite_particulas = 300
    n = min(n, max(0, limite_particulas - len(particulas)))
    for _ in range(n):
        a = random.random() * math.tau
        v = random.uniform(vel_min, vel_max)
        particulas.append({
            "x": x,
            "y": y,
            "vx": math.cos(a) * v,
            "vy": math.sin(a) * v,
            "vida": random.uniform(vida_min, vida_max),
            "vida_max": vida_max,
            "cor": cor,
            "raio": random.uniform(2.5, 5.2),
        })


def fase_do_dia():
    pos = tempo_dia % DURACAO_CICLO_TOTAL
    if pos < DURACAO_DIA_FASE:
        return "Dia", 0.0
    pos -= DURACAO_DIA_FASE
    if pos < DURACAO_ENTARDECER:
        return "Entardecer", pos / DURACAO_ENTARDECER
    pos -= DURACAO_ENTARDECER
    if pos < DURACAO_NOITE_FASE:
        return "Noite", 1.0
    pos -= DURACAO_NOITE_FASE
    return "Amanhecer", max(0.0, 1.0 - (pos / DURACAO_AMANHECER))


def criar_monstro(tipo, x, y, noturno=False):
    perfis = {
        "aranha": {
            "vida": 62, "vel": 116.0, "dano": 10, "ranged": True,
            "proj_tipo": "teia", "proj_cor": "#d8f3dc", "cd_proj": 2.0,
        },
        "esqueleto": {
            "vida": 72, "vel": 86.0, "dano": 12, "ranged": True,
            "proj_tipo": "osso", "proj_cor": "#f8f9fa", "cd_proj": 2.25,
        },
        "lobisomem": {
            "vida": 98, "vel": 136.0, "dano": 15, "ranged": False,
            "proj_tipo": None, "proj_cor": None, "cd_proj": 99.0,
        },
        "bicho": {
            "vida": 68, "vel": 84.0, "dano": 8, "ranged": False,
            "proj_tipo": None, "proj_cor": None, "cd_proj": 99.0,
        },
    }
    p = perfis.get(tipo, perfis["bicho"])
    mult_vida = 1.2 if noturno else 1.0
    vida_max = int(p["vida"] * mult_vida)
    return {
        "tipo": tipo,
        "x": x,
        "y": y,
        "vida": vida_max,
        "vida_max": vida_max,
        "vel": p["vel"] * (1.1 if noturno else 1.0),
        "dano": p["dano"],
        "ranged": p["ranged"],
        "proj_tipo": p["proj_tipo"],
        "proj_cor": p["proj_cor"],
        "ataque_cd": 0.0,
        "proj_cd": random.uniform(0.8, p["cd_proj"]),
        "cd_proj_base": p["cd_proj"],
        "hit_flash": 0.0,
        "fase": random.random() * math.tau,
        "noturno": noturno,
    }


def criar_aldeao_hostil(x, y, invocado=False):
    return {
        "x": x,
        "y": y,
        "vida": 75 if not invocado else 65,
        "vida_max": 75 if not invocado else 65,
        "vel": 104.0 if not invocado else 114.0,
        "dano": 12 if not invocado else 13,
        "ataque_cd": 0.4 if invocado else 0.0,
        "hit_flash": 0.0,
        "fase": random.random() * math.tau,
        "invocado": invocado,
    }


def criar_macaco_espada_banana(x, y):
    return {
        "x": x,
        "y": y,
        "vida": 78,
        "vida_max": 78,
        "vel": 152.0,
        "dano": 15,
        "ataque_cd": 0.35,
        "hit_flash": 0.16,
        "fase": random.random() * math.tau,
    }


def criar_morcego_cajado(x, y):
    return {
        "x": x,
        "y": y,
        "vida": 46,
        "vida_max": 46,
        "vel": 168.0,
        "dano": 14,
        "ataque_cd": 0.25,
        "hit_flash": 0.16,
        "fase": random.random() * math.tau,
    }


def criar_golem_pedra(x, y):
    return {
        "x": x,
        "y": y,
        "vida": 155,
        "vida_max": 155,
        "vel": 112.0,
        "dano": 24,
        "ataque_cd": 0.35,
        "hit_flash": 0.16,
        "fase": random.random() * math.tau,
    }


def spawnar_monstros_noite(quantidade=5, burst=False):
    if len(criaturas) >= 28:
        return
    tipos_noturnos = ["aranha", "esqueleto", "lobisomem", "bicho"]
    criados = 0
    for _ in range(quantidade):
        if len(criaturas) >= 28:
            break
        ang = random.random() * math.tau
        dist = random.uniform(260, 520)
        sx = limitar(jogador["x"] + math.cos(ang) * dist, 90, MUNDO_W - 90)
        sy = limitar(jogador["y"] + math.sin(ang) * dist, 90, MUNDO_H - 90)
        if distancia(sx, sy, jogador["x"], jogador["y"]) < 190:
            continue
        tipo = random.choice(tipos_noturnos)
        m = criar_monstro(tipo, sx, sy, noturno=True)
        criaturas.append(m)
        efeitos_ataque.append({
            "x": sx, "y": sy, "raio": 26, "vida": 0.22, "vida_max": 0.22, "cor": "#9d4edd"
        })
        criar_particulas(sx, sy, "#9d4edd", 10, 25, 110, 0.25, 0.5)
        criados += 1
    if burst and criados > 0:
        avisar("A NOITE CAIU! Monstros sombrios (aranhas, esqueletos e lobisomens) surgiram!", 4.2)


def sortear_caixa_preta_distante():
    bases = [(2150, 250), (2180, 1650), (240, 1660), (2050, 860)]
    bx, by = random.choice(bases)
    for _ in range(15):
        nx = limitar(bx + random.randint(-100, 100), 150, MUNDO_W - 150)
        ny = limitar(by + random.randint(-100, 100), 150, MUNDO_H - 150)
        if distancia(nx, ny, 520, 500) >= 1200 and distancia(nx, ny, 1110, 850) >= 320:
            return nx, ny
    return bx, by


def sortear_posicao_helicoptero():
    for _ in range(25):
        hx = random.randint(220, MUNDO_W - 220)
        hy = random.randint(220, MUNDO_H - 220)
        if distancia(hx, hy, 1110, 850) >= 290 and distancia(hx, hy, caverna["x"], caverna["y"]) >= 180:
            return hx, hy
    return 620, 520


def spawnar_caixa_e_rei_macaco():
    global caixa_preta, rei_macaco
    cpx, cpy = sortear_caixa_preta_distante()
    caixa_preta = {"x": cpx, "y": cpy, "spawnada": True, "encontrada": False}
    rei_macaco = {
        "x": cpx + random.randint(-60, 60),
        "y": cpy + random.randint(-60, 60),
        "vida": 320,
        "vida_max": 320,
        "vel": 132.0,
        "dano": 28,
        "ataque_cd": 0.35,
        "hit_flash": 0.16,
        "fase": random.random() * math.tau,
    }