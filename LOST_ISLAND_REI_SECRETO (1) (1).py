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
estruturas_boss = []
recompensa_boss = {"escolha": None}
vila = {"x": 1620, "y": 470, "raio": 390}
ferreiro = {"x": 1770, "y": 650}
castelo = {"x": 2180, "y": 470}
chefe_castelo = None
soldados_castelo = []
puzzle_castelo = {"sequencia": [2, 1, 3], "progresso": 0, "escudo_aberto": 0.0, "feito": False}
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
    # Limite global para manter efeitos bonitos sem sobrecarregar o Tkinter.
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
        "x": limitar(cpx - 95, 180, MUNDO_W - 180),
        "y": limitar(cpy + 45, 180, MUNDO_H - 180),
        "vida": 560,
        "vida_max": 560,
        "vel": 168.0,
        "dano": 26,
        "ataque_cd": 0.0,
        "banana_cd": 1.35,
        "pulo_cd": 1.75,
        "macaco_cd": 3.4,
        "hit_flash": 0.0,
        "fase": 0.0,
        "derrotado": False,
    }
    criar_particulas(cpx, cpy, "#ffd166", 26, 50, 190, 0.4, 0.85)
    criar_particulas(rei_macaco["x"], rei_macaco["y"], "#ff9f1c", 32, 50, 200, 0.4, 0.9)
    avisar("DIA 10! O REI MACACO RÁPIDO surgiu com a Caixa-Preta e macacos de espada de banana!", 7.0)


def criar_mundo():
    global recursos, criaturas, lacaios_boss, morcegos_caverna, aldeoes_hostis, macacos_banana, golems_ilha
    global chefe_vila, bau_vila, dialogo_vila, portal_boss_ilha, boss_ilha, chefe_castelo, soldados_castelo, puzzle_castelo
    global fogueiras, projetis_jogador, projetis_inimigos, particulas, efeitos_ataque
    global chefe, bau, estatua_cosmica, caixa_preta, rei_macaco, helicoptero
    global tempo_dia, dia_atual, spawn_noturno_cd, era_noite_anterior

    recursos = []
    criaturas = []
    lacaios_boss = []
    morcegos_caverna = []
    aldeoes_hostis = []
    macacos_banana = []
    golems_ilha = []
    fogueiras = []
    projetis_jogador = []
    projetis_inimigos = []
    particulas = []
    efeitos_ataque = []
    tempo_dia = 0.0
    dia_atual = 1
    spawn_noturno_cd = 3.5
    era_noite_anterior = False
    dialogo_vila = {"aberto": False}
    bau_vila = {"x": vila["x"], "y": vila["y"] + 34, "visivel": False, "aberto": False}
    portal_boss_ilha = {"visivel": False, "x": 860, "y": 390, "pulso": 0.0}
    boss_ilha = None

    for _ in range(54):
        rx = random.randint(120, MUNDO_W - 120)
        ry = random.randint(120, MUNDO_H - 120)
        if distancia(rx, ry, 520, 500) < 100 or distancia(rx, ry, caverna["x"], caverna["y"]) < 140:
            continue
        if distancia(rx, ry, vila["x"], vila["y"]) < vila["raio"] + 55:
            continue
        recursos.append({
            "tipo": random.choice(["arvore", "pedra", "comida", "agua"]),
            "x": rx,
            "y": ry,
            "quantidade": random.randint(3, 6),
            "fase": random.random() * math.tau,
        })

    for _ in range(15):
        recursos.append({
            "tipo": "agua",
            "x": random.randint(910, 1310),
            "y": random.randint(680, 1020),
            "quantidade": 99,
            "fase": random.random() * math.tau,
        })

    # Veios de ferro e moedas antigas nas trilhas ao redor da civilização.
    for i in range(16):
        ang = (i / 16) * math.tau
        raio = random.randint(420, 760)
        rx = limitar(vila["x"] + math.cos(ang) * raio, 100, MUNDO_W - 100)
        ry = limitar(vila["y"] + math.sin(ang) * raio, 100, MUNDO_H - 100)
        recursos.append({"tipo": "ferro", "x": rx, "y": ry, "quantidade": random.randint(2, 4), "fase": random.random() * math.tau})
    for i in range(26):
        ang = random.random() * math.tau
        raio = random.randint(300, 820)
        rx = limitar(vila["x"] + math.cos(ang) * raio, 100, MUNDO_W - 100)
        ry = limitar(vila["y"] + math.sin(ang) * raio, 100, MUNDO_H - 100)
        recursos.append({"tipo": "moeda", "x": rx, "y": ry, "quantidade": 1, "fase": random.random() * math.tau})

    tipos_iniciais = ["aranha", "esqueleto", "lobisomem", "bicho"]
    for idx in range(12):
        cx = random.randint(280, MUNDO_W - 280)
        cy = random.randint(280, MUNDO_H - 280)
        if distancia(cx, cy, 520, 500) < 240:
            cx += 280
        if distancia(cx, cy, vila["x"], vila["y"]) < vila["raio"] + 40:
            cy += 240
        criaturas.append(criar_monstro(tipos_iniciais[idx % len(tipos_iniciais)], cx, cy, noturno=False))

    chefe_vila = {
        "x": vila["x"],
        "y": vila["y"] - 10,
        "vida": 520,
        "vida_max": 520,
        "vel": 102.0,
        "dano": 26,
        "ataque_cd": 0.0,
        "invocar_cd": 3.8,
        "hit_flash": 0.0,
        "fase": 0.0,
        "hostil": False,
        "recebeu_comida": False,
        "derrotado": False,
    }

    # Boss da Caverna muito mais forte + cajado que spawna morcegos
    chefe = {
        "x": 690,
        "y": 390,
        "vida": 620,
        "vida_max": 620,
        "vel": 96.0,
        "dano": 22,
        "ataque_cd": 0.0,
        "invocar_cd": 4.8,
        "cajado_cd": 5.2,
        "hit_flash": 0.0,
        "fase": 0.0,
        "ativo": False,
        "derrotado": False,
    }

    bau = {"x": 520, "y": 390, "visivel": False, "aberto": False}
    estatua_cosmica = {"x": 760, "y": 390, "visivel": False, "ativa": False, "pulso": 0.0}
    caixa_preta = {"x": 2140, "y": 260, "spawnada": False, "encontrada": False}
    rei_macaco = None
    helicoptero = {"x": 900, "y": 600, "visivel": False, "rotor": 0.0, "pouso": 0.0}
    chefe_castelo = None
    soldados_castelo = []
    puzzle_castelo = {"sequencia": [2, 1, 3], "progresso": 0, "escudo_aberto": 0.0, "feito": False}


def iniciar_jogo(tecla):
    global estado, classe, jogador
    if tecla not in CLASSES:
        return
    classe = CLASSES[tecla]
    jogador = {
        "x": 520,
        "y": 500,
        "vida": 100,
        "vida_max": 100,
        "fome": 100,
        "sede": 100,
        "madeira": 0,
        "pedra": 0,
        "ferro": 0,
        "moedas": 0,
        "armadura_ferro": False,
        "comida": 2,
        "agua": 2,
        "direcao": (1.0, 0.0),
        "ataque_cd": 0.0,
        "ataque_anim": 0.0,
        "invul": 0.0,
        "anim": 0.0,
        "armadura": False,
        "poder_cosmico": False,
        "arma_especial": None,
        "rei_da_ilha": False,
    }
    criar_mundo()
    cinematica.update({"tempo": 0.0, "duracao": 8.5, "tipo": "intro"})
    estado = "cinematica_intro"
    avisar("", 0)



def entrar_castelo():
    global estado, chefe_castelo
    projetis_jogador.clear()
    projetis_inimigos.clear()
    efeitos_ataque.clear()
    if chefe_castelo is None:
        chefe_castelo = {
            "x": 760, "y": 330, "vida": 1450, "vida_max": 1450,
            "vel": 112.0, "dano": 30, "ataque_cd": 0.0,
            "invocar_cd": 6.5, "hit_flash": 0.0, "fase": 0.0,
            "derrotado": False
        }
        soldados_castelo.clear()
        puzzle_castelo.update({"sequencia": [2, 1, 3], "progresso": 0, "escudo_aberto": 0.0, "feito": False})
    estado = "castelo"
    jogador["x"], jogador["y"] = 165, 330
    avisar("CASTELO DA CIVILIZAÇÃO: derrote o Lorde de Ferro!", 5.0)


def invocar_soldados_castelo():
    """O Lorde chama guardas reforçados durante a luta."""
    if not chefe_castelo or chefe_castelo["derrotado"] or len(soldados_castelo) >= 4:
        return
    for _ in range(2):
        if len(soldados_castelo) >= 4:
            break
        ang = random.random() * math.tau
        sx = limitar(chefe_castelo["x"] + math.cos(ang) * 95, 100, LARGURA - 100)
        sy = limitar(chefe_castelo["y"] + math.sin(ang) * 95, 145, ALTURA - 100)
        soldado = criar_aldeao_hostil(sx, sy, invocado=True)
        soldado["vida"] = soldado["vida_max"] = 105
        soldado["dano"] = 16
        soldado["vel"] = 126.0
        soldados_castelo.append(soldado)
        criar_particulas(sx, sy, "#ffb703", 14, 35, 135, 0.25, 0.6)
    avisar("O LORDE INVOCOU SOLDADOS! Elimine os guardas!", 2.8)


def resolver_puzzle_castelo(tecla):
    """Sequência de runas: 2 -> 1 -> 3. Resolver quebra o escudo do Lorde."""
    if estado != "castelo" or not chefe_castelo or chefe_castelo["derrotado"] or puzzle_castelo["escudo_aberto"] > 0:
        return
    esperado = puzzle_castelo["sequencia"][puzzle_castelo["progresso"]]
    if tecla == esperado:
        puzzle_castelo["progresso"] += 1
        if puzzle_castelo["progresso"] >= len(puzzle_castelo["sequencia"]):
            puzzle_castelo["feito"] = True
            puzzle_castelo["escudo_aberto"] = 10.0
            puzzle_castelo["progresso"] = 0
            avisar("PUZZLE RESOLVIDO! O escudo do Lorde caiu por 10 segundos!", 4.5)
        else:
            avisar(f"Runa correta! {puzzle_castelo['progresso']}/3 — continue!", 1.5)
    else:
        puzzle_castelo["progresso"] = 0
        avisar("Runa errada! A sequência reiniciou: 2 → 1 → 3.", 2.2)


def entrar_caverna():
    global estado
    projetis_jogador.clear()
    projetis_inimigos.clear()
    efeitos_ataque.clear()
    dialogo_vila["aberto"] = False
    if estado == "ilha" and distancia(jogador["x"], jogador["y"], caverna["x"], caverna["y"]) < 105:
        estado = "caverna"
        chefe["ativo"] = True
        jogador["x"], jogador["y"] = 200, 390
        avisar("Guardião da Caverna: chefe intermediário. Desvie do cajado e dos morcegos!", 5.5)
    elif estado == "caverna" and distancia(jogador["x"], jogador["y"], 90, 390) < 85:
        estado = "ilha"
        jogador["x"], jogador["y"] = caverna["x"] - 115, caverna["y"]
        avisar("Você voltou para a ilha principal.", 3.0)


def teleportar_para_boss_ilha():
    global estado, boss_ilha, golems_ilha, estruturas_boss
    projetis_jogador.clear()
    projetis_inimigos.clear()
    efeitos_ataque.clear()
    golems_ilha.clear()
    estruturas_boss = [
        {"x": 330, "y": 285, "vida": 260, "vida_max": 260, "nome": "Obelisco do Norte", "estrutura_boss": True},
        {"x": 1170, "y": 285, "vida": 260, "vida_max": 260, "nome": "Obelisco do Leste", "estrutura_boss": True},
        {"x": 330, "y": 900, "vida": 260, "vida_max": 260, "nome": "Obelisco do Sul", "estrutura_boss": True},
        {"x": 1170, "y": 900, "vida": 260, "vida_max": 260, "nome": "Obelisco do Oeste", "estrutura_boss": True},
    ]
    estado = "cinematica_boss_ilha"
    cinematica.update({"tempo": 0.0, "duracao": 6.5, "tipo": "entrada_boss_ilha"})
    bx = ILHA_BOSS_W * 0.64
    by = ILHA_BOSS_H * 0.48
    jogador["x"], jogador["y"] = portal_retorno_ilha["x"] + 90, portal_retorno_ilha["y"]
    boss_ilha = {
        "x": bx,
        "y": by,
        "vida": 2600,
        "vida_max": 2600,
        "vel": 42.0,
        "dano": 34,
        "ataque_cd": 0.0,
        "golem_cd": 8.0,
        "ataque_especial_cd": 3.8,
        "disparo_cd": 2.0,
        "ataque_aviso": None,
        "puzzle_seq": [2, 3, 1],
        "puzzle_progresso": 0,
        "escudo": True,
        "vulneravel": 0.0,
        "fase_batalha": 1,
        "hit_flash": 0.0,
        "fase": 0.0,
        "movimento_cd": 1.0,
        "destino_x": ILHA_BOSS_W * 0.50,
        "destino_y": ILHA_BOSS_H * 0.50,
        "derrotado": False,
    }
    criar_particulas(bx, by, "#ff1e56", 42, 60, 220, 0.4, 0.95)
    criar_particulas(bx, by, "#ffd166", 28, 40, 180, 0.4, 0.85)
    avisar("A ILHA PROIBIDA... O REI SECRETO DESPERTOU!", 6.5)


def escolher_dialogo_vila(opcao):
    if not dialogo_vila["aberto"] or not chefe_vila:
        return
    dialogo_vila["aberto"] = False
    if opcao == "1":
        jogador["comida"] += 4
        jogador["fome"] = min(100.0, jogador["fome"] + 20.0)
        chefe_vila["recebeu_comida"] = True
        chefe_vila["hostil"] = False
        criar_particulas(chefe_vila["x"], chefe_vila["y"], "#74c69d", 16, 25, 110, 0.3, 0.6)
        avisar("Chefe da Vila: 'Pegue estas comidas (+4) e siga em paz pela ilha.'", 4.5)
    elif opcao == "2":
        chefe_vila["hostil"] = True
        chefe_vila["recebeu_comida"] = False
        for _ in range(3):
            ang = random.random() * math.tau
            rad = random.uniform(42, 90)
            ax = limitar(chefe_vila["x"] + math.cos(ang) * rad, 90, MUNDO_W - 90)
            ay = limitar(chefe_vila["y"] + math.sin(ang) * rad, 90, MUNDO_H - 90)
            aldeoes_hostis.append(criar_aldeao_hostil(ax, ay, invocado=True))
        criar_particulas(chefe_vila["x"], chefe_vila["y"], "#ff2a55", 22, 40, 160, 0.3, 0.7)
        avisar("Você falou mal do Chefe da Vila! Ele e os aldeões partiram para cima de você!", 5.0)


def calcular_bonus_coleta(tipo_recurso):
    nome = classe["nome"]
    if nome == "Lenhador" and tipo_recurso == "arvore":
        return 2
    if nome == "Construtor" and tipo_recurso == "pedra":
        return 2
    if nome == "Pescador" and tipo_recurso == "comida":
        return 2
    if nome == "Coletor":
        return 2 if random.random() < 0.7 else 1
    return 1


def abrir_bau_vila():
    if bau_vila["visivel"] and not bau_vila["aberto"]:
        if distancia(jogador["x"], jogador["y"], bau_vila["x"], bau_vila["y"]) < 78:
            bau_vila["aberto"] = True
            jogador["armadura"] = True
            jogador["vida_max"] = max(jogador["vida_max"], 145)
            jogador["vida"] = min(jogador["vida_max"], jogador["vida"] + 50)
            arma_sorteada = random.choice(ARMAS_ESPECIAIS)
            jogador["arma_especial"] = arma_sorteada
            criar_particulas(bau_vila["x"], bau_vila["y"], "#ffd166", 28, 50, 190, 0.4, 0.85)
            criar_particulas(bau_vila["x"], bau_vila["y"], arma_sorteada["cor"], 22, 40, 170, 0.4, 0.8)
            avisar(f"BAÚ DO CHEFE ABERTO! Ganhou ARMADURA + {arma_sorteada['nome'].upper()}!", 7.0)
            return True
    return False


def abrir_bau_e_estatua():
    if bau["visivel"] and not bau["aberto"] and distancia(jogador["x"], jogador["y"], bau["x"], bau["y"]) < 75:
        bau["aberto"] = True
        jogador["armadura"] = True
        jogador["vida_max"] = max(jogador["vida_max"], 130)
        jogador["vida"] = min(jogador["vida_max"], jogador["vida"] + 45)
        estatua_cosmica["visivel"] = True
        criar_particulas(bau["x"], bau["y"], "#ffd859", 24, 50, 180, 0.4, 0.8)
        criar_particulas(bau["x"], bau["y"], "#7ce8ff", 16, 40, 150, 0.4, 0.7)
        avisar("BAÚ ABERTO! Armadura Ancestral equipada e Estátua Cósmica revelada!", 6.0)
        return True

    if estatua_cosmica["visivel"] and distancia(jogador["x"], jogador["y"], estatua_cosmica["x"], estatua_cosmica["y"]) < 80:
        if not estatua_cosmica["ativa"]:
            estatua_cosmica["ativa"] = True
            jogador["poder_cosmico"] = True
            jogador["vida"] = jogador["vida_max"]
            portal_boss_ilha["visivel"] = True
            criar_particulas(estatua_cosmica["x"], estatua_cosmica["y"], "#c77dff", 30, 60, 210, 0.5, 0.9)
            criar_particulas(estatua_cosmica["x"], estatua_cosmica["y"], "#64dfdf", 22, 50, 190, 0.5, 0.9)
            criar_particulas(portal_boss_ilha["x"], portal_boss_ilha["y"], "#4cc9f0", 34, 50, 200, 0.5, 0.9)
            avisar("A ESTÁTUA REVELOU O SEGREDO! Um portal secreto surgiu na caverna!", 6.0)
        else:
            criar_particulas(estatua_cosmica["x"], estatua_cosmica["y"], "#e0aaff", 12, 30, 120, 0.3, 0.6)
            avisar("A Estátua Cósmica pulsa com energia pura.", 2.5)
        return True

    return False


def coletar():
    global estado
    if dialogo_vila["aberto"]:
        return

    if estado == "ilha":
        if distancia(jogador["x"], jogador["y"], ferreiro["x"], ferreiro["y"]) < 92:
            if jogador["armadura_ferro"]:
                avisar("Ferreiro: sua armadura de ferro está pronta. Boa sorte no castelo!", 3.5)
            elif jogador["ferro"] >= 12 and jogador["moedas"] >= 50:
                jogador["ferro"] -= 12
                jogador["moedas"] -= 50
                jogador["armadura_ferro"] = True
                jogador["armadura"] = True
                jogador["vida_max"] = max(jogador["vida_max"], 155)
                jogador["vida"] = jogador["vida_max"]
                criar_particulas(ferreiro["x"], ferreiro["y"], "#bde0fe", 32, 40, 170, 0.4, 0.9)
                avisar("ARMADURA DE FERRO FORJADA! Agora você pode entrar no castelo.", 6.0)
            else:
                avisar(f"Ferreiro: preciso de 12 ferros e 50 moedas. Você tem {jogador['ferro']} ferro(s) e {jogador['moedas']} moedas.", 5.0)
            return

        if distancia(jogador["x"], jogador["y"], castelo["x"], castelo["y"] + 55) < 115:
            if not jogador["armadura_ferro"]:
                avisar("Os guardas barram sua entrada! Fabrique a armadura de ferro com o ferreiro.", 4.0)
            elif chefe_castelo is not None and chefe_castelo["derrotado"]:
                avisar("O castelo foi libertado. O povo celebra sua vitória!", 3.5)
            else:
                entrar_castelo()
            return

        if abrir_bau_vila():
            return

        if chefe_vila and not chefe_vila["derrotado"] and not chefe_vila["hostil"]:
            if distancia(jogador["x"], jogador["y"], chefe_vila["x"], chefe_vila["y"]) < 82:
                dialogo_vila["aberto"] = True
                return

        if helicoptero["visivel"] and distancia(jogador["x"], jogador["y"], helicoptero["x"], helicoptero["y"]) < 85:
            criar_particulas(helicoptero["x"], helicoptero["y"], "#ffd166", 26, 50, 180, 0.4, 0.8)
            cinematica.update({"tempo": 0.0, "duracao": 7.5, "tipo": "saida"})
            estado = "cinematica_saida"
            return

        if caixa_preta["spawnada"] and not caixa_preta["encontrada"]:
            if distancia(jogador["x"], jogador["y"], caixa_preta["x"], caixa_preta["y"]) < 72:
                if rei_macaco and not rei_macaco["derrotado"]:
                    avisar("O REI MACACO protege a Caixa-Preta! Derrote-o primeiro!", 3.5)
                    return
                caixa_preta["encontrada"] = True
                criar_particulas(caixa_preta["x"], caixa_preta["y"], "#ffd859", 18)
                avisar("CAIXA-PRETA coletada! Agora pressione [R] para chamar o helicóptero!", 5.5)
                return

        if distancia(jogador["x"], jogador["y"], caverna["x"], caverna["y"]) < 105:
            entrar_caverna()
            return

        for r in recursos:
            if r["quantidade"] > 0 and distancia(jogador["x"], jogador["y"], r["x"], r["y"]) < 65:
                bonus = 5 if r["tipo"] == "moeda" else calcular_bonus_coleta(r["tipo"])
                chave = "madeira" if r["tipo"] == "arvore" else ("moedas" if r["tipo"] == "moeda" else r["tipo"])
                jogador[chave] += bonus
                r["quantidade"] -= 1
                cor_p = {"arvore": "#69c46f", "pedra": "#c5cdd0", "comida": "#ff7661", "agua": "#6be2ff", "ferro": "#a8b5c4", "moeda": "#ffd166"}[r["tipo"]]
                criar_particulas(r["x"], r["y"], cor_p, 8)
                avisar(f"Coletado +{bonus} de {chave}!", 1.5)
                return

    elif estado == "caverna":
        if portal_boss_ilha["visivel"] and distancia(jogador["x"], jogador["y"], portal_boss_ilha["x"], portal_boss_ilha["y"]) < 78:
            teleportar_para_boss_ilha()
            return

        if abrir_bau_e_estatua():
            return

        if distancia(jogador["x"], jogador["y"], 90, 390) < 85:
            entrar_caverna()
            return

    elif estado == "castelo":
        if distancia(jogador["x"], jogador["y"], 90, 325) < 95:
            estado = "ilha"
            jogador["x"], jogador["y"] = castelo["x"], castelo["y"] + 145
            avisar("Você saiu do castelo e voltou à civilização.", 3.0)
            return

    elif estado == "ilha_boss":
        if distancia(jogador["x"], jogador["y"], portal_retorno_ilha["x"], portal_retorno_ilha["y"]) < 82:
            projetis_jogador.clear()
            projetis_inimigos.clear()
            efeitos_ataque.clear()
            estado = "ilha"
            jogador["x"], jogador["y"] = caverna["x"] - 115, caverna["y"]
            avisar("Você retornou à ilha principal.", 3.0)
            return

    avisar("Nada por perto para interagir.", 1.8)


def alvos_atuais():
    if estado == "ilha":
        lista = criaturas[:] + aldeoes_hostis[:] + macacos_banana[:]
        if chefe_vila and not chefe_vila["derrotado"] and chefe_vila["hostil"]:
            lista.append(chefe_vila)
        if rei_macaco and not rei_macaco["derrotado"]:
            lista.append(rei_macaco)
        return lista
    if estado == "caverna":
        lista = lacaios_boss[:] + morcegos_caverna[:]
        if chefe and chefe["ativo"] and not chefe["derrotado"]:
            lista.append(chefe)
        return lista
    if estado == "castelo":
        lista = soldados_castelo[:]
        if chefe_castelo and not chefe_castelo["derrotado"]:
            lista.append(chefe_castelo)
        return lista
    if estado == "ilha_boss":
        lista = golems_ilha[:] + estruturas_boss[:]
        if boss_ilha and not boss_ilha["derrotado"]:
            lista.append(boss_ilha)
        return lista
    return []


def quando_chefe_morre():
    chefe["derrotado"] = True
    chefe["ativo"] = False
    lacaios_boss.clear()
    morcegos_caverna.clear()
    bau["visivel"] = True
    portal_boss_ilha["visivel"] = False
    criar_particulas(chefe["x"], chefe["y"], "#ffd859", 34, 50, 190, 0.4, 0.85)
    avisar("GUARDIÃO DERROTADO! Um baú antigo apareceu. A estátua escondida guarda um segredo...", 7.5)


def quando_boss_ilha_morre():
    global estado
    boss_ilha["derrotado"] = True
    golems_ilha.clear()
    jogador["vida_max"] = max(jogador["vida_max"], 160)
    jogador["vida"] = jogador["vida_max"]
    criar_particulas(boss_ilha["x"], boss_ilha["y"], "#ffd166", 60, 60, 240, 0.5, 1.1)
    criar_particulas(jogador["x"], jogador["y"], "#ffd166", 36, 40, 190, 0.4, 0.9)
    recompensa_boss["escolha"] = None
    estado = "escolha_recompensa_boss"
    avisar("O REI SECRETO CAIU! Escolha o destino da ilha.", 6.0)


def escolher_recompensa_boss(opcao):
    global estado
    if estado != "escolha_recompensa_boss":
        return
    if opcao == "1":
        jogador["poder_fogo"] = True
        jogador["rei_da_ilha"] = False
        recompensa_boss["escolha"] = "fogo"
        avisar("PODER DE FOGO CONQUISTADO! Pressione Q para lançar bolas de fogo.", 6.0)
    elif opcao == "2":
        jogador["rei_da_ilha"] = True
        jogador["poder_fogo"] = False
        jogador["moedas"] += 200
        recompensa_boss["escolha"] = "rei"
        avisar("VOCÊ É O NOVO REI DA ILHA! +200 moedas e a coroa real.", 6.0)
    estado = "epilogo_boss_ilha"


def lancar_bola_fogo():
    if not jogador.get("poder_fogo"):
        avisar("Você ainda não possui o poder de fogo.", 1.8)
        return
    dx, dy = jogador.get("direcao", (1, 0))
    if dx == 0 and dy == 0:
        dx = 1
    projetis_jogador.append({
        "x": jogador["x"] + dx * 22, "y": jogador["y"] + dy * 22,
        "vx": dx * 390, "vy": dy * 390, "dano": 105, "vida": 1.7,
        "cosmico": True, "cor": "#ff6b00", "borda": "#ffe066", "fogo": True
    })
    criar_particulas(jogador["x"] + dx * 20, jogador["y"] + dy * 20, "#ff7b00", 12, 25, 100, 0.2, 0.45)


def aplicar_dano_alvo(alvo, dano):
    global estado, rei_macaco, chefe_vila, boss_ilha
    if alvo.get("estrutura_boss"):
        alvo["vida"] -= dano
        criar_particulas(alvo["x"], alvo["y"], "#80ffdb", 7, 25, 110, 0.2, 0.45)
        if alvo["vida"] <= 0 and alvo in estruturas_boss:
            estruturas_boss.remove(alvo)
            criar_particulas(alvo["x"], alvo["y"], "#ffd166", 34, 45, 190, 0.35, 0.8)
            quebradas = 4 - len(estruturas_boss)
            avisar(f"OBELISCO DESTRUÍDO! {quebradas}/4 estruturas quebradas.", 2.2)
            if not estruturas_boss:
                avisar("TODAS AS ESTRUTURAS FORAM DESTRUÍDAS! Agora resolva as runas 2 → 3 → 1!", 5.0)
        return
    if estado == "castelo" and alvo is chefe_castelo and puzzle_castelo["escudo_aberto"] <= 0:
        dano *= 0.12
    if estado == "ilha_boss" and alvo is boss_ilha and boss_ilha.get("escudo", True):
        dano *= 0.06
    alvo["vida"] -= dano
    alvo["hit_flash"] = 0.14
    arma_esp = jogador.get("arma_especial")
    cor_hit = arma_esp["cor"] if arma_esp else ("#d896ff" if jogador.get("poder_cosmico") else "#ffd34e")
    criar_particulas(alvo["x"], alvo["y"], cor_hit, 8)
    if alvo["vida"] <= 0:
        if alvo is chefe_castelo and not chefe_castelo["derrotado"]:
            chefe_castelo["derrotado"] = True
            jogador["rei_da_ilha"] = True
            soldados_castelo.clear()
            jogador["moedas"] += 100
            jogador["vida_max"] = max(jogador["vida_max"], 175)
            jogador["vida"] = jogador["vida_max"]
            criar_particulas(chefe_castelo["x"], chefe_castelo["y"], "#ffd166", 48, 60, 220, 0.5, 1.0)
            cinematica.update({"tempo": 0.0, "duracao": 13.0, "tipo": "liberacao"})
            estado = "cinematica_liberacao"
            avisar("O LORDE CAIU! A vila será libertada!", 5.0)
        elif alvo is chefe and not chefe["derrotado"]:
            quando_chefe_morre()
        elif boss_ilha is not None and alvo is boss_ilha and not boss_ilha["derrotado"]:
            quando_boss_ilha_morre()
        elif chefe_vila is not None and alvo is chefe_vila and not chefe_vila["derrotado"]:
            chefe_vila["derrotado"] = True
            bau_vila["visivel"] = True
            criar_particulas(chefe_vila["x"], chefe_vila["y"], "#ffd166", 30, 50, 190, 0.4, 0.85)
            avisar("CHEFE DA VILA DERROTADO! Um BAÚ com ARMADURA + ARMA/ESPADA surgiu!", 6.5)
        elif rei_macaco is not None and alvo is rei_macaco and not rei_macaco["derrotado"]:
            rei_macaco["derrotado"] = True
            macacos_banana.clear()
            criar_particulas(rei_macaco["x"], rei_macaco["y"], "#ffd166", 30, 50, 200, 0.4, 0.85)
            avisar("REI MACACO DERROTADO! Pegue a Caixa-Preta com [E]!", 6.0)
        elif alvo in aldeoes_hostis:
            aldeoes_hostis.remove(alvo)
        elif alvo in macacos_banana:
            macacos_banana.remove(alvo)
        elif alvo in golems_ilha:
            golems_ilha.remove(alvo)
        elif alvo in morcegos_caverna:
            morcegos_caverna.remove(alvo)
        elif alvo in lacaios_boss:
            lacaios_boss.remove(alvo)
        elif alvo in criaturas:
            criaturas.remove(alvo)


def nome_arma_atual():
    if jogador.get("arma_especial"):
        return jogador["arma_especial"]["nome"]
    return classe["arma"]


def alcance_atual():
    if jogador.get("arma_especial"):
        return jogador["arma_especial"]["alcance"]
    return classe["alcance"]


def dano_atual():
    if jogador.get("arma_especial"):
        base = jogador["arma_especial"]["dano"]
    else:
        base = classe["dano"]
    mult = 1.0
    if jogador.get("poder_cosmico"):
        mult += 0.35
    if jogador.get("rei_da_ilha"):
        mult += 0.25
    return int(base * mult)


def atacar():
    if dialogo_vila["aberto"] or estado not in ("ilha", "caverna", "ilha_boss", "castelo") or jogador["ataque_cd"] > 0:
        return

    arma_esp = jogador.get("arma_especial")
    cosmico = jogador.get("poder_cosmico", False)
    jogador["ataque_cd"] = 0.28 if arma_esp else (0.34 if cosmico else 0.46)
    jogador["ataque_anim"] = 0.24
    dx, dy = jogador["direcao"]
    candidatos = alvos_atuais()
    dano = dano_atual()
    alc = alcance_atual()

    usa_projetil = (
        (arma_esp is not None and arma_esp["tipo"] == "arma_ranged")
        or (arma_esp is None and (cosmico or classe["nome"] in ("Caçador", "Coletor")))
    )

    if usa_projetil:
        alvo = None
        melhor = 99999.0
        alcance_proj = max(alc, 380)
        for c in candidatos:
            d = distancia(jogador["x"], jogador["y"], c["x"], c["y"])
            if d <= alcance_proj and d < melhor:
                melhor, alvo = d, c
        if alvo:
            ang = math.atan2(alvo["y"] - jogador["y"], alvo["x"] - jogador["x"])
            vx, vy = math.cos(ang) * 510, math.sin(ang) * 510
        else:
            vx, vy = dx * 510, dy * 510

        projetis_jogador.append({
            "x": jogador["x"] + dx * 18,
            "y": jogador["y"] + dy * 18,
            "vx": vx,
            "vy": vy,
            "dano": dano,
            "vida": 0.9,
            "cosmico": cosmico,
            "cor": arma_esp["cor"] if arma_esp else ("#d896ff" if cosmico else "#ffe27a"),
            "borda": arma_esp["borda"] if arma_esp else ("#64dfdf" if cosmico else "#9b6b23"),
        })
    else:
        cor_golpe = arma_esp["cor"] if arma_esp else ("#c77dff" if cosmico else "#fff29c")
        raio_golpe = alc * (0.68 if arma_esp else 0.55)
        efeitos_ataque.append({
            "x": jogador["x"] + dx * 34,
            "y": jogador["y"] + dy * 34,
            "raio": raio_golpe,
            "vida": 0.16,
            "vida_max": 0.16,
            "cor": cor_golpe,
            "angulo": math.atan2(dy, dx),
            "tipo": "corte",
            "vida": 0.30,
            "vida_max": 0.30,
        })
        atingiu = False
        for c in candidatos:
            if distancia(jogador["x"], jogador["y"], c["x"], c["y"]) < alc + 38:
                aplicar_dano_alvo(c, dano)
                atingiu = True
        if not atingiu:
            criar_particulas(jogador["x"] + dx * 45, jogador["y"] + dy * 45, cor_golpe, 5)


def criar_fogueira():
    if estado != "ilha":
        avisar("Fogueiras só podem ser acesas na ilha principal.", 2.0)
        return
    if jogador["madeira"] < 3:
        avisar("Você precisa de 3 madeiras para fazer uma fogueira.", 2.0)
        return
    jogador["madeira"] -= 3
    fogueiras.append({
        "x": jogador["x"] + jogador["direcao"][0] * 28,
        "y": jogador["y"] + jogador["direcao"][1] * 28,
        "fase": random.random() * math.tau,
    })
    criar_particulas(jogador["x"], jogador["y"], "#ff9d3b", 12)
    avisar("Fogueira acesa! Ilumina a noite e cura perto dela.", 2.5)


def usar_item(tipo):
    if tipo == "f":
        if jogador["comida"] > 0:
            jogador["comida"] -= 1
            jogador["fome"] = min(100.0, jogador["fome"] + 35.0)
            jogador["vida"] = min(jogador["vida_max"], jogador["vida"] + 6.0)
            avisar("Você comeu (+35 fome).", 1.5)
        else:
            avisar("Sem comida!", 1.5)
    elif tipo == "g":
        if jogador["agua"] > 0:
            jogador["agua"] -= 1
            jogador["sede"] = min(100.0, jogador["sede"] + 40.0)
            avisar("Você bebeu água (+40 sede).", 1.5)
        else:
            avisar("Sem água!", 1.5)
    elif tipo == "c":
        criar_fogueira()


def usar_radio():
    if not caixa_preta["encontrada"]:
        avisar("Você precisa encontrar a CAIXA-PRETA primeiro para chamar o helicóptero!", 3.5)
        return
    if estado != "ilha":
        avisar("Vá para a ilha principal para chamar e embarcar no helicóptero!", 3.0)
        return
    if not helicoptero["visivel"]:
        hx, hy = sortear_posicao_helicoptero()
        helicoptero["x"] = hx
        helicoptero["y"] = hy
        helicoptero["visivel"] = True
        helicoptero["pouso"] = 1.0
        criar_particulas(hx, hy, "#ffd166", 24, 50, 180, 0.4, 0.8)
        avisar("HELICÓPTERO CHAMADO! Ele surgiu em um ponto aleatório da ilha — vá até ele e aperte [E]!", 6.5)
    else:
        avisar(f"O helicóptero já está na ilha em ({int(helicoptero['x'])}, {int(helicoptero['y'])})! Vá até ele e aperte [E]!", 4.5)


def invocar_bichos_aleatorios_na_caverna():
    if len(lacaios_boss) >= 4:
        return
    qtd = random.randint(1, 2)
    for _ in range(qtd):
        if len(lacaios_boss) >= 4:
            break
        sx = random.randint(170, LARGURA - 150)
        sy = random.randint(135, ALTURA - 115)
        if distancia(sx, sy, jogador["x"], jogador["y"]) < 95:
            sx = limitar(sx + 130, 170, LARGURA - 150)
        lacaios_boss.append({
            "x": sx,
            "y": sy,
            "vida": 64,
            "vida_max": 64,
            "vel": 122.0,
            "dano": 14,
            "ataque_cd": 0.4,
            "hit_flash": 0.16,
            "fase": random.random() * math.tau,
            "lacaio": True,
        })
        efeitos_ataque.append({
            "x": sx, "y": sy, "raio": 34, "vida": 0.25, "vida_max": 0.25, "cor": "#c77dff"
        })
        criar_particulas(sx, sy, "#c77dff", 16, 35, 130, 0.3, 0.65)


def invocar_morcegos_cajado():
    if not chefe or chefe["derrotado"] or len(morcegos_caverna) >= 4:
        return
    qtd = random.randint(1, 2)
    for _ in range(qtd):
        if len(morcegos_caverna) >= 8:
            break
        ang = random.random() * math.tau
        rad = random.uniform(45, 95)
        mx = limitar(chefe["x"] + math.cos(ang) * rad, 140, LARGURA - 120)
        my = limitar(chefe["y"] + math.sin(ang) * rad, 120, ALTURA - 100)
        morcegos_caverna.append(criar_morcego_cajado(mx, my))
        efeitos_ataque.append({
            "x": mx, "y": my, "raio": 24, "vida": 0.22, "vida_max": 0.22, "cor": "#9d4edd"
        })
        criar_particulas(mx, my, "#7209b7", 12, 30, 125, 0.25, 0.55)
    avisar("O cajado do Guardião invocou MORCEGOS!", 2.2)


def invocar_macacos_banana_perto(macaco):
    if len(macacos_banana) >= 5:
        return
    qtd = random.randint(1, 2)
    for _ in range(qtd):
        if len(macacos_banana) >= 5:
            break
        ang = random.random() * math.tau
        rad = random.uniform(55, 115)
        mx = limitar(jogador["x"] + math.cos(ang) * rad, 90, MUNDO_W - 90)
        my = limitar(jogador["y"] + math.sin(ang) * rad, 90, MUNDO_H - 90)
        macacos_banana.append(criar_macaco_espada_banana(mx, my))
        efeitos_ataque.append({
            "x": mx, "y": my, "raio": 28, "vida": 0.24, "vida_max": 0.24, "cor": "#ffd166"
        })
        criar_particulas(mx, my, "#ffd166", 14, 30, 130, 0.25, 0.6)
    avisar("O Rei Macaco invocou MACACOS COM ESPADA DE BANANA perto de você!", 2.6)


def invocar_golems_pelo_boss_ilha():
    if not boss_ilha or boss_ilha["derrotado"] or len(golems_ilha) >= 3:
        return
    qtd = random.randint(2, 3)
    for _ in range(qtd):
        if len(golems_ilha) >= 8:
            break
        # Cada criatura surge em um ponto aleatório da arena, longe do jogador.
        for tentativa in range(12):
            gx = random.uniform(110, ILHA_BOSS_W - 110)
            gy = random.uniform(110, ILHA_BOSS_H - 110)
            if distancia(gx, gy, jogador["x"], jogador["y"]) > 230:
                break
        golems_ilha.append(criar_golem_pedra(gx, gy))
        efeitos_ataque.append({
            "x": gx, "y": gy, "raio": 36, "vida": 0.28, "vida_max": 0.28, "cor": "#ff1e56"
        })
        criar_particulas(gx, gy, "#adb5bd", 18, 35, 140, 0.3, 0.7)
    avisar("O Boss Final invocou GOLENS DE PEDRA!", 2.2)


def invocar_aldeoes_pelo_chefe_vila():
    if not chefe_vila or chefe_vila["derrotado"] or not chefe_vila["hostil"] or len(aldeoes_hostis) >= 12:
        return
    qtd = random.randint(2, 3)
    for _ in range(qtd):
        if len(aldeoes_hostis) >= 12:
            break
        ang = random.random() * math.tau
        rad = random.uniform(38, 85)
        ax = limitar(chefe_vila["x"] + math.cos(ang) * rad, 90, MUNDO_W - 90)
        ay = limitar(chefe_vila["y"] + math.sin(ang) * rad, 90, MUNDO_H - 90)
        aldeoes_hostis.append(criar_aldeao_hostil(ax, ay, invocado=True))
        efeitos_ataque.append({
            "x": ax, "y": ay, "raio": 28, "vida": 0.25, "vida_max": 0.25, "cor": "#ff6b6b"
        })
        criar_particulas(ax, ay, "#ff6b6b", 12, 30, 120, 0.25, 0.55)
    avisar("O Chefe da Vila invocou ALDEÕES HOSTIS para te matar!", 3.2)


def lancar_projetil_inimigo(origem, dist_alvo, tipo_proj, cor_proj, vel_p, dano_p, msg_acerto):
    if dist_alvo < 15:
        return
    ang = math.atan2(jogador["y"] - origem["y"], jogador["x"] - origem["x"])
    projetis_inimigos.append({
        "tipo": tipo_proj,
        "cor": cor_proj,
        "x": origem["x"],
        "y": origem["y"] - 8,
        "vx": math.cos(ang) * vel_p,
        "vy": math.sin(ang) * vel_p,
        "dano": dano_p,
        "vida": 2.1,
        "ang": 0.0,
        "msg": msg_acerto,
    })
    criar_particulas(origem["x"], origem["y"] - 8, cor_proj, 6, 20, 85, 0.2, 0.4)


def aplicar_dano_jogador(dano_base, origem_msg):
    if jogador["invul"] > 0:
        return
    reducao = 0.55 if jogador.get("armadura") else 1.0
    dano_recebido = max(2.0, dano_base * reducao)
    jogador["vida"] -= dano_recebido
    jogador["invul"] = 0.72
    criar_particulas(jogador["x"], jogador["y"], "#ff595e", 8)
    avisar(origem_msg, 1.2)


def atualizar_rei_secreto(dt):
    """Boss secreto de longo alcance: ataques lentos e bem sinalizados."""
    b = boss_ilha
    b["fase"] += dt * 3.2
    b["hit_flash"] = max(0.0, b["hit_flash"] - dt)
    b["vulneravel"] = max(0.0, b["vulneravel"] - dt)
    if b["vulneravel"] <= 0:
        b["escudo"] = True
    b["fase_batalha"] = 2 if b["vida"] <= b["vida_max"] * 0.55 else 1
    d = distancia(b["x"], b["y"], jogador["x"], jogador["y"])
    # O Rei percorre a arena inteira: recua se encurralado e troca de posição
    # constantemente, sem ficar preso em um único canto.
    b["movimento_cd"] -= dt
    if d < 255:
        ang = math.atan2(b["y"] - jogador["y"], b["x"] - jogador["x"])
        b["destino_x"] = limitar(b["x"] + math.cos(ang) * 360, 130, ILHA_BOSS_W - 130)
        b["destino_y"] = limitar(b["y"] + math.sin(ang) * 300, 130, ILHA_BOSS_H - 130)
        b["movimento_cd"] = 1.0
    elif b["movimento_cd"] <= 0:
        b["movimento_cd"] = random.uniform(1.8, 2.8)
        ang = random.uniform(0, math.tau)
        raio = random.uniform(240, 440)
        b["destino_x"] = limitar(jogador["x"] + math.cos(ang) * raio, 140, ILHA_BOSS_W - 140)
        b["destino_y"] = limitar(jogador["y"] + math.sin(ang) * raio * 0.72, 140, ILHA_BOSS_H - 140)
    dx_b, dy_b = b["destino_x"] - b["x"], b["destino_y"] - b["y"]
    dist_dest = math.hypot(dx_b, dy_b)
    if dist_dest > 8:
        passo = min(dist_dest, (112 if b["fase_batalha"] == 1 else 138) * dt)
        b["x"] += dx_b / dist_dest * passo
        b["y"] += dy_b / dist_dest * passo
    b["x"] = limitar(b["x"], 110, ILHA_BOSS_W - 110)
    b["y"] = limitar(b["y"], 110, ILHA_BOSS_H - 110)

    b["golem_cd"] -= dt
    if b["golem_cd"] <= 0 and len(golems_ilha) < 3:
        b["golem_cd"] = 13.0 if b["fase_batalha"] == 1 else 10.0
        invocar_golems_pelo_boss_ilha()

    # Projétil pesado: lento, com aviso longo para o jogador conseguir esquivar.
    b["disparo_cd"] -= dt
    if b["disparo_cd"] <= 0:
        b["disparo_cd"] = 4.1 if b["fase_batalha"] == 1 else 3.0
        tx, ty = jogador["x"], jogador["y"]
        b["ataque_aviso"] = {"x": tx, "y": ty, "raio": 78 if b["fase_batalha"] == 1 else 92,
                              "tempo": 1.45 if b["fase_batalha"] == 1 else 1.15,
                              "tipo": "projétil"}
    aviso = b.get("ataque_aviso")
    if aviso:
        aviso["tempo"] -= dt
        if aviso["tempo"] <= 0:
            ang = math.atan2(jogador["y"] - b["y"], jogador["x"] - b["x"])
            vel = 225 if b["fase_batalha"] == 1 else 265
            projetis_inimigos.append({"tipo": "orbe_sombrio", "cor": "#b517ff", "x": b["x"], "y": b["y"] - 15,
                "vx": math.cos(ang) * vel, "vy": math.sin(ang) * vel,
                "dano": 27 if b["fase_batalha"] == 1 else 34, "vida": 5.0, "ang": 0.0,
                "msg": "A esfera sombria do Rei da Ilha atingiu você!"})
            criar_particulas(b["x"], b["y"], "#c77dff", 22, 35, 150, 0.3, 0.7)
            b["ataque_aviso"] = None

    # Puzzle de runas permanece como a única forma de quebrar o escudo.
    if b["vulneravel"] > 0:
        b["escudo"] = False


def resolver_puzzle_rei(tecla):
    b = boss_ilha
    if estado != "ilha_boss" or not b or b["derrotado"]:
        return
    if b["vulneravel"] > 0:
        avisar("O núcleo está exposto! Ataque agora!", 1.2)
        return
    if estruturas_boss:
        avisar(f"Destrua primeiro os {len(estruturas_boss)} obeliscos da arena!", 2.0)
        return
    seq = b["puzzle_seq"]
    esperado = seq[b["puzzle_progresso"]]
    if tecla == esperado:
        b["puzzle_progresso"] += 1
        if b["puzzle_progresso"] >= len(seq):
            b["puzzle_progresso"] = 0
            b["escudo"] = False
            b["vulneravel"] = 9.0
            criar_particulas(b["x"], b["y"], "#80ffdb", 36, 45, 190, 0.35, 0.8)
            avisar("PUZZLE COMPLETO! O NÚCLEO DO REI ESTÁ VULNERÁVEL POR 9 SEGUNDOS!", 4.0)
        else:
            avisar(f"Runa correta: {b['puzzle_progresso']}/3. Continue a sequência!", 1.4)
    else:
        b["puzzle_progresso"] = 0
        aplicar_dano_jogador(8, "Runa errada! A energia do puzzle atingiu você.")
        avisar("ERRO! Sequência reiniciada: 2 → 3 → 1.", 2.0)


def mover_inimigo(c, dt, eh_chefe=False, eh_rei=False, eh_chefe_vila=False, eh_aldeao=False, eh_macaco_banana=False, eh_boss_ilha=False, eh_golem=False, eh_morcego=False):
    c["fase"] += dt * (6.2 if (eh_chefe or eh_chefe_vila or eh_boss_ilha) else (9.5 if eh_morcego else 6.6))
    c["hit_flash"] = max(0.0, c["hit_flash"] - dt)
    c["ataque_cd"] = max(0.0, c["ataque_cd"] - dt)

    d = distancia(c["x"], c["y"], jogador["x"], jogador["y"])
    raio_visao = 860 if (eh_chefe or eh_boss_ilha) else (650 if eh_rei else (560 if eh_chefe_vila else 520))

    if eh_chefe_vila and not c.get("derrotado") and c.get("hostil"):
        c["invocar_cd"] -= dt
        if c["invocar_cd"] <= 0 and d < 640:
            c["invocar_cd"] = 5.0
            invocar_aldeoes_pelo_chefe_vila()

    if eh_boss_ilha and not c.get("derrotado"):
        c["golem_cd"] -= dt
        if c["golem_cd"] <= 0 and d < 850:
            c["golem_cd"] = 2.1
            invocar_golems_pelo_boss_ilha()

    if c.get("ranged"):
        c["proj_cd"] -= dt
        if 95 < d < 520 and c["proj_cd"] <= 0:
            c["proj_cd"] = c.get("cd_proj_base", 2.1)
            msg = "Acertado por um osso de Esqueleto!" if c.get("tipo") == "esqueleto" else "Acertado por uma teia/projétil de Aranha!"
            lancar_projetil_inimigo(c, d, c.get("proj_tipo", "osso"), c.get("proj_cor", "#f8f9fa"), 295.0, c["dano"], msg)

    if 1 < d < raio_visao:
        mult_vel = 1.0
        if (eh_chefe or eh_chefe_vila or eh_boss_ilha) and c["vida"] < c["vida_max"] * 0.45:
            mult_vel = 1.32
        if eh_rei:
            c["pulo_cd"] -= dt
            if c["pulo_cd"] <= 0:
                c["pulo_cd"] = 1.85
                mult_vel = 1.75
                criar_particulas(c["x"], c["y"], "#ffd166", 14, 35, 130, 0.25, 0.5)
            c["banana_cd"] -= dt
            if c["banana_cd"] <= 0:
                c["banana_cd"] = 1.4
                lancar_projetil_inimigo(c, d, "banana", "#ffd60a", 345.0, c["dano"], "Acertado por uma BANANA do Rei Macaco!")
            c["macaco_cd"] -= dt
            if c["macaco_cd"] <= 0 and d < 620:
                c["macaco_cd"] = 3.8
                invocar_macacos_banana_perto(c)

        if c.get("ranged") and d < 135:
            c["x"] -= (jogador["x"] - c["x"]) / d * c["vel"] * 0.55 * dt
            c["y"] -= (jogador["y"] - c["y"]) / d * c["vel"] * 0.55 * dt
        else:
            c["x"] += (jogador["x"] - c["x"]) / d * c["vel"] * mult_vel * dt
            c["y"] += (jogador["y"] - c["y"]) / d * c["vel"] * mult_vel * dt

    if eh_rei and caixa_preta["spawnada"] and not caixa_preta["encontrada"]:
        if distancia(c["x"], c["y"], caixa_preta["x"], caixa_preta["y"]) > 290:
            ang = math.atan2(caixa_preta["y"] - c["y"], caixa_preta["x"] - c["x"])
            c["x"] += math.cos(ang) * c["vel"] * 0.9 * dt
            c["y"] += math.sin(ang) * c["vel"] * 0.9 * dt

    raio_ataque = 82 if (eh_chefe or eh_boss_ilha) else (76 if eh_rei else (64 if eh_chefe_vila else (52 if eh_golem else 44)))
    if d < raio_ataque and c["ataque_cd"] <= 0:
        c["ataque_cd"] = 0.85 if (eh_chefe or eh_boss_ilha) else (0.9 if eh_rei else (0.95 if eh_chefe_vila else 1.2))
        if eh_chefe:
            msg = "O Guardião da Caverna golpeou com força brutal!"
        elif eh_boss_ilha:
            msg = "O BOSS FINAL assustador dilacerou você!"
        elif eh_morcego:
            msg = "Um morcego do cajado mordeu você!"
        elif eh_golem:
            msg = "Um Golem de Pedra atingiu você!"
        elif eh_rei:
            msg = "O REI MACACO rápido golpeou você!"
        elif eh_macaco_banana:
            msg = "Um macaco com ESPADA DE BANANA atacou você!"
        elif eh_chefe_vila:
            msg = "O CHEFE DA VILA golpeou você com força!"
        elif eh_aldeao:
            msg = "Um aldeão hostil atacou você!"
        else:
            tipo_m = c.get("tipo", "bicho")
            msg = f"Um {tipo_m} atacou você!"
        aplicar_dano_jogador(c["dano"], msg)


def atualizar(dt):
    global estado, tempo_global, tempo_dia, dia_atual, spawn_noturno_cd, era_noite_anterior
    tempo_global += dt

    if estado not in ("ilha", "caverna", "ilha_boss", "castelo"):
        return

    if dialogo_vila["aberto"]:
        return

    tempo_dia += dt
    novo_dia = int(tempo_dia // DURACAO_DIA_JOGO) + 1
    if novo_dia > dia_atual:
        dia_atual = novo_dia
        if dia_atual >= 10 and not caixa_preta["spawnada"]:
            spawnar_caixa_e_rei_macaco()
        elif dia_atual < 10:
            avisar(f"Dia {dia_atual} começou! (Caixa-Preta + Rei Macaco no Dia 10)", 2.6)
        elif not caixa_preta["encontrada"]:
            avisar(f"Dia {dia_atual} — Derrote o Rei Macaco e pegue a Caixa-Preta!", 2.6)

    nome_fase, escuridao = fase_do_dia()
    eh_noite = (nome_fase == "Noite") or (escuridao >= 0.75)
    if estado == "ilha":
        if eh_noite and not era_noite_anterior:
            spawnar_monstros_noite(quantidade=4, burst=True)
            spawn_noturno_cd = 4.5
        elif eh_noite:
            spawn_noturno_cd -= dt
            if spawn_noturno_cd <= 0:
                spawn_noturno_cd = 4.5
                spawnar_monstros_noite(quantidade=2, burst=False)
    era_noite_anterior = eh_noite

    jogador["ataque_cd"] = max(0.0, jogador["ataque_cd"] - dt)
    jogador["ataque_anim"] = max(0.0, jogador["ataque_anim"] - dt)
    jogador["invul"] = max(0.0, jogador["invul"] - dt)
    jogador["fome"] = max(0.0, jogador["fome"] - 0.16 * dt)
    jogador["sede"] = max(0.0, jogador["sede"] - 0.23 * dt)

    if jogador["fome"] <= 0 or jogador["sede"] <= 0:
        jogador["vida"] -= 5.0 * dt

    if helicoptero["visivel"]:
        helicoptero["rotor"] += dt * 28.0
        helicoptero["pouso"] = max(0.0, helicoptero["pouso"] - dt * 0.6)

    if estado == "ilha":
        for fog in fogueiras:
            fog["fase"] += dt * 8.0
            if distancia(jogador["x"], jogador["y"], fog["x"], fog["y"]) < 85:
                jogador["vida"] = min(jogador["vida_max"], jogador["vida"] + 6.5 * dt)
            if random.random() < 0.25:
                criar_particulas(fog["x"], fog["y"] - 4, random.choice(["#ff9e00", "#ff5400", "#ffd166"]), 1, 15, 45, 0.2, 0.45)

    dx = (("d" in teclas or "Right" in teclas) - ("a" in teclas or "Left" in teclas))
    dy = (("s" in teclas or "Down" in teclas) - ("w" in teclas or "Up" in teclas))
    vel_jogador = classe["vel"] * (1.14 if jogador.get("poder_cosmico") else 1.0) * (1.08 if jogador.get("rei_da_ilha") else 1.0)

    if dx or dy:
        norma = math.hypot(dx, dy)
        dx, dy = dx / norma, dy / norma
        jogador["direcao"] = (dx, dy)
        if estado == "ilha":
            jogador["x"] = limitar(jogador["x"] + dx * vel_jogador * dt, 28, MUNDO_W - 28)
            jogador["y"] = limitar(jogador["y"] + dy * vel_jogador * dt, 28, MUNDO_H - 28)
        elif estado == "castelo":
            jogador["x"] = limitar(jogador["x"] + dx * vel_jogador * dt, 65, LARGURA - 65)
            jogador["y"] = limitar(jogador["y"] + dy * vel_jogador * dt, 115, ALTURA - 65)
        elif estado == "ilha_boss":
            jogador["x"] = limitar(jogador["x"] + dx * vel_jogador * dt, 45, ILHA_BOSS_W - 45)
            jogador["y"] = limitar(jogador["y"] + dy * vel_jogador * dt, 45, ILHA_BOSS_H - 45)
        else:
            jogador["x"] = limitar(jogador["x"] + dx * vel_jogador * dt, 70, LARGURA - 70)
            jogador["y"] = limitar(jogador["y"] + dy * vel_jogador * dt, 95, ALTURA - 70)
        jogador["anim"] += dt * 13.0
    else:
        jogador["anim"] = 0.0

    if estado == "ilha":
        for c in criaturas:
            mover_inimigo(c, dt, eh_chefe=False)
        for al in aldeoes_hostis[:]:
            mover_inimigo(al, dt, eh_aldeao=True)
        for mb in macacos_banana[:]:
            mover_inimigo(mb, dt, eh_macaco_banana=True)
        if chefe_vila and not chefe_vila["derrotado"] and chefe_vila["hostil"]:
            mover_inimigo(chefe_vila, dt, eh_chefe_vila=True)
        if rei_macaco and not rei_macaco["derrotado"]:
            mover_inimigo(rei_macaco, dt, eh_rei=True)
    elif estado == "castelo":
        if puzzle_castelo["escudo_aberto"] > 0:
            puzzle_castelo["escudo_aberto"] = max(0.0, puzzle_castelo["escudo_aberto"] - dt)
            if puzzle_castelo["escudo_aberto"] == 0:
                avisar("O escudo mágico do Lorde se recompôs! Resolva as runas novamente.", 3.0)
        if chefe_castelo and not chefe_castelo["derrotado"]:
            chefe_castelo["invocar_cd"] -= dt
            if chefe_castelo["invocar_cd"] <= 0:
                chefe_castelo["invocar_cd"] = 7.5
                invocar_soldados_castelo()
            mover_inimigo(chefe_castelo, dt, eh_chefe=True)
        for soldado in soldados_castelo[:]:
            mover_inimigo(soldado, dt, eh_aldeao=True)
    elif estado == "ilha_boss":
        portal_retorno_ilha["pulso"] += dt * 4.5
        if boss_ilha and not boss_ilha["derrotado"]:
            atualizar_rei_secreto(dt)
        for gl in golems_ilha[:]:
            mover_inimigo(gl, dt, eh_golem=True)
    else:
        estatua_cosmica["pulso"] += dt * 4.0
        portal_boss_ilha["pulso"] += dt * 4.5
        if chefe and chefe["ativo"] and not chefe["derrotado"]:
            mover_inimigo(chefe, dt, eh_chefe=True)
            chefe["invocar_cd"] -= dt
            if chefe["invocar_cd"] <= 0:
                chefe["invocar_cd"] = 4.8
                invocar_bichos_aleatorios_na_caverna()
            chefe["cajado_cd"] -= dt
            if chefe["cajado_cd"] <= 0:
                chefe["cajado_cd"] = 5.2
                invocar_morcegos_cajado()
        for lac in lacaios_boss[:]:
            mover_inimigo(lac, dt, eh_chefe=False)
        for mc in morcegos_caverna[:]:
            mover_inimigo(mc, dt, eh_morcego=True)
        if estatua_cosmica["ativa"] and random.random() < 0.35:
            criar_particulas(
                estatua_cosmica["x"] + random.uniform(-16, 16),
                estatua_cosmica["y"] - 20 + random.uniform(-18, 12),
                random.choice(["#c77dff", "#64dfdf", "#ffd166"]),
                1, 15, 55, 0.25, 0.55
            )

    candidatos = alvos_atuais()
    for p in projetis_jogador[:]:
        p["x"] += p["vx"] * dt
        p["y"] += p["vy"] * dt
        p["vida"] -= dt
        acertou = False
        for c in candidatos:
            if c is chefe or c is chefe_castelo or (boss_ilha is not None and c is boss_ilha):
                raio_alvo = 58
            elif rei_macaco is not None and c is rei_macaco:
                raio_alvo = 62
            elif chefe_vila is not None and c is chefe_vila:
                raio_alvo = 46
            else:
                raio_alvo = 30
            if distancia(p["x"], p["y"], c["x"], c["y"]) < raio_alvo:
                aplicar_dano_alvo(c, p["dano"])
                acertou = True
                break
        if acertou or p["vida"] <= 0:
            projetis_jogador.remove(p)

    for pi in projetis_inimigos[:]:
        pi["x"] += pi["vx"] * dt
        pi["y"] += pi["vy"] * dt
        pi["ang"] += dt * 11.0
        pi["vida"] -= dt
        if distancia(pi["x"], pi["y"], jogador["x"], jogador["y"]) < 28:
            aplicar_dano_jogador(pi["dano"], pi.get("msg", "Você foi atingido à distância!"))
            criar_particulas(pi["x"], pi["y"], pi.get("cor", "#ffd166"), 10, 30, 120, 0.2, 0.5)
            projetis_inimigos.remove(pi)
            continue
        if pi["vida"] <= 0:
            projetis_inimigos.remove(pi)

    particulas_vivas = []
    for part in particulas:
        part["x"] += part["vx"] * dt
        part["y"] += part["vy"] * dt
        part["vx"] *= 0.94
        part["vy"] *= 0.94
        part["vida"] -= dt
        if part["vida"] > 0:
            particulas_vivas.append(part)
    particulas[:] = particulas_vivas

    efeitos_vivos = []
    for ef in efeitos_ataque:
        ef["vida"] -= dt
        if ef["vida"] > 0:
            efeitos_vivos.append(ef)
    efeitos_ataque[:] = efeitos_vivos

    if jogador["vida"] <= 0:
        jogador["vida"] = 0
        estado = "derrota"


def tela_posicao(x, y):
    return x - camera_x, y - camera_y


def desenhar_barra(x, y, largura, valor, maximo, cor):
    canvas.create_rectangle(x, y, x + largura, y + 8, fill="#2e231e", outline="")
    frac = max(0.0, min(1.0, valor / max(1.0, maximo)))
    canvas.create_rectangle(x, y, x + largura * frac, y + 8, fill=cor, outline="")


def desenhar_hotbar_enorme_boss_ilha():
    if estado != "ilha_boss" or not boss_ilha or boss_ilha["derrotado"]:
        return
    bx0, by0, bw, bh = 160, 16, 680, 36
    canvas.create_rectangle(bx0 - 4, by0 - 4, bx0 + bw + 4, by0 + bh + 4,
                            fill="#14080e", outline="#ffd166", width=3)
    frac = max(0.0, min(1.0, boss_ilha["vida"] / max(1.0, boss_ilha["vida_max"])))
    canvas.create_rectangle(bx0, by0, bx0 + bw * frac, by0 + bh, fill="#d90429", outline="")
    canvas.create_text(
        bx0 + bw / 2,
        by0 + bh / 2,
        text=f"REI DA ILHA — BOSS SECRETO  •  {int(max(0, boss_ilha['vida']))} / {boss_ilha['vida_max']}",
        fill="#fff3b0",
        font=("Arial", 13, "bold"),
    )


def desenhar_projetil_inimigo(pi):
    x, y = tela_posicao(pi["x"], pi["y"])
    if not (-50 < x < LARGURA + 50 and -50 < y < ALTURA + 50):
        return
    tipo_p = pi.get("tipo")
    if tipo_p == "banana":
        canvas.create_oval(x - 12, y + 12, x + 12, y + 19, fill="#293a1e", outline="")
        rot = math.cos(pi["ang"]) * 5
        canvas.create_oval(x - 14, y - 9 + rot * 0.4, x + 14, y + 9 - rot * 0.4,
                           fill="#ffd60a", outline="#8c5a00", width=2)
        canvas.create_arc(x - 13, y - 11 + rot * 0.4, x + 13, y + 8 - rot * 0.4,
                          start=15, extent=150, style="arc", outline="#fff3b0", width=2)
    elif tipo_p == "osso":
        dx = math.cos(pi["ang"]) * 10
        dy = math.sin(pi["ang"]) * 10
        canvas.create_line(x - dx, y - dy, x + dx, y + dy, fill="#f8f9fa", width=5)
        canvas.create_oval(x + dx - 4, y + dy - 4, x + dx + 4, y + dy + 4, fill="#e9ecef", outline="#adb5bd")
    else:
        canvas.create_oval(x - 7, y - 7, x + 7, y + 7, fill=pi.get("cor", "#d8f3dc"), outline="#52b788", width=2)


def desenhar_helicoptero():
    if not helicoptero["visivel"] or estado != "ilha":
        return
    x, y = tela_posicao(helicoptero["x"], helicoptero["y"])
    if not (-140 < x < LARGURA + 140 and -140 < y < ALTURA + 140):
        return
    elev = helicoptero["pouso"] * 65.0
    hy = y - elev

    canvas.create_oval(x - 56, y + 14, x + 56, y + 36, fill="#1d2b22", outline="#ffd166", width=2)
    canvas.create_text(x, y + 46, text="HELICÓPTERO [E]", fill="#ffe66d", font=("Arial", 10, "bold"))

    canvas.create_line(x - 32, hy + 24, x + 28, hy + 24, fill="#343a40", width=4)
    canvas.create_line(x - 18, hy + 12, x - 22, hy + 24, fill="#343a40", width=3)
    canvas.create_line(x + 14, hy + 12, x + 18, hy + 24, fill="#343a40", width=3)

    canvas.create_polygon(x + 24, hy - 2, x + 68, hy - 12, x + 68, hy - 2, x + 24, hy + 6,
                          fill="#d62828", outline="#6a040f", width=2)
    canvas.create_line(x + 68, hy - 16, x + 68, hy + 4, fill="#e9ecef", width=3)

    canvas.create_oval(x - 38, hy - 20, x + 30, hy + 16, fill="#e63946", outline="#6a040f", width=3)
    canvas.create_arc(x - 34, hy - 16, x - 4, hy + 10, start=90, extent=130,
                      fill="#90e0ef", outline="#0077b6", width=2)

    larg_rotor = abs(math.cos(helicoptero["rotor"])) * 54 + 8
    canvas.create_line(x - larg_rotor, hy - 25, x + larg_rotor, hy - 25, fill="#f8f9fa", width=4)
    canvas.create_oval(x - 5, hy - 28, x + 5, hy - 22, fill="#ffd166", outline="")


def desenhar_vila():
    vx, vy = tela_posicao(vila["x"], vila["y"])
    r = vila["raio"]
    if not (-r - 120 < vx < LARGURA + r + 120 and -r - 120 < vy < ALTURA + r + 120):
        return

    canvas.create_oval(vx - r, vy - r * 0.75, vx + r, vy + r * 0.75,
                       fill="#c7a26b", outline="#8c6838", width=3)
    canvas.create_text(vx, vy - r * 0.75 - 16, text="VILA", fill="#ffe066", font=("Arial", 11, "bold"))

    cabanas = [
        (vx - 220, vy - 95), (vx - 85, vy - 145), (vx + 80, vy - 145),
        (vx + 225, vy - 80), (vx - 225, vy + 95), (vx - 75, vy + 150),
        (vx + 85, vy + 150), (vx + 225, vy + 95), (vx + 10, vy + 5),
    ]
    for cx, cy in cabanas:
        canvas.create_oval(cx - 32, cy + 16, cx + 32, cy + 26, fill="#6e512b", outline="")
        canvas.create_rectangle(cx - 26, cy - 8, cx + 26, cy + 20, fill="#9c6635", outline="#4a2c11", width=2)
        canvas.create_polygon(cx - 32, cy - 8, cx, cy - 32, cx + 32, cy - 8,
                              fill="#b54838", outline="#5e1f16", width=2)
        canvas.create_rectangle(cx - 6, cy + 4, cx + 6, cy + 20, fill="#3d2410", outline="")
        canvas.create_rectangle(cx - 20, cy - 3, cx - 8, cy + 7, fill="#83c5be", outline="#4a2c11", width=1)
        canvas.create_line(cx - 20, cy + 2, cx - 8, cy + 2, fill="#4a2c11", width=1)

    # Praça central, poço e bandeiras da cidade.
    canvas.create_oval(vx - 48, vy - 35, vx + 48, vy + 35, fill="#ad8b58", outline="#70502f", width=3)
    canvas.create_oval(vx - 25, vy - 18, vx + 25, vy + 18, fill="#4b9eb5", outline="#e8d6a5", width=3)
    canvas.create_line(vx - 28, vy - 35, vx - 28, vy - 62, fill="#67452a", width=4)
    canvas.create_line(vx + 28, vy - 35, vx + 28, vy - 62, fill="#67452a", width=4)
    canvas.create_polygon(vx - 28, vy - 60, vx - 3, vy - 54, vx - 28, vy - 45, fill="#d94f59", outline="#7b2930")
    canvas.create_polygon(vx + 28, vy - 60, vx + 53, vy - 54, vx + 28, vy - 45, fill="#e9c46a", outline="#7b5c22")

    # Barracas do mercado e postes de iluminação da praça.
    for sx, sy, cor in [(-90, 25, "#d96c4f"), (95, 35, "#e9b949")]:
        canvas.create_rectangle(vx + sx - 25, vy + sy, vx + sx + 25, vy + sy + 22,
                                fill="#8a5a35", outline="#4a2c11", width=2)
        canvas.create_polygon(vx + sx - 31, vy + sy, vx + sx, vy + sy - 20,
                              vx + sx + 31, vy + sy, fill=cor, outline="#5e3428", width=2)
    for lx0, ly0 in [(-300, -5), (300, -5), (-300, 170), (300, 170)]:
        canvas.create_rectangle(vx + lx0 - 3, vy + ly0 - 24, vx + lx0 + 3, vy + ly0 + 18,
                                fill="#5b4632", outline="#30251b")
        canvas.create_oval(vx + lx0 - 9, vy + ly0 - 33, vx + lx0 + 9, vy + ly0 - 17,
                           fill="#ffe08a", outline="#a56c2c", width=2)
    # Moradores passeando pela praça (personagens decorativos).
    for i, (ox, oy, tunica_npc) in enumerate([(-55, -80, "#457b9d"), (65, -72, "#b56576"),
                                              (-170, 120, "#6a994e"), (170, 120, "#9c6644")]):
        nx, ny = vx + ox, vy + oy + math.sin(tempo_global * 2 + i) * 2
        canvas.create_oval(nx - 9, ny + 9, nx + 9, ny + 14, fill="#57432d", outline="")
        canvas.create_rectangle(nx - 7, ny - 5, nx + 7, ny + 10, fill=tunica_npc, outline="#332a27")
        canvas.create_oval(nx - 7, ny - 18, nx + 7, ny - 4, fill="#d6a77a", outline="#694b35", width=1)
        canvas.create_rectangle(nx - 8, ny - 20, nx + 8, ny - 16, fill="#5a3825", outline="")


def desenhar_ferreiro():
    x, y = tela_posicao(ferreiro["x"], ferreiro["y"])
    if not (-80 < x < LARGURA + 80 and -80 < y < ALTURA + 80):
        return
    # Forja, bigorna e chaminé com fumaça pixelada.
    canvas.create_oval(x - 42, y + 15, x + 42, y + 27, fill="#3a2b20", outline="")
    canvas.create_rectangle(x - 34, y - 22, x + 34, y + 18, fill="#66504a", outline="#2d2523", width=3)
    canvas.create_rectangle(x - 25, y - 13, x + 25, y + 10, fill="#2b2424", outline="#a44a32", width=2)
    canvas.create_polygon(x - 20, y + 8, x - 9, y - 15, x + 2, y + 8, fill="#ff7b00", outline="#ffd166", width=2)
    canvas.create_rectangle(x + 18, y - 48, x + 31, y - 20, fill="#51413a", outline="#29211d", width=2)
    canvas.create_rectangle(x - 48, y + 5, x - 20, y + 13, fill="#9da8b2", outline="#303942", width=2)
    canvas.create_rectangle(x - 40, y - 1, x - 28, y + 8, fill="#d9e2ec", outline="#53616d", width=1)
    canvas.create_oval(x - 10, y - 46, x + 10, y - 26, fill="#d6a77a", outline="#684b35", width=2)
    canvas.create_rectangle(x - 13, y - 25, x + 13, y + 6, fill="#4b5965", outline="#25313b", width=2)
    canvas.create_rectangle(x - 17, y - 50, x + 17, y - 42, fill="#343a40", outline="#16191c", width=2)
    canvas.create_text(x, y - 66, text="FERREIRO [E]", fill="#ffe08a", font=("Arial", 10, "bold"))
    canvas.create_text(x, y + 38, text="12 FERRO + 50 MOEDAS", fill="#dce6f0", font=("Arial", 8, "bold"))


def desenhar_castelo_externo():
    x, y = tela_posicao(castelo["x"], castelo["y"])
    if not (-180 < x < LARGURA + 180 and -160 < y < ALTURA + 180):
        return
    # Silhueta monumental, torres, ameias e ponte de entrada.
    canvas.create_oval(x - 120, y + 55, x + 120, y + 78, fill="#5b4938", outline="")
    canvas.create_rectangle(x - 95, y - 18, x + 95, y + 62, fill="#8b929b", outline="#343a40", width=4)
    canvas.create_polygon(x - 115, y - 18, x - 65, y - 72, x - 15, y - 18, fill="#59636f", outline="#252a31", width=3)
    canvas.create_polygon(x + 15, y - 18, x + 65, y - 72, x + 115, y - 18, fill="#59636f", outline="#252a31", width=3)
    for tx in (x - 92, x + 62):
        canvas.create_rectangle(tx, y - 92, tx + 30, y + 20, fill="#9da6af", outline="#343a40", width=3)
        canvas.create_polygon(tx - 6, y - 92, tx + 15, y - 126, tx + 36, y - 92, fill="#7b2638", outline="#343a40", width=3)
        for j in range(3):
            canvas.create_rectangle(tx + 4 + j * 9, y - 84, tx + 9 + j * 9, y - 72, fill="#d9e2ec", outline="")
    canvas.create_rectangle(x - 25, y + 15, x + 25, y + 63, fill="#342b2c", outline="#d8c18a", width=3)
    canvas.create_rectangle(x - 12, y + 28, x + 12, y + 62, fill="#17191e", outline="")
    canvas.create_text(x, y - 143, text="CASTELO DA CIVILIZAÇÃO", fill="#fff0bd", font=("Arial", 11, "bold"))
    canvas.create_text(x, y + 91, text="ENTRADA [E]", fill="#ffe08a", font=("Arial", 10, "bold"))


def desenhar_bau_vila():
    if not bau_vila["visivel"] or estado != "ilha":
        return
    x, y = tela_posicao(bau_vila["x"], bau_vila["y"])
    if not (-70 < x < LARGURA + 70 and -70 < y < ALTURA + 70):
        return
    canvas.create_oval(x - 26, y + 10, x + 26, y + 21, fill="#3d2b16", outline="")
    if not bau_vila["aberto"]:
        canvas.create_rectangle(x - 22, y - 13, x + 22, y + 14, fill="#b5651d", outline="#ffd166", width=3)
        canvas.create_rectangle(x - 22, y - 22, x + 22, y - 9, fill="#d4882a", outline="#ffd166", width=2)
        canvas.create_rectangle(x - 5, y - 11, x + 5, y - 2, fill="#ffd166", outline="#6e4700", width=2)
        canvas.create_text(x, y - 38, text="BAÚ REAL DA VILA [E]", fill="#ffd166", font=("Arial", 10, "bold"))
    else:
        canvas.create_rectangle(x - 22, y - 6, x + 22, y + 14, fill="#7d461a", outline="#4a280d", width=3)
        canvas.create_text(x, y - 34, text="RECOMPENSA COLETADA", fill="#90e0ef", font=("Arial", 9, "bold"))


def desenhar_portal_boss_ilha():
    if not portal_boss_ilha["visivel"] or estado != "caverna":
        return
    x, y = portal_boss_ilha["x"], portal_boss_ilha["y"]
    p = math.sin(portal_boss_ilha["pulso"]) * 5
    canvas.create_oval(x - 36 - p, y - 48 - p, x + 36 + p, y + 48 + p,
                       fill="#1d3557", outline="#4cc9f0", width=4)
    canvas.create_oval(x - 20, y - 30, x + 20, y + 30,
                       fill="#4895ef", outline="#ffd166", width=2)
    canvas.create_text(x, y - 64, text="PORTAL: ILHA DO BOSS [E]", fill="#90e0ef", font=("Arial", 10, "bold"))


def desenhar_portal_retorno_ilha():
    x, y = tela_posicao(portal_retorno_ilha["x"], portal_retorno_ilha["y"])
    p = math.sin(portal_retorno_ilha["pulso"]) * 4
    canvas.create_oval(x - 34 - p, y - 44 - p, x + 34 + p, y + 44 + p,
                       fill="#1b4332", outline="#52b788", width=3)
    canvas.create_text(x, y - 58, text="VOLTAR À ILHA [E]", fill="#95d5b2", font=("Arial", 9, "bold"))


def desenhar_jogador():
    """Personagem em pixel-art: blocos alinhados à grade e animação de ataque."""
    x, y = tela_posicao(jogador["x"], jogador["y"])
    dx, dy = jogador["direcao"]
    andando = bool(jogador.get("anim", 0))
    quadro = int(jogador.get("anim", 0) * 8) % 2 if andando else 0
    pulo = 0
    x += dx * (8 if jogador["ataque_anim"] > 0 else 0)

    # Tudo é desenhado em blocos de 4 pixels para um visual retrô consistente.
    def bloco(px, py, w, h, cor, borda=""):
        px = round(px / 4) * 4
        py = round(py / 4) * 4
        w = max(4, round(w / 4) * 4)
        h = max(4, round(h / 4) * 4)
        canvas.create_rectangle(px, py, px + w, py + h, fill=cor,
                                outline=borda or cor, width=1 if borda else 0)

    # Sombra em pixels.
    bloco(x - 16, y + 16, 32, 8, "#35502c")
    if jogador.get("poder_cosmico"):
        aura = 28 + int(math.sin(tempo_global * 7) * 4)
        canvas.create_rectangle(x-aura, y-aura, x+aura, y+aura,
                                outline="#c77dff", width=2, dash=(3, 3))

    # Pernas e botas alternam entre dois quadros ao caminhar.
    desloca = 4 if quadro else 0
    bloco(x - 12 - desloca, y + 4, 8, 16, "#315c3a", "#24432c")
    bloco(x + 4 + desloca, y + 4, 8, 16, "#315c3a", "#24432c")
    bloco(x - 12 - desloca, y + 16, 8, 8, "#59402b", "#30251b")
    bloco(x + 4 + desloca, y + 16, 8, 8, "#59402b", "#30251b")

    # Túnica, cinto e braços.
    tunica = "#b7c8d6" if jogador.get("armadura_ferro") else ("#397fa0" if jogador.get("armadura") else "#398447")
    bloco(x - 16, y - 12, 32, 20, tunica, "#173f28")
    bloco(x - 16, y - 4, 32, 4, "#b78a45", "#76552c")
    bloco(x - 20, y - 8, 8, 12, "#e7b98b", "#805b3d")
    bloco(x + 12, y - 8, 8, 12, "#e7b98b", "#805b3d")

    # Cabeça, cabelo e gorro verde.
    bloco(x - 12, y - 32, 24, 20, "#e9b98c", "#754d32")
    bloco(x - 12, y - 36, 24, 4, "#9b6236")
    bloco(x - 8, y - 24, 4, 4, "#263b2d")
    bloco(x + 4, y - 24, 4, 4, "#263b2d")
    bloco(x - 16, y - 40, 32, 8, "#347c3e", "#1f512b")
    bloco(x - 8, y - 48, 24, 8, "#4b9b48", "#245b30")
    if jogador.get("armadura_ferro"):
        bloco(x - 16, y - 14, 8, 12, "#dce6f0", "#596773")
        bloco(x + 8, y - 14, 8, 12, "#dce6f0", "#596773")
        bloco(x - 16, y - 42, 32, 12, "#aebdca", "#394956")
        bloco(x - 12, y - 38, 24, 4, "#e8f1f8")
        bloco(x - 8, y - 34, 4, 4, "#263b2d")
        bloco(x + 4, y - 34, 4, 4, "#263b2d")
    if jogador.get("rei_da_ilha"):
        bloco(x - 8, y - 52, 4, 8, "#ffd166")
        bloco(x, y - 56, 4, 12, "#ffd166")
        bloco(x + 8, y - 52, 4, 8, "#ffd166")

    # Arma e golpe: lâmina pixelada com arco grande e muito contrastado.
    arma_esp = jogador.get("arma_especial")
    cor_arma = arma_esp["cor"] if arma_esp else ("#e0aaff" if jogador.get("poder_cosmico") else "#f5f7ff")
    if jogador["ataque_anim"] > 0:
        progresso = 1.0 - jogador["ataque_anim"] / 0.24
        ang = math.atan2(dy, dx)
        alcance = 43 + int(math.sin(progresso * math.pi) * 25)
        lado = 1 if progresso < 0.5 else -1
        # A lâmina acompanha a direção e ganha uma ponta bem marcada.
        base_x, base_y = x + dx * 13, y - 5 + dy * 13
        ponta_x, ponta_y = x + dx * alcance, y - 5 + dy * alcance
        perp_x, perp_y = -dy, dx
        canvas.create_line(base_x, base_y, ponta_x, ponta_y,
                           fill="#fff8d6", width=9, capstyle=tk.ROUND)
        canvas.create_line(base_x, base_y, ponta_x, ponta_y,
                           fill=cor_arma, width=5, capstyle=tk.ROUND)
        canvas.create_polygon(
            ponta_x + perp_x * 5, ponta_y + perp_y * 5,
            ponta_x + dx * 12, ponta_y + dy * 12,
            ponta_x - perp_x * 5, ponta_y - perp_y * 5,
            fill="#ffffff", outline=cor_arma, width=2)
        # Dois arcos grossos criam o efeito de corte, com direção perceptível.
        inicio = -math.degrees(ang) - (78 if lado > 0 else 28)
        canvas.create_arc(x-58, y-58, x+58, y+58, start=int(inicio), extent=112,
                          style=tk.ARC, outline="#fff9c4", width=10)
        canvas.create_arc(x-49, y-49, x+49, y+49, start=int(inicio+5), extent=102,
                          style=tk.ARC, outline=cor_arma, width=5)
        # Faíscas quadradas no fim do movimento.
        for k in range(7):
            t = 0.35 + k * 0.095
            fx = x + dx * alcance * t + perp_x * math.sin(progresso*9+k) * 13
            fy = y - 5 + dy * alcance * t + perp_y * math.sin(progresso*9+k) * 13
            tam = 3 if k % 2 else 5
            canvas.create_rectangle(fx-tam, fy-tam, fx+tam, fy+tam,
                                    fill="#fff4a3" if k % 2 else cor_arma, outline="")
        # Flash no instante de impacto.
        if 0.30 < progresso < 0.72:
            canvas.create_oval(ponta_x-10, ponta_y-10, ponta_x+10, ponta_y+10,
                               fill="#fffde0", outline="#ffd166", width=2)
    else:
        bloco(x + dx * 16 - 2, y - 4 + dy * 12 - 2, 8, 8, "#e7b98b")
        # Arma visível mesmo parado, em posição coerente com a direção.
        ax, ay = x + dx * 25, y + dy * 19
        canvas.create_line(ax, ay, ax + dx*18 - dy*5, ay + dy*18 + dx*5,
                           fill="#d6b36a", width=5)
        canvas.create_line(ax, ay, ax + dx*18 - dy*5, ay + dy*18 + dx*5,
                           fill=cor_arma, width=2)

    if jogador.get("rei_da_ilha"):
        canvas.create_text(x, y - 64, text="REI DA ILHA", fill="#ffd166", font=("Arial", 9, "bold"))
    if jogador["invul"] > 0 and int(time.perf_counter() * 16) % 2 == 0:
        canvas.create_rectangle(x - 24, y - 56, x + 24, y + 28,
                                outline="#fff36a", width=2, dash=(2, 2))


def desenhar_morcego(mc):
    x, y = tela_posicao(mc["x"], mc["y"])
    if not (-60 < x < LARGURA + 60 and -60 < y < ALTURA + 60):
        return
    asa = math.sin(mc["fase"] * 1.8) * 10
    cor = "#ffb3c6" if mc["hit_flash"] > 0 else "#3c096c"
    canvas.create_polygon(x - 4, y, x - 18, y - 8 + asa, x - 12, y + 6,
                          fill=cor, outline="#e0aaff", width=2)
    canvas.create_polygon(x + 4, y, x + 18, y - 8 - asa, x + 12, y + 6,
                          fill=cor, outline="#e0aaff", width=2)
    canvas.create_oval(x - 7, y - 6, x + 7, y + 6, fill="#240046", outline="#c77dff", width=2)
    canvas.create_oval(x - 4, y - 3, x - 1, y, fill="#ff2a55", outline="")
    canvas.create_oval(x + 1, y - 3, x + 4, y, fill="#ff2a55", outline="")
    desenhar_barra(x - 14, y - 18, 28, mc["vida"], mc["vida_max"], "#c77dff")


def desenhar_criatura(c, eh_lacaio=False):
    x, y = tela_posicao(c["x"], c["y"])
    if not (-60 < x < LARGURA + 60 and -60 < y < ALTURA + 60):
        return
    bounce = math.sin(c["fase"]) * 3.5
    tipo = c.get("tipo", "bicho")
    flash = c["hit_flash"] > 0

    canvas.create_oval(x - 17, y + 12, x + 17, y + 19, fill="#273d2b", outline="")

    if eh_lacaio:
        cor = "#ff9ebb" if flash else "#7b2cbf"
        canvas.create_oval(x - 18, y - 15 + bounce, x + 18, y + 15 + bounce, fill=cor, outline="#e0aaff", width=2)
        canvas.create_oval(x - 10, y - 5 + bounce, x - 5, y + 1 + bounce, fill="#ffdf55", outline="")
        canvas.create_oval(x + 5, y - 5 + bounce, x + 10, y + 1 + bounce, fill="#ffdf55", outline="")
    elif tipo == "aranha":
        cor = "#ff9ebb" if flash else "#2b2d42"
        for lx in (-16, -12, 12, 16):
            canvas.create_line(x + lx * 0.5, y + bounce, x + lx, y + 12 + bounce, fill="#141521", width=2)
        canvas.create_oval(x - 15, y - 11 + bounce, x + 15, y + 9 + bounce, fill=cor, outline="#8d99ae", width=2)
        canvas.create_oval(x - 7, y - 5 + bounce, x - 2, y + 1 + bounce, fill="#ff2a55", outline="")
        canvas.create_oval(x + 2, y - 5 + bounce, x + 7, y + 1 + bounce, fill="#ff2a55", outline="")
    elif tipo == "esqueleto":
        cor = "#ff9ebb" if flash else "#edf2f4"
        canvas.create_line(x, y + 2 + bounce, x, y + 15 + bounce, fill=cor, width=4)
        canvas.create_oval(x - 12, y - 18 + bounce, x + 12, y + 4 + bounce, fill=cor, outline="#495057", width=2)
        canvas.create_oval(x - 7, y - 11 + bounce, x - 2, y - 6 + bounce, fill="#212529", outline="")
        canvas.create_oval(x + 2, y - 11 + bounce, x + 7, y - 6 + bounce, fill="#212529", outline="")
    elif tipo == "lobisomem":
        cor = "#ff9ebb" if flash else "#5c4d7d"
        canvas.create_polygon(x - 14, y - 10 + bounce, x - 9, y - 24 + bounce, x - 3, y - 11 + bounce,
                              fill=cor, outline="#2b2142", width=2)
        canvas.create_polygon(x + 3, y - 11 + bounce, x + 9, y - 24 + bounce, x + 14, y - 10 + bounce,
                              fill=cor, outline="#2b2142", width=2)
        canvas.create_oval(x - 18, y - 15 + bounce, x + 18, y + 15 + bounce, fill=cor, outline="#2b2142", width=2)
        canvas.create_oval(x - 9, y - 6 + bounce, x - 3, y + bounce, fill="#ffb703", outline="")
        canvas.create_oval(x + 3, y - 6 + bounce, x + 9, y + bounce, fill="#ffb703", outline="")
    else:
        cor = "#ff9ebb" if flash else "#6f8b45"
        canvas.create_oval(x - 18, y - 15 + bounce, x + 18, y + 15 + bounce, fill=cor, outline="#304629", width=2)
        canvas.create_oval(x - 10, y - 5 + bounce, x - 5, y + 1 + bounce, fill="#ffdf55", outline="")
        canvas.create_oval(x + 5, y - 5 + bounce, x + 10, y + 1 + bounce, fill="#ffdf55", outline="")

    desenhar_barra(x - 20, y - 28, 40, c["vida"], c["vida_max"], "#e64b42")


def desenhar_macaco_espada_banana(mb):
    x, y = tela_posicao(mb["x"], mb["y"])
    if not (-60 < x < LARGURA + 60 and -60 < y < ALTURA + 60):
        return
    bounce = abs(math.sin(mb["fase"])) * 6.0
    cor = "#ffb3c6" if mb["hit_flash"] > 0 else "#8d5524"
    canvas.create_oval(x - 16, y + 12, x + 16, y + 19, fill="#2b2114", outline="")
    canvas.create_oval(x - 15, y - 14 - bounce, x + 15, y + 12 - bounce, fill=cor, outline="#4a2e14", width=2)
    esp_ang = math.sin(mb["fase"] * 1.6) * 0.5
    ex = x + 16 + math.cos(esp_ang) * 14
    ey = y - 2 - bounce + math.sin(esp_ang) * 14
    canvas.create_line(x + 12, y + 4 - bounce, ex, ey, fill="#ffd60a", width=5)
    canvas.create_oval(ex - 3, ey - 3, ex + 3, ey + 3, fill="#fff3b0", outline="#8c5a00")
    desenhar_barra(x - 18, y - 28 - bounce, 36, mb["vida"], mb["vida_max"], "#ffd166")


def desenhar_golem_pedra(gl):
    x, y = tela_posicao(gl["x"], gl["y"])
    if not (-80 < x < LARGURA + 80 and -80 < y < ALTURA + 80):
        return
    pulso = math.sin(gl["fase"]) * 3.0
    cor = "#ffb3c6" if gl["hit_flash"] > 0 else "#495057"
    canvas.create_oval(x - 24, y + 16, x + 24, y + 26, fill="#120a0d", outline="")
    canvas.create_polygon(x - 22, y - 22 - pulso, x + 22, y - 22 - pulso, x + 26, y + 18, x - 26, y + 18,
                          fill=cor, outline="#ff2a55", width=2)
    canvas.create_oval(x - 10, y - 10 - pulso, x - 3, y - 3 - pulso, fill="#ff2a55", outline="")
    canvas.create_oval(x + 3, y - 10 - pulso, x + 10, y - 3 - pulso, fill="#ff2a55", outline="")
    desenhar_barra(x - 24, y - 36 - pulso, 48, gl["vida"], gl["vida_max"], "#ff4d6d")


def desenhar_estrutura_boss(estrutura):
    x, y = tela_posicao(estrutura["x"], estrutura["y"])
    if not (-65 < x < LARGURA + 65 and -65 < y < ALTURA + 65):
        return
    canvas.create_oval(x-31, y+20, x+31, y+29, fill="#09070d", outline="")
    canvas.create_polygon(x-23, y+22, x-18, y-28, x, y-43, x+18, y-28, x+23, y+22,
                          fill="#352044", outline="#c77dff", width=3)
    canvas.create_polygon(x-10, y+10, x, y-28, x+10, y+10,
                          fill="#ff3d81", outline="#ffe0f2", width=1)
    desenhar_barra(x-27, y-55, 54, estrutura["vida"], estrutura["vida_max"], "#80ffdb")
    canvas.create_text(x, y+39, text="OBELISCO", fill="#ffe6ff", font=("Arial", 8, "bold"))


def desenhar_boss_ilha():
    if not boss_ilha or boss_ilha["derrotado"]:
        return
    bi = boss_ilha
    x, y = tela_posicao(bi["x"], bi["y"])
    if not (-130 < x < LARGURA + 130 and -130 < y < ALTURA + 130):
        return
    pulso = math.sin(bi["fase"] * 2.2) * 7.0
    cor = "#ffb3c6" if bi["hit_flash"] > 0 else "#120812"

    canvas.create_oval(x - 52, y + 28, x + 52, y + 44, fill="#090407", outline="")
    canvas.create_oval(x - 58 - pulso, y - 60 - pulso, x + 58 + pulso, y + 42 + pulso,
                       outline="#ff003c", width=3)
    # Chifres demoníacos grandes
    canvas.create_polygon(x - 28, y - 36 - pulso, x - 48, y - 74 - pulso, x - 10, y - 44 - pulso,
                          fill="#3d0814", outline="#ff2a55", width=3)
    canvas.create_polygon(x + 28, y - 36 - pulso, x + 48, y - 74 - pulso, x + 10, y - 44 - pulso,
                          fill="#3d0814", outline="#ff2a55", width=3)
    # Garras sombrias
    canvas.create_polygon(x - 36, y - 10, x - 68, y + 12 + pulso, x - 42, y + 24,
                          fill="#2b0612", outline="#ff4d6d", width=2)
    canvas.create_polygon(x + 36, y - 10, x + 68, y + 12 - pulso, x + 42, y + 24,
                          fill="#2b0612", outline="#ff4d6d", width=2)
    # Corpo assustador
    canvas.create_polygon(x - 40, y - 38 - pulso, x + 40, y - 38 - pulso, x + 46, y + 32, x - 46, y + 32,
                          fill=cor, outline="#ff003c", width=3)
    # Boca com presas e olhos brilhantes
    canvas.create_oval(x - 20, y - 22 - pulso, x - 6, y - 8 - pulso, fill="#ff003c", outline="#ffb703", width=1)
    canvas.create_oval(x + 6, y - 22 - pulso, x + 20, y - 8 - pulso, fill="#ff003c", outline="#ffb703", width=1)
    canvas.create_polygon(x - 18, y + 6 - pulso, x - 10, y - 2 - pulso, x - 2, y + 6 - pulso,
                          x + 6, y - 2 - pulso, x + 14, y + 6 - pulso, x + 18, y + 14 - pulso, x - 18, y + 14 - pulso,
                          fill="#1a0008", outline="#f8f9fa", width=2)
    canvas.create_text(x, y - 86 - pulso, text="PESADELO DA ILHA", fill="#ff4d6d", font=("Arial", 10, "bold"))


def desenhar_aldeao_hostil(al):
    x, y = tela_posicao(al["x"], al["y"])
    if not (-60 < x < LARGURA + 60 and -60 < y < ALTURA + 60):
        return
    bounce = math.sin(al["fase"]) * 3.0
    cor_t = "#ff9ebb" if al["hit_flash"] > 0 else ("#c1121f" if al.get("invocado") else "#780000")
    canvas.create_oval(x - 15, y + 12, x + 15, y + 19, fill="#4f391e", outline="")
    canvas.create_rectangle(x - 11, y - 3 + bounce, x + 11, y + 14 + bounce, fill=cor_t, outline="#3b0707", width=2)
    canvas.create_oval(x - 11, y - 19 + bounce, x + 11, y + 2 + bounce, fill="#e9c46a", outline="#553c2a", width=2)
    canvas.create_line(x - 6, y - 11 + bounce, x - 2, y - 8 + bounce, fill="#2b0606", width=2)
    canvas.create_line(x + 6, y - 11 + bounce, x + 2, y - 8 + bounce, fill="#2b0606", width=2)
    canvas.create_line(x + 12, y - 4 + bounce, x + 20, y + 10 + bounce, fill="#8d5b4c", width=3)
    desenhar_barra(x - 18, y - 31, 36, al["vida"], al["vida_max"], "#ff4d6d")


def desenhar_chefe_vila():
    if not chefe_vila or chefe_vila["derrotado"]:
        return
    cv = chefe_vila
    x, y = tela_posicao(cv["x"], cv["y"])
    if not (-90 < x < LARGURA + 90 and -90 < y < ALTURA + 90):
        return
    pulso = math.sin(cv["fase"] * 1.5) * 4.0
    cor = "#ffb3c6" if cv["hit_flash"] > 0 else ("#9b2226" if cv["hostil"] else "#2b9348")

    canvas.create_oval(x - 28, y + 18, x + 28, y + 29, fill="#473219", outline="")
    canvas.create_oval(x - 32, y - 30 - pulso * 0.4, x + 32, y + 24 + pulso * 0.4,
                       outline="#ff595e" if cv["hostil"] else "#ffd166", width=2)
    canvas.create_rectangle(x - 20, y - 8 - pulso * 0.3, x + 20, y + 20, fill=cor, outline="#370617", width=3)
    canvas.create_oval(x - 17, y - 28 - pulso * 0.4, x + 17, y + 2 - pulso * 0.4, fill="#e9c46a", outline="#553c2a", width=2)
    canvas.create_polygon(x - 18, y - 26 - pulso * 0.4, x, y - 42 - pulso * 0.4, x + 18, y - 26 - pulso * 0.4,
                          fill="#ffd166", outline="#7f4f24", width=2)
    canvas.create_line(x + 22, y - 12 - pulso, x + 34, y + 18, fill="#adb5bd", width=6)
    if cv["hostil"]:
        desenhar_barra(x - 38, y - 56, 76, cv["vida"], cv["vida_max"], "#ff2a55")
    rotulo = "CHEFE DA VILA" if cv["hostil"] else "CHEFE DA VILA [E]"
    canvas.create_text(x, y - 70, text=rotulo, fill="#ffd166", font=("Arial", 9, "bold"))


def desenhar_rei_macaco():
    if not rei_macaco or rei_macaco["derrotado"]:
        return
    m = rei_macaco
    x, y = tela_posicao(m["x"], m["y"])
    pulo = abs(math.sin(m["fase"])) * 14.0
    balanco = math.sin(m["fase"] * 1.4) * 9.0
    cor = "#ffb3c6" if m["hit_flash"] > 0 else "#7f4f24"

    y_anim = y - pulo
    canvas.create_oval(x - 44, y + 22, x + 44, y + 38, fill="#261d14", outline="")
    canvas.create_oval(x - 48, y_anim - 42, x + 48, y_anim + 34, outline="#ff9f1c", width=3)
    canvas.create_line(x - 32, y_anim - 6, x - 48, y_anim + 24 + balanco * 0.4, fill=cor, width=13)
    canvas.create_line(x + 32, y_anim - 6, x + 48, y_anim + 24 - balanco * 0.4, fill=cor, width=13)
    canvas.create_oval(x - 46, y_anim - 26, x - 24, y_anim - 2, fill=cor, outline="#4a2e14", width=3)
    canvas.create_oval(x + 24, y_anim - 26, x + 46, y_anim - 2, fill=cor, outline="#4a2e14", width=3)
    canvas.create_oval(x - 38, y_anim - 34, x + 38, y_anim + 26, fill=cor, outline="#4a2e14", width=4)
    canvas.create_oval(x - 22, y_anim - 16, x + 22, y_anim + 14, fill="#ddb892", outline="")
    canvas.create_polygon(x - 24, y_anim - 32, x - 16, y_anim - 52, x, y_anim - 36,
                          x + 16, y_anim - 52, x + 24, y_anim - 32,
                          fill="#ffd166", outline="#8c5a00", width=3)
    canvas.create_oval(x - 14, y_anim - 11, x - 4, y_anim - 2, fill="#ff2a55", outline="")
    canvas.create_oval(x + 4, y_anim - 11, x + 14, y_anim - 2, fill="#ff2a55", outline="")
    canvas.create_line(x + 34 + balanco * 0.5, y_anim - 34, x + 48 + balanco * 0.5, y_anim + 32,
                     fill="#e9c46a", width=8)

    desenhar_barra(x - 46, y_anim - 68, 92, m["vida"], m["vida_max"], "#ff9f1c")
    canvas.create_text(x, y_anim - 82, text="REI MACACO VELOZ", fill="#ffd166", font=("Arial", 10, "bold"))


def desenhar_chefe():
    if not chefe or chefe["derrotado"]:
        return
    x, y = tela_posicao(chefe["x"], chefe["y"])
    pulso = math.sin(chefe["fase"] * 1.7) * 5
    cor_pedra = "#d982b5" if chefe["hit_flash"] > 0 else "#5a189a"
    canvas.create_oval(x - 42, y + 28, x + 42, y + 43, fill="#211d27", outline="")
    canvas.create_oval(x - 39 - pulso / 3, y - 48 - pulso, x + 39 + pulso / 3, y + 36 + pulso,
                       fill=cor_pedra, outline="#c77dff", width=4)
    canvas.create_oval(x - 30, y - 72 - pulso, x - 10, y - 45 - pulso, fill="#7b2cbf", outline="#e0aaff", width=3)
    canvas.create_oval(x + 10, y - 72 - pulso, x + 30, y - 45 - pulso, fill="#7b2cbf", outline="#e0aaff", width=3)
    canvas.create_line(x - 28, y - 15, x - 55, y + 12 + pulso, fill=cor_pedra, width=13)
    canvas.create_line(x + 28, y - 15, x + 55, y + 12 - pulso, fill=cor_pedra, width=13)
    # Cajado sombrio que invoca morcegos
    canvas.create_line(x + 48, y - 58 - pulso, x + 56, y + 26, fill="#9d4edd", width=7)
    canvas.create_oval(x + 40, y - 68 - pulso, x + 56, y - 52 - pulso, fill="#ff2a55", outline="#ffd166", width=2)
    canvas.create_oval(x - 22, y - 20, x - 8, y - 5, fill="#ff3d32", outline="")
    canvas.create_oval(x + 8, y - 20, x + 22, y - 5, fill="#ff3d32", outline="")
    desenhar_barra(x - 48, y - 91, 96, chefe["vida"], chefe["vida_max"], "#ef3434")
    canvas.create_text(x, y - 108, text="GUARDIÃO DO CAJADO", fill="#f3d5ff", font=("Arial", 9, "bold"))


def desenhar_bau():
    if not bau["visivel"]:
        return
    x, y = bau["x"], bau["y"]
    canvas.create_oval(x - 24, y + 10, x + 24, y + 20, fill="#16141f", outline="")
    if not bau["aberto"]:
        canvas.create_rectangle(x - 20, y - 12, x + 20, y + 14, fill="#9c5a24", outline="#4a280d", width=3)
        canvas.create_rectangle(x - 20, y - 20, x + 20, y - 8, fill="#bd7232", outline="#4a280d", width=3)
        canvas.create_rectangle(x - 4, y - 10, x + 4, y - 2, fill="#ffd166", outline="#6e4700", width=2)
        canvas.create_text(x, y - 36, text="BAÚ ANCESTRAL (E)", fill="#ffd166", font=("Arial", 10, "bold"))
    else:
        canvas.create_rectangle(x - 20, y - 6, x + 20, y + 14, fill="#7d461a", outline="#4a280d", width=3)
        canvas.create_polygon(x - 20, y - 8, x + 20, y - 8, x + 24, y - 22, x - 16, y - 22,
                              fill="#5c310f", outline="#3b1d06", width=2)
        canvas.create_text(x, y - 34, text="ARMADURA COLETADA", fill="#90e0ef", font=("Arial", 9, "bold"))


def desenhar_estatua_cosmica():
    if not estatua_cosmica["visivel"]:
        return
    x, y = estatua_cosmica["x"], estatua_cosmica["y"]
    p = math.sin(estatua_cosmica["pulso"]) * 4
    aura_cor = "#e0aaff" if estatua_cosmica["ativa"] else "#64dfdf"

    canvas.create_oval(x - 28 - p * 0.4, y + 12, x + 28 + p * 0.4, y + 24, fill="#1a1629", outline=aura_cor, width=2)
    canvas.create_rectangle(x - 16, y - 8, x + 16, y + 16, fill="#4a4e69", outline="#22223b", width=2)
    canvas.create_polygon(x - 12, y - 8, x + 12, y - 8, x + 7, y - 34, x - 7, y - 34,
                          fill="#6c757d", outline="#22223b", width=2)

    oy = y - 48 + p
    canvas.create_oval(x - 14, oy - 14, x + 14, oy + 14, fill="#7209b7", outline=aura_cor, width=2)
    canvas.create_oval(x - 6, oy - 6, x + 6, oy + 6, fill="#f8f9fa", outline="")

    status_txt = "PODER CÓSMICO ATIVO" if estatua_cosmica["ativa"] else "ESTÁTUA CÓSMICA (E)"
    canvas.create_text(x, oy - 26, text=status_txt, fill=aura_cor, font=("Arial", 10, "bold"))


def desenhar_minimapa():
    if estado != "ilha":
        return
    mx0, my0, mw, mh = 825, ALTURA - 165, 160, 125
    canvas.create_rectangle(mx0, my0, mx0 + mw, my0 + mh, fill="#14231b", outline="#d9e6cf", width=2)

    lx = mx0 + (1110 / MUNDO_W) * mw
    ly = my0 + (850 / MUNDO_H) * mh
    canvas.create_oval(lx - 14, ly - 9, lx + 14, ly + 9, fill="#4cadd2", outline="")

    vx = mx0 + (vila["x"] / MUNDO_W) * mw
    vy = my0 + (vila["y"] / MUNDO_H) * mh
    canvas.create_oval(vx - 6, vy - 6, vx + 6, vy + 6, fill="#c7a26b", outline="#ffd166", width=1)
    fx = mx0 + (ferreiro["x"] / MUNDO_W) * mw
    fy = my0 + (ferreiro["y"] / MUNDO_H) * mh
    canvas.create_rectangle(fx - 3, fy - 3, fx + 3, fy + 3, fill="#bde0fe", outline="white")
    kx = mx0 + (castelo["x"] / MUNDO_W) * mw
    ky = my0 + (castelo["y"] / MUNDO_H) * mh
    canvas.create_polygon(kx, ky - 6, kx + 6, ky + 5, kx - 6, ky + 5, fill="#d8c18a", outline="#fff0bd")

    cvx = mx0 + (caverna["x"] / MUNDO_W) * mw
    cvy = my0 + (caverna["y"] / MUNDO_H) * mh
    canvas.create_oval(cvx - 4, cvy - 4, cvx + 4, cvy + 4, fill="#a58d79", outline="")

    if helicoptero["visivel"]:
        hcx = mx0 + (helicoptero["x"] / MUNDO_W) * mw
        hcy = my0 + (helicoptero["y"] / MUNDO_H) * mh
        canvas.create_oval(hcx - 5, hcy - 5, hcx + 5, hcy + 5, fill="#ffd166", outline="#e63946", width=2)

    jx = mx0 + (jogador["x"] / MUNDO_W) * mw
    jy = my0 + (jogador["y"] / MUNDO_H) * mh
    canvas.create_oval(jx - 4, jy - 4, jx + 4, jy + 4, fill="#ff595e", outline="white", width=1)


def desenhar_clima_noite(escuridao):
    if escuridao <= 0.05:
        return
    if escuridao > 0.45:
        for idx in range(38):
            # Coordenadas fixas e baratas; não altera o gerador aleatório do jogo.
            sx = 20 + (idx * 173) % (LARGURA - 40)
            sy = 20 + (idx * 97) % (ALTURA - 200)
            piscar = 0.5 + 0.5 * math.sin(tempo_global * 4.0 + idx)
            if piscar > 0.45:
                canvas.create_oval(sx - 1.5, sy - 1.5, sx + 1.5, sy + 1.5, fill="#fff8d6", outline="")
        canvas.create_oval(475, 62, 525, 112, fill="#fff3b0", outline="#ffe066", width=2)

    jx, jy = tela_posicao(jogador["x"], jogador["y"])
    r_luz = 135 + math.sin(tempo_global * 3.0) * 4
    canvas.create_oval(jx - r_luz, jy - r_luz * 0.75, jx + r_luz, jy + r_luz * 0.75,
                       outline="#ffe89e", width=2)
    for fog in fogueiras:
        fx, fy = tela_posicao(fog["x"], fog["y"])
        if -140 < fx < LARGURA + 140 and -140 < fy < ALTURA + 140:
            canvas.create_oval(fx - 110, fy - 85, fx + 110, fy + 85,
                               outline="#ff9e00", width=2)


def desenhar_dialogo_vila():
    if not dialogo_vila["aberto"]:
        return
    canvas.create_rectangle(210, 175, 790, 395, fill="#1b2620", outline="#ffd166", width=3)
    canvas.create_text(500, 210, text="CHEFE DA VILA", fill="#ffd166", font=("Arial", 16, "bold"))
    canvas.create_text(500, 248, text="'O que você quer aqui, forasteiro?'", fill="white", font=("Arial", 12, "italic"))
    canvas.create_text(500, 295, text="[1] Pedir comida com educação (ganha +4 comida e fica em paz)",
                       fill="#95d5b2", font=("Arial", 11, "bold"))
    canvas.create_text(500, 332, text="[2] Falar mal dele e lutar! (enfrenta o Chefe e ganha Baú com Armadura + Arma/Espada)",
                       fill="#ff758f", font=("Arial", 11, "bold"))
    canvas.create_text(500, 368, text="Pressione 1 ou 2 para responder", fill="#ffe28a", font=("Arial", 10))


def desenhar_efeito_ataque(ef):
    """Desenha um impacto/corte em pixel-art com contorno e brilho."""
    ex, ey = tela_posicao(ef["x"], ef["y"])
    vida = ef.get("vida", 0.1)
    vida_max = max(0.01, ef.get("vida_max", 0.16))
    progresso = 1.0 - max(0.0, vida) / vida_max
    raio = ef.get("raio", 24) * (0.55 + progresso * 0.55)
    cor = ef.get("cor", "#fff29c")
    ang = ef.get("angulo", 0.0)
    # Impacto em losango e anel externo, ambos bem contrastados.
    canvas.create_oval(ex-raio, ey-raio, ex+raio, ey+raio,
                       outline="#fff8d8", width=5)
    canvas.create_oval(ex-raio*0.72, ey-raio*0.72, ex+raio*0.72, ey+raio*0.72,
                       outline=cor, width=3)
    pts=[]
    for ox, oy in ((0,-1),(1,0),(0,1),(-1,0)):
        pts.extend((ex+ox*raio*0.48, ey+oy*raio*0.48))
    canvas.create_polygon(*pts, fill="#fff4b0", outline=cor, width=2)
    # Três riscos direcionais deixam claro para onde o golpe foi lançado.
    dx, dy = math.cos(ang), math.sin(ang)
    px, py = -dy, dx
    for k in (-1, 0, 1):
        sx = ex - dx*raio*0.65 + px*k*8
        sy = ey - dy*raio*0.65 + py*k*8
        ex2 = ex + dx*raio*0.75 + px*k*8
        ey2 = ey + dy*raio*0.75 + py*k*8
        canvas.create_line(sx, sy, ex2, ey2, fill="#fffde8" if k == 0 else cor,
                           width=4 if k == 0 else 2, capstyle=tk.ROUND)


def desenhar_ilha_boss():
    global camera_x, camera_y
    camera_x = limitar(jogador["x"] - LARGURA / 2, 0, max(0, ILHA_BOSS_W - LARGURA))
    camera_y = limitar(jogador["y"] - ALTURA / 2, 0, max(0, ILHA_BOSS_H - ALTURA))

    canvas.delete("all")
    canvas.configure(bg="#2b1218")

    # Solo sombrio/vulcânico da outra ilha
    for i in range(65):
        gx = ((i * 197 + 43) % ILHA_BOSS_W) - camera_x
        gy = ((i * 149 + 77) % ILHA_BOSS_H) - camera_y
        if -40 < gx < LARGURA + 40 and -40 < gy < ALTURA + 40:
            canvas.create_oval(gx - 14, gy - 8, gx + 14, gy + 8, fill="#1c0b10", outline="")
            if i % 5 == 0:
                canvas.create_oval(gx - 5, gy - 3, gx + 5, gy + 3, fill="#ff4500", outline="")

    # Pedras e cristais sombrios ao redor
    for rx, ry in [(340, 240), (980, 220), (1180, 740), (420, 820), (880, 960)]:
        sx, sy = tela_posicao(rx, ry)
        if -60 < sx < LARGURA + 60 and -60 < sy < ALTURA + 60:
            canvas.create_polygon(sx - 18, sy + 10, sx - 10, sy - 16, sx + 8, sy - 20, sx + 20, sy + 8,
                                  fill="#3a1c26", outline="#ff2a55", width=2)

    desenhar_portal_retorno_ilha()

    # Marcação no chão do próximo golpe: vermelho pulsante e contorno de perigo.
    if boss_ilha and boss_ilha.get("ataque_aviso"):
        av = boss_ilha["ataque_aviso"]
        ax, ay = tela_posicao(av["x"], av["y"])
        r = av["raio"]
        pul = 0.82 + 0.18 * math.sin(time.perf_counter() * 13)
        canvas.create_oval(ax-r, ay-r, ax+r, ay+r,
                           fill="#7a1020", stipple="gray50", outline="#ff334f", width=4)
        canvas.create_oval(ax-r*0.72, ay-r*0.72, ax+r*0.72, ay+r*0.72,
                           outline="#ffd166", width=3)
        canvas.create_text(ax, ay, text=f"SAIA! {max(0, av['tempo']):.1f}s",
                           fill="#fff1a8", font=("Arial", 12, "bold"))
    if boss_ilha and not boss_ilha["derrotado"] and boss_ilha.get("escudo", True):
        canvas.create_rectangle(280, 570, 720, 624, fill="#160a18", outline="#c77dff", width=2)
        canvas.create_text(500, 584, text=(f"QUEBRE OS {len(estruturas_boss)} OBELISCOS" if estruturas_boss else "PUZZLE DO SELO: pressione 2 → 3 → 1"),
                           fill="#f4d7ff", font=("Arial", 12, "bold"))
        canvas.create_text(500, 606, text=("Ataque as estruturas com ESPAÇO" if estruturas_boss else f"Runas: {boss_ilha['puzzle_progresso']}/3  |  Escudo ativo: dano reduzido"),
                           fill="#ffd166", font=("Arial", 10, "bold"))
    elif boss_ilha and boss_ilha.get("vulneravel", 0) > 0:
        canvas.create_text(500, 590, text=f"NÚCLEO EXPOSTO! ATAQUE! {boss_ilha['vulneravel']:.1f}s",
                           fill="#80ffdb", font=("Arial", 15, "bold"))

    for estrutura in estruturas_boss:
        desenhar_estrutura_boss(estrutura)
    for gl in golems_ilha:
        desenhar_golem_pedra(gl)
    desenhar_boss_ilha()

    for pi in projetis_inimigos:
        desenhar_projetil_inimigo(pi)

    for ef in efeitos_ataque:
        desenhar_efeito_ataque(ef)

    for p in projetis_jogador:
        px, py = tela_posicao(p["x"], p["y"])
        cor_p = p.get("cor", "#ffe27a")
        borda_p = p.get("borda", "#9b6b23")
        canvas.create_oval(px - 6, py - 6, px + 6, py + 6, fill=cor_p, outline=borda_p, width=2)

    for part in particulas:
        px, py = tela_posicao(part["x"], part["y"])
        r = part["raio"]
        canvas.create_oval(px - r, py - r, px + r, py + r, fill=part["cor"], outline="")

    desenhar_jogador()
    desenhar_hud()
    desenhar_hotbar_enorme_boss_ilha()


def desenhar_ilha():
    global camera_x, camera_y
    camera_x = limitar(jogador["x"] - LARGURA / 2, 0, MUNDO_W - LARGURA)
    camera_y = limitar(jogador["y"] - ALTURA / 2, 0, MUNDO_H - ALTURA)

    _, escuridao = fase_do_dia()
    r = int(0x78 * (1 - escuridao * 0.78) + 0x18 * (escuridao * 0.78))
    g = int(0xbd * (1 - escuridao * 0.78) + 0x28 * (escuridao * 0.78))
    b = int(0x5b * (1 - escuridao * 0.72) + 0x38 * (escuridao * 0.72))
    cor_chao = f"#{r:02x}{g:02x}{b:02x}"

    canvas.delete("all")
    canvas.configure(bg=cor_chao)

    # Textura de grama otimizada: menos itens Canvas por quadro.
    tile = 48
    inicio_x = int(camera_x // tile) * tile
    inicio_y = int(camera_y // tile) * tile
    tons = ("#70b957", "#75bd5b", "#6caf50", "#7ac260", "#72b653")
    for wx in range(inicio_x, int(camera_x + LARGURA) + tile, tile):
        for wy in range(inicio_y, int(camera_y + ALTURA) + tile, tile):
            sx, sy = wx - camera_x, wy - camera_y
            variacao = ((wx // tile) * 17 + (wy // tile) * 31) % len(tons)
            canvas.create_rectangle(sx, sy, sx + tile + 1, sy + tile + 1,
                                    fill=tons[variacao], outline="")
            padrao = ((wx // tile) * 7 + (wy // tile) * 11) % 5
            if padrao == 0:
                canvas.create_rectangle(sx + 12, sy + 24, sx + 18, sy + 34,
                                        fill="#4f963f", outline="")
                canvas.create_rectangle(sx + 18, sy + 20, sx + 24, sy + 30,
                                        fill="#4f963f", outline="")
            elif padrao == 2:
                canvas.create_rectangle(sx + 34, sy + 12, sx + 40, sy + 18,
                                        fill="#f2df75", outline="")
    # Trilha de terra em blocos ligando a área inicial à vila.
    trilha = [(520, 500), (690, 520), (850, 500), (1010, 470), (1190, 470),
              (1390, 470), (1620, 470), (1770, 650), (1940, 570), (2180, 470)]
    for (ax, ay), (bx, by) in zip(trilha, trilha[1:]):
        passos = max(1, int(distancia(ax, ay, bx, by) / 24))
        for i in range(passos + 1):
            t = i / passos
            tx, ty = ax + (bx-ax)*t, ay + (by-ay)*t
            px, py = tela_posicao(tx, ty)
            if -40 < px < LARGURA+40 and -40 < py < ALTURA+40:
                canvas.create_rectangle(px-13, py-9, px+13, py+9, fill="#b99a62", outline="")
                canvas.create_rectangle(px-7, py-5, px+5, py-1, fill="#c9ad78", outline="")

    # Arbustos, cogumelos e flores distribuídos por coordenadas fixas do mundo.
    for i in range(54):
        wx = 90 + (i * 173) % (MUNDO_W - 180)
        wy = 100 + (i * 257) % (MUNDO_H - 200)
        # Mantém a trilha e a área do lago visualmente livres.
        if abs(wy - (500 - (wx-520)*0.025)) < 55 or ((wx-1110)/260)**2 + ((wy-850)/165)**2 < 1.35:
            continue
        px, py = tela_posicao(wx, wy)
        if not (-35 < px < LARGURA+35 and -35 < py < ALTURA+35):
            continue
        tipo = i % 4
        if tipo in (0, 1):
            canvas.create_rectangle(px-13, py+5, px+14, py+12, fill="#416b38", outline="")
            canvas.create_rectangle(px-12, py-5, px+3, py+8, fill="#287343", outline="#1e5934", width=1)
            canvas.create_rectangle(px-2, py-11, px+13, py+6, fill="#36884b", outline="#205f39", width=1)
            canvas.create_rectangle(px-7, py-5, px-2, py, fill="#65b95a", outline="")
        elif tipo == 2:
            canvas.create_rectangle(px-3, py-1, px+3, py+9, fill="#f0e5c4", outline="")
            canvas.create_rectangle(px-8, py-7, px+8, py+1, fill="#d94f59", outline="#8e3540", width=1)
            canvas.create_rectangle(px-3, py-10, px+3, py-6, fill="#f7b4a8", outline="")
        else:
            canvas.create_rectangle(px-3, py-4, px+3, py+5, fill="#e7d77a", outline="")
            canvas.create_rectangle(px-7, py-1, px+7, py+3, fill="#f6e8a0", outline="")

    # Pequenos brilhos ambientais: vaga-lumes mais visíveis ao anoitecer.
    if escuridao > 0.12:
        for i in range(13):
            wx = (i * 191 + int(tempo_global * (8 + i % 3))) % MUNDO_W
            wy = (i * 137 + 80) % MUNDO_H
            px, py = tela_posicao(wx, wy)
            if 0 < px < LARGURA and 0 < py < ALTURA:
                brilho = 2 + int((math.sin(tempo_global * 4 + i) + 1) * 1.5)
                canvas.create_rectangle(px-brilho, py-brilho, px+brilho, py+brilho,
                                        fill="#f6e58d", outline="")

    lx, ly = tela_posicao(1110, 850)
    onda = math.sin(tempo_global * 2.5) * 6
    canvas.create_oval(lx - 252, ly - 156, lx + 252, ly + 156, fill="#e6d39a", outline="#a88b50", width=4)
    canvas.create_oval(lx - 245, ly - 150, lx + 245, ly + 150, fill="#3b9dc4", outline="#236f9a", width=5)
    canvas.create_arc(lx - 130 + onda, ly - 55, lx + 130 + onda, ly + 55,
                      start=20, extent=120, style="arc", outline="#9ae3ff", width=2)
    canvas.create_arc(lx - 90 - onda * 0.7, ly + 25, lx + 90 - onda * 0.7, ly + 85,
                      start=190, extent=110, style="arc", outline="#caf0f8", width=2)

    desenhar_vila()
    desenhar_castelo_externo()
    desenhar_ferreiro()
    desenhar_bau_vila()
    desenhar_helicoptero()

    for fog in fogueiras:
        fx, fy = tela_posicao(fog["x"], fog["y"])
        if -60 < fx < LARGURA + 60 and -60 < fy < ALTURA + 60:
            chama = math.sin(fog["fase"]) * 4
            canvas.create_oval(fx - 18, fy + 4, fx + 18, fy + 14, fill="#3d2c22", outline="")
            canvas.create_polygon(fx - 10, fy + 8, fx + chama * 0.4, fy - 16 - abs(chama), fx + 10, fy + 8,
                                  fill="#ff7b00", outline="#ffd000", width=1)

    for r_item in recursos:
        if r_item["quantidade"] <= 0:
            continue
        x, y = tela_posicao(r_item["x"], r_item["y"])
        if not (-60 < x < LARGURA + 60 and -60 < y < ALTURA + 60):
            continue
        balanco_r = math.sin(tempo_global * 2.0 + r_item["fase"]) * 2.2
        if r_item["tipo"] == "arvore":
            # Árvore em pixel-art: copa em degraus, tronco quadrado e sombra.
            bx = round((x + balanco_r) / 4) * 4
            by = round(y / 4) * 4
            canvas.create_rectangle(bx - 24, by + 20, bx + 24, by + 28,
                                    fill="#456b35", outline="")
            canvas.create_rectangle(bx - 8, by - 4, bx + 8, by + 28,
                                    fill="#80502d", outline="#56351f", width=2)
            canvas.create_rectangle(bx - 4, by + 4, bx, by + 24,
                                    fill="#a66a38", outline="")
            canvas.create_rectangle(bx - 24, by - 32, bx + 20, by + 8,
                                    fill="#286b3b", outline="#174b2a", width=2)
            canvas.create_rectangle(bx - 12, by - 44, bx + 24, by - 8,
                                    fill="#347f43", outline="#1d5a32", width=2)
            canvas.create_rectangle(bx - 16, by - 28, bx - 4, by - 16,
                                    fill="#63a94e", outline="")
            canvas.create_rectangle(bx + 8, by - 24, bx + 16, by - 16,
                                    fill="#4d994b", outline="")
        elif r_item["tipo"] == "pedra":
            canvas.create_oval(x - 21, y + 10, x + 22, y + 19, fill="#456b35", outline="")
            canvas.create_polygon(x - 20, y + 12, x - 14, y - 10, x - 2, y - 20,
                                  x + 15, y - 15, x + 23, y + 9,
                                  fill="#929da0", outline="#536166", width=3)
            canvas.create_polygon(x - 11, y - 9, x - 2, y - 17, x + 7, y - 13,
                                  x - 2, y - 7, fill="#c5d0d0", outline="")
        elif r_item["tipo"] == "comida":
            canvas.create_oval(x - 9, y - 9, x + 9, y + 9, fill="#d64a36", outline="#772b22", width=2)
            canvas.create_line(x, y - 7, x + 4, y - 13, fill="#286b32", width=3)
        elif r_item["tipo"] == "agua":
            canvas.create_oval(x - 15, y - 8, x + 15, y + 8, fill="#56c9e9", outline="#267d9d", width=2)
        elif r_item["tipo"] == "ferro":
            canvas.create_polygon(x - 18, y + 10, x - 13, y - 13, x + 2, y - 22,
                                  x + 19, y - 2, x + 13, y + 13,
                                  fill="#778899", outline="#d9e2ec", width=2)
            canvas.create_polygon(x - 7, y - 10, x + 2, y - 18, x + 8, y - 4,
                                  fill="#c8d2dc", outline="")
            canvas.create_text(x, y - 29, text="FERRO", fill="#e6edf5", font=("Arial", 7, "bold"))
        elif r_item["tipo"] == "moeda":
            brilho_m = math.sin(tempo_global * 5 + r_item["fase"]) * 2
            canvas.create_oval(x - 10 - brilho_m, y - 10 - brilho_m, x + 10 + brilho_m, y + 10 + brilho_m,
                               fill="#e9a820", outline="#fff0a6", width=2)
            canvas.create_text(x, y, text="$", fill="#fff5c2", font=("Arial", 10, "bold"))

    if caixa_preta["spawnada"] and not caixa_preta["encontrada"]:
        bx, by = tela_posicao(caixa_preta["x"], caixa_preta["y"])
        brilho = math.sin(tempo_global * 5) * 2
        canvas.create_rectangle(bx - 16 - brilho * 0.3, by - 11, bx + 16 + brilho * 0.3, by + 11,
                                  fill="#282b30", outline="#ffd166", width=3)
        canvas.create_text(bx, by - 23, text="CAIXA-PRETA", fill="#ffd166", font=("Arial", 9, "bold"))

    cx, cy = tela_posicao(caverna["x"], caverna["y"])
    canvas.create_polygon(cx - 65, cy + 25, cx - 50, cy - 35, cx, cy - 65, cx + 50, cy - 35, cx + 65, cy + 25,
                          fill="#65504a", outline="#302722", width=4)
    canvas.create_oval(cx - 36, cy - 24, cx + 36, cy + 32, fill="#17171b", outline="#a58d79", width=3)
    canvas.create_text(cx, cy - 78, text="CAVERNA (E)", fill="white", font=("Arial", 12, "bold"))

    for c in criaturas:
        desenhar_criatura(c)
    for al in aldeoes_hostis:
        desenhar_aldeao_hostil(al)
    for mb in macacos_banana:
        desenhar_macaco_espada_banana(mb)
    desenhar_chefe_vila()
    desenhar_rei_macaco()

    for pi in projetis_inimigos:
        desenhar_projetil_inimigo(pi)

    for ef in efeitos_ataque:
        desenhar_efeito_ataque(ef)

    for p in projetis_jogador:
        px, py = tela_posicao(p["x"], p["y"])
        cor_p = p.get("cor", "#ffe27a")
        borda_p = p.get("borda", "#9b6b23")
        canvas.create_oval(px - 6, py - 6, px + 6, py + 6, fill=cor_p, outline=borda_p, width=2)

    for part in particulas:
        px, py = tela_posicao(part["x"], part["y"])
        r = part["raio"]
        canvas.create_oval(px - r, py - r, px + r, py + r, fill=part["cor"], outline="")

    desenhar_jogador()
    desenhar_clima_noite(escuridao)
    desenhar_hud()
    desenhar_minimapa()
    desenhar_dialogo_vila()


def desenhar_castelo_interno():
    global camera_x, camera_y
    camera_x = camera_y = 0.0
    canvas.delete("all")
    canvas.configure(bg="#343943")
    # Salão de pedra com colunas, vitrais e ladrilhos em perspectiva.
    canvas.create_rectangle(0, 0, LARGURA, ALTURA, fill="#343943", outline="")
    canvas.create_rectangle(0, 0, LARGURA, 115, fill="#252a32", outline="#11151b", width=5)
    for x in range(20, LARGURA, 80):
        canvas.create_line(x, 115, x - 35, ALTURA, fill="#252a32", width=3)
    for y in range(150, ALTURA, 70):
        canvas.create_line(0, y, LARGURA, y, fill="#515965", width=2)
    for px in (115, 355, 645, 885):
        canvas.create_rectangle(px - 24, 105, px + 24, 510, fill="#69727d", outline="#202630", width=4)
        canvas.create_rectangle(px - 17, 120, px - 8, 495, fill="#929ba5", outline="")
        canvas.create_polygon(px - 36, 110, px, 70, px + 36, 110, fill="#59636f", outline="#202630", width=3)
    # Vitral real no fundo do salão.
    canvas.create_rectangle(430, 65, 570, 190, fill="#233b58", outline="#d8c18a", width=5)
    canvas.create_polygon(500, 75, 450, 175, 550, 175, fill="#9d4edd", outline="#e0aaff", width=2)
    canvas.create_line(500, 65, 500, 190, fill="#e8d8b0", width=4)
    canvas.create_line(430, 130, 570, 130, fill="#e8d8b0", width=4)
    canvas.create_text(500, 28, text="SALÃO DO TRONO", fill="#f4dfb0", font=("Arial", 18, "bold"))
    # Porta de saída.
    canvas.create_rectangle(35, 270, 130, 420, fill="#10151b", outline="#d8c18a", width=5)
    canvas.create_text(82, 445, text="SAÍDA [E]", fill="#ffe08a", font=("Arial", 10, "bold"))
    if chefe_castelo and not chefe_castelo["derrotado"]:
        bx, by = chefe_castelo["x"], chefe_castelo["y"]
        pulso = math.sin(tempo_global * 5) * 4
        canvas.create_oval(bx - 58, by + 25, bx + 58, by + 42, fill="#17191e", outline="")
        canvas.create_polygon(bx - 45, by - 40 - pulso, bx - 35, by - 75 - pulso,
                              bx - 15, by - 52, bx + 15, by - 52,
                              bx + 35, by - 75 - pulso, bx + 45, by - 40 - pulso,
                              bx + 38, by + 30, bx - 38, by + 30,
                              fill="#56616d", outline="#c7d0d9", width=4)
        canvas.create_oval(bx - 32, by - 48 - pulso, bx + 32, by + 12, fill="#7d2638", outline="#e8a4a4", width=3)
        canvas.create_oval(bx - 18, by - 25, bx - 7, by - 13, fill="#ffd166", outline="")
        canvas.create_oval(bx + 7, by - 25, bx + 18, by - 13, fill="#ffd166", outline="")
        canvas.create_line(bx + 38, by - 24, bx + 65, by + 34, fill="#b8c3ce", width=9)
        desenhar_barra(bx - 62, by - 100, 124, chefe_castelo["vida"], chefe_castelo["vida_max"], "#c9184a")
        canvas.create_text(bx, by - 118, text="LORDE DE FERRO", fill="#ffe08a", font=("Arial", 11, "bold"))
    # Guardas invocados pelo Lorde.
    for soldado in soldados_castelo:
        sx, sy = soldado["x"], soldado["y"]
        canvas.create_oval(sx-17, sy+12, sx+17, sy+20, fill="#17191e", outline="")
        canvas.create_rectangle(sx-13, sy-22, sx+13, sy+13, fill="#7c2938", outline="#f2c078", width=2)
        canvas.create_rectangle(sx-11, sy-37, sx+11, sy-20, fill="#b7c2cc", outline="#343943", width=2)
        canvas.create_line(sx+13, sy-12, sx+25, sy+20, fill="#dce6ef", width=4)
        desenhar_barra(sx-18, sy-48, 36, soldado["vida"], soldado["vida_max"], "#e76f51")

    desenhar_jogador()
    if chefe_castelo and not chefe_castelo["derrotado"]:
        # HUD grande do chefe: vida + hotbar de habilidades.
        canvas.create_rectangle(105, 8, 895, 105, fill="#171b24", outline="#e6c77a", width=3)
        canvas.create_text(500, 22, text="LORDE DE FERRO  •  CHEFE DO CASTELO", fill="#ffe08a", font=("Arial", 14, "bold"))
        frac = max(0.0, chefe_castelo["vida"] / chefe_castelo["vida_max"])
        canvas.create_rectangle(145, 34, 855, 57, fill="#3b1722", outline="#f1d6a8", width=2)
        canvas.create_rectangle(148, 37, 148 + 704 * frac, 54, fill="#c9184a", outline="")
        canvas.create_text(500, 45, text=f"{int(chefe_castelo['vida'])} / {chefe_castelo['vida_max']} PV", fill="white", font=("Arial", 10, "bold"))
        hotbar = [("⚔", "GOLPE", "Ataque pesado"), ("✦", "RUPTURA", "Onda de energia"), ("♜", "GUARDA", "Invoca soldados"), ("◈", "ESCUDO", "Proteção mágica")]
        for i, (simbolo, nome, dica) in enumerate(hotbar):
            x = 205 + i * 195
            canvas.create_rectangle(x-78, 65, x+78, 98, fill="#303b4b", outline="#b7c8d6", width=2)
            canvas.create_text(x-48, 81, text=simbolo, fill="#ffe08a", font=("Arial", 17, "bold"))
            canvas.create_text(x+18, 77, text=nome, fill="white", font=("Arial", 9, "bold"))
            canvas.create_text(x+18, 89, text=dica, fill="#c8d4df", font=("Arial", 7))
        canvas.create_rectangle(150, 535, 850, 625, fill="#171b24", outline="#e6c77a", width=3)
        if puzzle_castelo["escudo_aberto"] > 0:
            status = f"ESCUDO QUEBRADO! Ataque agora: {puzzle_castelo['escudo_aberto']:.1f}s"
            status_cor = "#80ed99"
        else:
            status = "MINI PUZZLE: pressione as runas na ordem 2 → 1 → 3"
            status_cor = "#ffe08a"
        canvas.create_text(500, 550, text=status, fill=status_cor, font=("Arial", 11, "bold"))
        for i, numero in enumerate((1, 2, 3)):
            x = 390 + i * 110
            correto = i < puzzle_castelo["progresso"]
            canvas.create_rectangle(x-35, 566, x+35, 612, fill="#315b45" if correto else "#303b4b", outline="#80ed99" if correto else "#aab7c4", width=3)
            canvas.create_text(x, 589, text=str(numero), fill="white", font=("Arial", 18, "bold"))
        canvas.create_text(500, 635, text="Use as teclas 1, 2 e 3 durante a luta para quebrar o escudo do Lorde!", fill="#f4dfb0", font=("Arial", 9, "bold"))
    else:
        canvas.create_rectangle(150, 555, 850, 625, fill="#202630", outline="#d8c18a", width=2)
        canvas.create_text(500, 590, text="LORDE DERROTADO — A CIVILIZAÇÃO ESTÁ LIVRE!", fill="#ffe08a", font=("Arial", 15, "bold"))
    canvas.create_text(500, 515, text="WASD mover  •  ESPAÇO atacar  •  E sair pela porta", fill="#f4dfb0", font=("Arial", 10, "bold"))
    if mensagem and time.perf_counter() < mensagem_ate:
        canvas.create_text(500, 545, text=mensagem, fill="#fff0bd", font=("Arial", 11, "bold"))


def desenhar_caverna():
    global camera_x, camera_y
    camera_x = 0.0
    camera_y = 0.0

    canvas.delete("all")
    canvas.configure(bg="#292b35")

    for i in range(24):
        x = (i * 137 + 37) % LARGURA
        y = (i * 89 + 22) % ALTURA
        canvas.create_oval(x - 20, y - 12, x + 20, y + 12, fill="#34313d", outline="")

    for idx, (x, y) in enumerate([(560, 130), (800, 490), (370, 520), (900, 220)]):
        brilho = math.sin(tempo_global * 3.5 + idx) * 2
        canvas.create_polygon(x, y - 24 - brilho, x + 12, y, x, y + 24 + brilho, x - 12, y,
                              fill="#4cb6c6", outline="#a5f5ef", width=2)

    canvas.create_text(500, 45, text="CAVERNA DO GUARDIÃO", fill="#e2d3b9", font=("Arial", 18, "bold"))
    canvas.create_oval(40, 320, 140, 460, fill="#08090d", outline="#a58d79", width=5)
    canvas.create_text(90, 475, text="SAÍDA (E)", fill="white", font=("Arial", 10, "bold"))

    desenhar_bau()
    desenhar_estatua_cosmica()
    desenhar_portal_boss_ilha()

    for lac in lacaios_boss:
        desenhar_criatura(lac, eh_lacaio=True)
    for mc in morcegos_caverna:
        desenhar_morcego(mc)

    for ef in efeitos_ataque:
        desenhar_efeito_ataque(ef)

    for p in projetis_jogador:
        cor_p = p.get("cor", "#ffe27a")
        borda_p = p.get("borda", "")
        canvas.create_oval(p["x"] - 6, p["y"] - 6, p["x"] + 6, p["y"] + 6, fill=cor_p, outline=borda_p, width=2)

    for part in particulas:
        r = part["raio"]
        canvas.create_oval(part["x"] - r, part["y"] - r, part["x"] + r, part["y"] + r, fill=part["cor"], outline="")

    desenhar_chefe()
    desenhar_jogador()
    desenhar_hud()


def desenhar_hud():
    nome_fase, _ = fase_do_dia()
    canvas.create_rectangle(10, 62, 355, 270, fill="#1e3028", outline="#d8c18a", width=3)
    canvas.create_rectangle(15, 67, 350, 265, outline="#718b65", width=1)
    status_extra = []
    if jogador.get("rei_da_ilha"):
        status_extra.append("Rei da Ilha")
    if jogador.get("armadura_ferro"):
        status_extra.append("Armadura de Ferro")
    elif jogador.get("armadura"):
        status_extra.append("Armadura")
    if jogador.get("poder_cosmico"):
        status_extra.append("Cósmico")
    tag_extra = f" [{' + '.join(status_extra)}]" if status_extra else ""

    canvas.create_text(25, 79, anchor="w", text=f"DIA {dia_atual} ({nome_fase}) | {classe['nome']}{tag_extra}",
                       fill="#ffe28a", font=("Arial", 10, "bold"))
    canvas.create_text(22, 103, anchor="w", text="VIDA", fill="white", font=("Arial", 9))
    desenhar_barra(85, 100, 250, jogador["vida"], jogador["vida_max"], "#df5149")
    canvas.create_text(22, 125, anchor="w", text="FOME", fill="white", font=("Arial", 9))
    desenhar_barra(85, 122, 250, jogador["fome"], 100, "#e4b84d")
    canvas.create_text(22, 147, anchor="w", text="SEDE", fill="white", font=("Arial", 9))
    desenhar_barra(85, 144, 250, jogador["sede"], 100, "#4bb8e5")
    canvas.create_text(22, 173, anchor="w", text=f"Madeira: {jogador['madeira']}  Pedra: {jogador['pedra']}",
                       fill="white", font=("Arial", 9))
    canvas.create_text(22, 192, anchor="w", text=f"Ferro: {jogador['ferro']}  Moedas: {jogador['moedas']}",
                       fill="#ffe28a", font=("Arial", 9, "bold"))
    canvas.create_text(22, 211, anchor="w", text=f"Comida: {jogador['comida']}  Água: {jogador['agua']}",
                       fill="white", font=("Arial", 9))
    canvas.create_text(22, 231, anchor="w", text=f"Arma: {nome_arma_atual()} | Dano: {dano_atual()}",
                       fill="#ffe28a", font=("Arial", 9, "bold"))

    if jogador.get("poder_fogo"):
        objetivo = "Poder de Fogo: pressione Q para lançar uma bola de fogo!"
    elif jogador.get("armadura_ferro"):
        objetivo = "Objetivo: entre no castelo e derrote o Lorde!"
    else:
        objetivo = f"Objetivo: 12 ferro + 50 moedas (faltam {max(0, 12-jogador['ferro'])} ferro / {max(0, 50-jogador['moedas'])} moedas)"
    canvas.create_text(22, 252, anchor="w", text=objetivo, fill="#a8dadc", font=("Arial", 8, "bold"))

    canvas.create_rectangle(690, 62, 990, 178, fill="#1e3028", outline="#d8c18a", width=3)
    canvas.create_rectangle(695, 67, 985, 173, outline="#718b65", width=1)
    canvas.create_text(705, 79, anchor="w", text="CONTROLES", fill="#f4df9a", font=("Arial", 10, "bold"))
    canvas.create_text(705, 100, anchor="w", text="WASD mover | ESPAÇO atacar | E interagir", fill="white", font=("Arial", 9))
    canvas.create_text(705, 121, anchor="w", text="F comer | G beber | C fogueira (3 mad)", fill="white", font=("Arial", 9))
    canvas.create_text(705, 142, anchor="w", text="R chamar helicóptero (c/ Caixa-Preta)", fill="white", font=("Arial", 9))
    canvas.create_text(705, 162, anchor="w", text="Ferreiro: 12 ferro + 50 moedas", fill="#ffe08a", font=("Arial", 9, "bold"))

    if estado != "ilha_boss":
        if caixa_preta["encontrada"] and not helicoptero["visivel"]:
            canvas.create_text(500, 24, text="CAIXA-PRETA: encontrada! Pressione [R] para chamar o helicóptero",
                               fill="#fff19b", font=("Arial", 11, "bold"))
        elif helicoptero["visivel"]:
            canvas.create_text(500, 24, text="HELICÓPTERO NA ILHA! Encontre-o e aperte [E]",
                               fill="#ffd166", font=("Arial", 11, "bold"))

    if mensagem and time.perf_counter() < mensagem_ate:
        canvas.create_rectangle(120, ALTURA - 54, 880, ALTURA - 15, fill="#1b241e", outline="#e9e0bd", width=2)
        canvas.create_text(500, ALTURA - 34, text=mensagem, fill="white", font=("Arial", 10, "bold"))

def atualizar_cinematica(dt):
    cinematica["tempo"] += dt
    if cinematica["tempo"] >= cinematica["duracao"]:
        if estado == "cinematica_intro":
            globals()["estado"] = "ilha"
            avisar("Você sobreviveu à queda! Explore a ilha e encontre uma forma de escapar.", 6.0)
        elif estado == "cinematica_saida":
            globals()["estado"] = "vitoria"
        elif estado == "cinematica_liberacao":
            globals()["estado"] = "epilogo_rei"
        elif estado == "cinematica_boss_ilha":
            globals()["estado"] = "ilha_boss"
            avisar("Destrua os 4 OBELISCOS da arena, depois resolva as runas 2 → 3 → 1! Desvie dos orbes!", 7.0)


def desenhar_cinematica_intro():
    canvas.delete("all")
    canvas.configure(bg="#172b3b")
    t = cinematica["tempo"]
    # Céu, nuvens e oceano
    canvas.create_rectangle(0, 0, LARGURA, 410, fill="#6da9c7", outline="")
    canvas.create_rectangle(0, 410, LARGURA, ALTURA, fill="#176b83", outline="")
    for i in range(6):
        cx = (i * 205 + 80 - t * (24 + i * 3)) % 1250 - 100
        cy = 70 + (i % 3) * 75
        canvas.create_oval(cx-55, cy-15, cx+55, cy+18, fill="#eaf4f4", outline="")
        canvas.create_oval(cx-25, cy-30, cx+35, cy+22, fill="#f5fbfa", outline="")
    # Ilha ao fundo
    canvas.create_oval(180, 340, 850, 650, fill="#315e3d", outline="#d2c28a", width=4)
    canvas.create_oval(280, 380, 770, 650, fill="#4e8b4c", outline="")
    canvas.create_polygon(430, 390, 510, 250, 590, 390, fill="#526b55", outline="#344b3b", width=3)
    # Avião inclinando e caindo
    progress = min(1.0, t / 5.8)
    px = 210 + progress * 560
    py = 95 + progress * 270
    tilt = progress * 0.42
    dx, dy = math.cos(tilt), math.sin(tilt)
    canvas.create_oval(px-72, py+34, px+72, py+53, fill="#153746", outline="")
    canvas.create_polygon(px-72*dx, py-72*dy, px+72*dx, py+72*dy,
                          px+54*dx-18*dy, py+54*dy+18*dx,
                          px-58*dx-18*dy, py-58*dy+18*dx,
                          fill="#d9e1e5", outline="#425866", width=3)
    canvas.create_polygon(px-18, py-7, px+8, py-92, px+23, py-86, px+12, py+4,
                          fill="#b8c7d0", outline="#425866", width=2)
    canvas.create_polygon(px+42, py+8, px+82, py-26, px+88, py-18, px+59, py+21,
                          fill="#c4d0d5", outline="#425866", width=2)
    # Fumaça e fogo conforme a queda
    for j in range(5):
        fx = px - 48 - j * 18
        fy = py - 5 - j * 13
        rr = 8 + j * 2
        canvas.create_oval(fx-rr, fy-rr, fx+rr, fy+rr, fill=("#ffcf5a" if j % 2 else "#e76f51"), outline="")
    if t > 5.5:
        canvas.create_oval(560, 445, 700, 520, fill="#e76f51", outline="#ffcf5a", width=4)
        canvas.create_text(630, 480, text="CRASH!", fill="#fff1c1", font=("Arial", 22, "bold"))
    if t < 2.8:
        titulo, subtitulo = "LOST ISLAND", "O voo parecia tranquilo... até a tempestade chegar."
    elif t < 6.0:
        titulo, subtitulo = "EMERGÊNCIA!", "Falha no motor! O avião está perdendo altitude!"
    else:
        titulo, subtitulo = "POUSO FORÇADO", "Você sobreviveu. Agora precisa encontrar um jeito de sair da ilha."
    canvas.create_text(500, 28, text=titulo, fill="#fff2cf", font=("Arial", 25, "bold"))
    canvas.create_text(500, 62, text=subtitulo, fill="white", font=("Arial", 12, "bold"))
    canvas.create_rectangle(360, 615, 640, 628, fill="#29434c", outline="#d6e4e8")
    canvas.create_rectangle(363, 618, 363 + 274 * min(1, t / cinematica["duracao"]), 625, fill="#ffd166", outline="")


def desenhar_cinematica_saida():
    canvas.delete("all")
    canvas.configure(bg="#162b36")
    t = cinematica["tempo"]
    canvas.create_rectangle(0, 0, LARGURA, 390, fill="#e59b62", outline="")
    canvas.create_rectangle(0, 390, LARGURA, ALTURA, fill="#1b6678", outline="")
    # Sol no horizonte e ilha ficando distante
    canvas.create_oval(735, 85, 865, 215, fill="#ffd98a", outline="")
    escala = max(0.12, 1.0 - t / 10.0)
    iw, ih = 600 * escala, 210 * escala
    canvas.create_oval(500-iw/2, 410-ih/2, 500+iw/2, 410+ih/2,
                       fill="#376b45", outline="#d4c28b", width=3)
    # Helicóptero decolando e avançando para a câmera
    lift = min(1.0, t / 4.5)
    hx = 300 + t * 57
    hy = 410 - lift * 230
    size = 0.75 + min(0.35, t * 0.035)
    canvas.create_line(hx-70*size, hy-38*size, hx+70*size, hy-38*size,
                       fill="#f5f7f2", width=4)
    canvas.create_oval(hx-5, hy-43*size, hx+5, hy-33*size, fill="#ffd166", outline="")
    canvas.create_polygon(hx-42*size, hy-20*size, hx+28*size, hy-20*size,
                          hx+45*size, hy+8*size, hx-35*size, hy+8*size,
                          fill="#d94145", outline="#742d32", width=3)
    canvas.create_polygon(hx+28*size, hy-12*size, hx+88*size, hy-22*size,
                          hx+88*size, hy-12*size, hx+28*size, hy-4*size,
                          fill="#d94145", outline="#742d32", width=2)
    canvas.create_line(hx+88*size, hy-25*size, hx+88*size, hy-5*size,
                       fill="#f2f2ed", width=3)
    canvas.create_line(hx-25*size, hy+12*size, hx+30*size, hy+12*size,
                       fill="#343a40", width=4)
    if t < 2.5:
        titulo, subtitulo = "RESGATE!", "Você alcançou o helicóptero. Os rotores começam a girar..."
    elif t < 5.5:
        titulo, subtitulo = "DECOLANDO...", "A ilha está ficando para trás. Você está livre!"
    else:
        titulo, subtitulo = "ADEUS, LOST ISLAND", "O resgate foi concluído. Você conseguiu escapar!"
    canvas.create_text(500, 34, text=titulo, fill="#fff0c2", font=("Arial", 26, "bold"))
    canvas.create_text(500, 72, text=subtitulo, fill="white", font=("Arial", 12, "bold"))
    canvas.create_rectangle(360, 615, 640, 628, fill="#29434c", outline="#d6e4e8")
    canvas.create_rectangle(363, 618, 363 + 274 * min(1, t / cinematica["duracao"]), 625, fill="#ffd166", outline="")

def desenhar_menu():
    canvas.delete("all")
    canvas.configure(bg="#315f38")
    canvas.create_oval(620, -130, 1150, 430, fill="#2c7043", outline="")
    canvas.create_oval(-180, 370, 450, 900, fill="#245d3a", outline="")
    canvas.create_text(500, 105, text="LOST ISLAND", fill="#f5e7bd", font=("Arial", 42, "bold"))
    canvas.create_text(500, 155, text="RPG DE AVENTURA • CIVILIZAÇÃO EXPANDIDA • CASTELO E FERREIRO",
                       fill="#c6e2b8", font=("Arial", 11, "bold"))
    canvas.create_text(500, 225, text="ESCOLHA SUA CLASSE", fill="white", font=("Arial", 17, "bold"))
    y = 270
    for k, v in CLASSES.items():
        canvas.create_text(500, y, text=f"{k} - {v['nome']} | {v['arma']} | {v['bonus']}",
                           fill="#f5e7bd", font=("Arial", 12))
        y += 42
    canvas.create_text(500, 515, text="Explore a ilha, colete ferro e moedas, fabrique sua armadura e enfrente o Lorde no castelo!",
                       fill="#ffd166", font=("Arial", 10, "bold"))
    canvas.create_text(500, 565, text="WASD mover • ESPAÇO atacar • E interagir / forjar / entrar • R helicóptero",
                       fill="#b9d9b2", font=("Arial", 10))
    canvas.create_text(500, 615, text="Pressione 1, 2, 3, 4 ou 5 para começar", fill="#ffe28a", font=("Arial", 15, "bold"))


def desenhar_fim(titulo, subtitulo, cor):
    canvas.delete("all")
    canvas.configure(bg="#14271e")
    canvas.create_text(500, 245, text=titulo, fill=cor, font=("Arial", 38, "bold"))
    canvas.create_text(500, 315, text=subtitulo, fill="white", font=("Arial", 14))
    canvas.create_text(500, 405, text="Pressione ENTER para voltar ao menu.", fill="#c9d9c8", font=("Arial", 12))




def desenhar_cinematica_boss_ilha():
    canvas.delete("all")
    canvas.configure(bg="#100817")
    t = cinematica["tempo"]
    canvas.create_rectangle(0, 0, LARGURA, ALTURA, fill="#100817", outline="")
    # Ruínas e céu sobrenatural
    for i in range(9):
        x = i * 130 - 30
        canvas.create_polygon(x, 480, x + 22, 250 + (i % 3) * 35, x + 55, 480,
                              fill="#24152f", outline="#6d2b83", width=2)
    for i in range(28):
        x = (i * 83 + 37) % LARGURA
        y = (i * 47 + int(t * 18)) % 430
        canvas.create_oval(x-2, y-2, x+2, y+2, fill="#d6a8ff", outline="")
    # Portal se abre e revela o Rei
    pulso = 1 + 0.08 * math.sin(t * 7)
    canvas.create_oval(350, 105, 650, 500, fill="#260b3d", outline="#c77dff", width=8)
    canvas.create_oval(385, 135, 615, 470, fill="#090511", outline="#ff3d81", width=4)
    if t > 1.5:
        bx = 500
        by = 315
        canvas.create_oval(bx-75*pulso, by-100*pulso, bx+75*pulso, by+80*pulso,
                           fill="#170612", outline="#ff245f", width=5)
        canvas.create_polygon(bx-35, by-60, bx-70, by-130, bx-12, by-78,
                              bx+35, by-60, bx+70, by-130, bx+12, by-78,
                              fill="#4b0c37", outline="#ff5ca8", width=3)
        canvas.create_oval(bx-35, by-25, bx-12, by-4, fill="#ff1744", outline="")
        canvas.create_oval(bx+12, by-25, bx+35, by-4, fill="#ff1744", outline="")
    frases = [(0, 2, "VOCÊ ATRAVESSOU O PORTAL PROIBIDO"), (2, 4.5, "O REI DA ILHA DESPERTA..."),
              (4.5, 6.5, "PREPARE-SE PARA A BATALHA FINAL!")]
    frase = next((f for a, b, f in frases if a <= t < b), frases[-1][2])
    canvas.create_text(500, 565, text=frase, fill="#ffe6ff", font=("Arial", 21, "bold"))
    canvas.create_text(500, 610, text="REI DA ILHA — BOSS SECRETO", fill="#ff5ca8", font=("Arial", 13, "bold"))


def desenhar_escolha_recompensa_boss():
    canvas.delete("all")
    canvas.configure(bg="#130d1b")
    canvas.create_rectangle(70, 55, 930, 590, fill="#21152c", outline="#d6a84f", width=4)
    canvas.create_text(500, 112, text="O REI SECRETO FOI DERROTADO!", fill="#ffe08a", font=("Arial", 24, "bold"))
    canvas.create_text(500, 158, text="Duas recompensas. Um destino para a ilha.", fill="white", font=("Arial", 14))
    canvas.create_rectangle(125, 220, 475, 500, fill="#3b1b18", outline="#ff7b00", width=4)
    canvas.create_text(300, 260, text="1 — BAÚ DO FOGO", fill="#ffb347", font=("Arial", 19, "bold"))
    canvas.create_oval(240, 295, 360, 415, fill="#ff6b00", outline="#ffe066", width=5)
    canvas.create_text(300, 445, text="Receba o poder de lançar\nbolas de fogo (tecla Q).", fill="white", font=("Arial", 12), justify="center")
    canvas.create_rectangle(525, 220, 875, 500, fill="#172c35", outline="#80ffdb", width=4)
    canvas.create_text(700, 260, text="2 — COROA DA ILHA", fill="#80ffdb", font=("Arial", 19, "bold"))
    canvas.create_polygon(640, 390, 660, 315, 690, 355, 720, 300, 750, 355, 780, 315, 800, 390,
                          fill="#ffd166", outline="#fff1a8", width=3)
    canvas.create_text(700, 445, text="Torne-se o Rei da Ilha\ne receba 200 moedas.", fill="white", font=("Arial", 12), justify="center")
    canvas.create_text(500, 545, text="PRESSIONE 1 OU 2 PARA ESCOLHER", fill="#ffe08a", font=("Arial", 16, "bold"))


def desenhar_epilogo_boss_ilha():
    canvas.delete("all")
    canvas.configure(bg="#101b24")
    escolha = recompensa_boss.get("escolha")
    if escolha == "fogo":
        titulo, linha = "O PODER DO FOGO É SEU!", "A chama ancestral agora obedece ao seu comando."
    else:
        titulo, linha = "VIDA LONGA AO REI DA ILHA!", "Você uniu a ilha sob uma nova coroa."
    canvas.create_rectangle(80, 90, 920, 555, fill="#1d2b35", outline="#ffd166", width=4)
    canvas.create_text(500, 210, text=titulo, fill="#ffe08a", font=("Arial", 25, "bold"))
    canvas.create_text(500, 285, text=linha, fill="white", font=("Arial", 15))
    canvas.create_text(500, 370, text="ENTER — VOLTAR À ILHA", fill="#80ffdb", font=("Arial", 15, "bold"))


def desenhar_cinematica_liberacao():
    """Cena de vitória: o povo é libertado e coroa o jogador como rei."""
    canvas.delete("all")
    t = cinematica["tempo"]
    canvas.configure(bg="#17243b")

    # Salão do castelo e vitrais
    canvas.create_rectangle(0, 0, LARGURA, 470, fill="#26354f", outline="")
    canvas.create_polygon(0, 0, 180, 0, 250, 470, 0, 470,
                          fill="#344d68", outline="#8b9bb4", width=3)
    canvas.create_polygon(820, 0, 1000, 0, 1000, 470, 750, 470,
                          fill="#344d68", outline="#8b9bb4", width=3)
    for vx in (85, 915):
        canvas.create_oval(vx-38, 75, vx+38, 190, fill="#e7b85c",
                           outline="#fff0b5", width=4)
        canvas.create_line(vx, 80, vx, 185, fill="#fff0b5", width=3)
        canvas.create_line(vx-32, 135, vx+32, 135, fill="#fff0b5", width=3)

    # Tapete real e degraus do trono
    canvas.create_rectangle(360, 250, 640, 520, fill="#8e263b", outline="#e6c77a", width=4)
    canvas.create_rectangle(395, 210, 605, 440, fill="#bd9149", outline="#f8df9b", width=4)
    canvas.create_rectangle(420, 170, 580, 350, fill="#26354f", outline="#e6c77a", width=5)
    canvas.create_polygon(420, 180, 440, 125, 470, 165, 500, 115,
                          530, 165, 560, 125, 580, 180,
                          fill="#d9aa43", outline="#fff0b5", width=4)

    # Aldeões reunidos dos dois lados, com braços erguidos.
    for i in range(5):
        for side in (-1, 1):
            ax = 115 + i * 48 if side == -1 else 885 - i * 48
            ay = 390 + (i % 2) * 24
            canvas.create_oval(ax-12, ay-48, ax+12, ay-24,
                               fill="#e7b98e", outline="#684c3b", width=2)
            canvas.create_rectangle(ax-15, ay-24, ax+15, ay+18,
                                    fill=("#3f9165" if i % 2 else "#4776a8"),
                                    outline="#d7c49a", width=2)
            canvas.create_line(ax-12, ay-17, ax-27, ay-42, fill="#e7b98e", width=5)
            canvas.create_line(ax+12, ay-17, ax+27, ay-42, fill="#e7b98e", width=5)

    # Herói no centro; a coroa aparece a partir do meio da cena.
    canvas.create_oval(465, 355, 535, 375, fill="#101722", outline="")
    canvas.create_rectangle(474, 285, 526, 360, fill="#2e8b57", outline="#f0d28a", width=3)
    canvas.create_oval(480, 245, 520, 292, fill="#e9b98c", outline="#754d32", width=2)
    canvas.create_rectangle(480, 260, 520, 274, fill="#5b3527", outline="")
    if t >= 5.0:
        canvas.create_polygon(480, 246, 484, 224, 495, 238, 500, 216,
                              507, 238, 518, 224, 520, 246,
                              fill="#ffd166", outline="#fff0b5", width=3)
        canvas.create_oval(496, 226, 504, 234, fill="#e63946", outline="")

    if t < 3.0:
        titulo = "O LORDE FOI DERROTADO!"
        subtitulo = "As portas do castelo se abrem... a tirania acabou."
    elif t < 6.0:
        titulo = "A VILA ESTÁ LIVRE!"
        subtitulo = "Os aldeões saem às ruas e agradecem ao seu herói."
    elif t < 9.5:
        titulo = "UMA NOVA ERA COMEÇA"
        subtitulo = "O povo coloca a coroa sobre sua cabeça."
    else:
        titulo = "VIDA LONGA AO REI!"
        subtitulo = "Você libertou a vila. Agora é o REI da civilização!"
    canvas.create_text(500, 42, text=titulo, fill="#ffe08a",
                       font=("Arial", 25, "bold"))
    canvas.create_text(500, 78, text=subtitulo, fill="white",
                       font=("Arial", 12, "bold"))
    canvas.create_text(500, 585, text="LOST ISLAND  •  A LENDA DO NOVO REI",
                       fill="#e8d6a3", font=("Arial", 14, "bold"))
    canvas.create_rectangle(350, 615, 650, 628, fill="#29434c", outline="#d6e4e8")
    canvas.create_rectangle(353, 618, 353 + 294 * min(1, t / cinematica["duracao"]),
                            625, fill="#ffd166", outline="")


def desenhar_epilogo_rei():
    canvas.delete("all")
    canvas.configure(bg="#172b22")
    canvas.create_rectangle(0, 0, LARGURA, 390, fill="#315f43", outline="")
    canvas.create_rectangle(0, 390, LARGURA, ALTURA, fill="#1e3d2c", outline="")
    canvas.create_text(500, 125, text="👑", fill="#ffd166", font=("Arial", 72, "bold"))
    canvas.create_text(500, 245, text="VOCÊ É O REI DA VILA!",
                       fill="#ffe08a", font=("Arial", 34, "bold"))
    canvas.create_text(500, 305, text="O Lorde foi derrotado. A civilização está livre!",
                       fill="white", font=("Arial", 15, "bold"))
    canvas.create_text(500, 365, text="+100 MOEDAS  •  COROA REAL  •  NOVO REINO",
                       fill="#f4d58d", font=("Arial", 13, "bold"))
    canvas.create_text(500, 535, text="Sua história agora é lembrada por todos os aldeões.",
                       fill="#d4e8d5", font=("Arial", 13))
    canvas.create_text(500, 590, text="Pressione ENTER para voltar ao menu.",
                       fill="#ffe08a", font=("Arial", 12, "bold"))


def loop():
    global ultimo_frame
    agora = time.perf_counter()
    dt = agora - ultimo_frame
    if dt < 1.0 / FPS:
        root.after(max(1, int((1.0 / FPS - dt) * 1000)), loop)
        return
    ultimo_frame = agora
    dt = min(dt, 0.04)

    if estado == "menu":
        desenhar_menu()
    elif estado == "cinematica_intro":
        atualizar_cinematica(dt)
        if estado == "cinematica_intro":
            desenhar_cinematica_intro()
    elif estado == "cinematica_saida":
        atualizar_cinematica(dt)
        if estado == "cinematica_saida":
            desenhar_cinematica_saida()
    elif estado == "cinematica_liberacao":
        atualizar_cinematica(dt)
        if estado == "cinematica_liberacao":
            desenhar_cinematica_liberacao()
    elif estado == "cinematica_boss_ilha":
        atualizar_cinematica(dt)
        if estado == "cinematica_boss_ilha":
            desenhar_cinematica_boss_ilha()
    elif estado == "escolha_recompensa_boss":
        desenhar_escolha_recompensa_boss()
    elif estado == "epilogo_boss_ilha":
        desenhar_epilogo_boss_ilha()
    elif estado == "epilogo_rei":
        desenhar_epilogo_rei()
    elif estado == "ilha":
        atualizar(dt)
        if estado == "ilha":
            desenhar_ilha()
        elif estado == "vitoria":
            desenhar_fim("RESGATE CONCLUÍDO!", "Você embarcou no helicóptero e escapou da LOST ISLAND!", "#f3d56b")
        elif estado == "derrota":
            desenhar_fim("FIM DE JOGO", "Você não conseguiu sobreviver desta vez.", "#e96c62")
    elif estado == "ilha_boss":
        atualizar(dt)
        if estado == "ilha_boss":
            desenhar_ilha_boss()
        elif estado == "derrota":
            desenhar_fim("FIM DE JOGO", "O Boss Final da Ilha derrotou você. Tente novamente!", "#e96c62")
    elif estado == "castelo":
        atualizar(dt)
        if estado == "castelo":
            desenhar_castelo_interno()
        elif estado == "derrota":
            desenhar_fim("FIM DE JOGO", "O Lorde do Castelo derrotou você. Tente novamente!", "#e96c62")
    elif estado == "caverna":
        atualizar(dt)
        if estado == "caverna":
            desenhar_caverna()
        elif estado == "derrota":
            desenhar_fim("FIM DE JOGO", "O Guardião derrotou você. Tente novamente!", "#e96c62")
    elif estado == "vitoria":
        desenhar_fim("RESGATE CONCLUÍDO!", "Você embarcou no helicóptero e escapou da LOST ISLAND!", "#f3d56b")
    elif estado == "derrota":
        desenhar_fim("FIM DE JOGO", "Você não conseguiu sobreviver desta vez.", "#e96c62")

    restante = (1.0 / FPS) - (time.perf_counter() - ultimo_frame)
    root.after(max(1, int(restante * 1000)), loop)


def tecla_pressionada(evento):
    global estado
    tecla = evento.keysym
    teclas.add(tecla.lower() if len(tecla) == 1 else tecla)
    t = tecla.lower()

    if estado == "menu":
        iniciar_jogo(t)
        return
    if estado in ("cinematica_intro", "cinematica_saida", "cinematica_liberacao", "cinematica_boss_ilha"):
        return
    if estado == "escolha_recompensa_boss":
        if t in ("1", "2"):
            escolher_recompensa_boss(t)
        return
    if estado == "epilogo_boss_ilha":
        if tecla == "Return":
            estado = "ilha"
        return
    if estado in ("vitoria", "derrota", "epilogo_rei"):
        if tecla == "Return":
            estado = "menu"
        return
    if estado in ("ilha", "caverna", "ilha_boss", "castelo"):
        if dialogo_vila["aberto"]:
            if t in ("1", "2"):
                escolher_dialogo_vila(t)
            return
        if estado == "castelo" and t in ("1", "2", "3"):
            resolver_puzzle_castelo(int(t))
        elif estado == "ilha_boss" and t in ("1", "2", "3"):
            resolver_puzzle_rei(int(t))
        elif t == "q":
            lancar_bola_fogo()
        elif t == "space":
            atacar()
        elif t == "e":
            coletar()
        elif t == "f":
            usar_item("f")
        elif t == "g":
            usar_item("g")
        elif t == "c":
            usar_item("c")
        elif t == "r":
            usar_radio()


def tecla_soltar(evento):
    tecla = evento.keysym
    teclas.discard(tecla.lower() if len(tecla) == 1 else tecla)


root.bind("<KeyPress>", tecla_pressionada)
root.bind("<KeyRelease>", tecla_soltar)
root.focus_force()
desenhar_menu()
root.after(1, loop)
root.mainloop()