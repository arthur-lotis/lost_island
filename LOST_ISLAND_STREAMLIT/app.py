"""LOST ISLAND — versão Streamlit. Mantém a lógica original e troca apenas a janela Tkinter por SVG + controles web."""
import streamlit as st
import streamlit.components.v1 as components
import sys, types, html, math, time
from pathlib import Path
from types import SimpleNamespace

st.set_page_config(page_title='LOST ISLAND', page_icon='🏝️', layout='wide')

class WebCanvas:
    def __init__(self, *a, **kw): self.items=[]; self.width=1000; self.height=650
    def pack(self,*a,**kw): pass
    def configure(self,**kw): pass
    config=configure
    def delete(self,*a): self.items=[]
    def _attrs(self, kw):
        out=[]
        for k,v in kw.items():
            if k in ('fill','outline','width','dash','stipple','smooth','joinstyle','capstyle','start','extent','style','state','tags','activefill','disabledfill'):
                if k=='outline': k='stroke'
                if k=='width': k='stroke-width'
                if k=='fill' and v in ('','None',None): continue
                if k=='outline' and v in ('','None',None): continue
                if k=='dash' or k in ('stipple','smooth','joinstyle','capstyle','start','extent','style','state','tags','activefill','disabledfill'): continue
                out.append(f'{k}="{html.escape(str(v))}"')
        return ' '.join(out)
    def create_rectangle(self,x1,y1,x2,y2,**kw): self.items.append(f'<rect x="{x1}" y="{y1}" width="{x2-x1}" height="{y2-y1}" {self._attrs(kw)}/>')
    def create_oval(self,x1,y1,x2,y2,**kw): self.items.append(f'<ellipse cx="{(x1+x2)/2}" cy="{(y1+y2)/2}" rx="{abs(x2-x1)/2}" ry="{abs(y2-y1)/2}" {self._attrs(kw)}/>')
    def create_line(self,*coords,**kw):
        pts=' '.join(f'{coords[i]},{coords[i+1]}' for i in range(0,len(coords)-1,2)); self.items.append(f'<polyline points="{pts}" fill="none" {self._attrs(kw)}/>')
    def create_polygon(self,*coords,**kw):
        pts=' '.join(f'{coords[i]},{coords[i+1]}' for i in range(0,len(coords)-1,2)); self.items.append(f'<polygon points="{pts}" {self._attrs(kw)}/>')
    def create_text(self,x,y,**kw):
        txt=html.escape(str(kw.pop('text',''))); font=kw.pop('font',('Arial',12)); size=font[1] if isinstance(font,(tuple,list)) and len(font)>1 else 12; weight='bold' if isinstance(font,(tuple,list)) and len(font)>2 and 'bold' in str(font[2]).lower() else 'normal'
        anchor={'center':'middle','w':'start','e':'end'}.get(kw.pop('anchor','center'),'middle')
        self.items.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" dominant-baseline="middle" font-family="Arial,sans-serif" font-size="{size}" font-weight="{weight}" {self._attrs(kw)}>{txt}</text>')
    def create_arc(self,x1,y1,x2,y2,**kw):
        # Representação visual leve dos arcos do Tkinter.
        self.create_oval(x1,y1,x2,y2,**{k:v for k,v in kw.items() if k in ('outline','fill','width')})
    def svg(self): return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 650" width="100%" style="display:block;background:#101b24;border-radius:14px">'+''.join(self.items)+'</svg>'

class DummyRoot:
    def title(self,*a): pass
    def resizable(self,*a): pass
    def bind(self,*a): pass
    def focus_force(self): pass
    def after(self,*a): pass
    def mainloop(self): pass

# Tkinter falso: a lógica do jogo continua sendo a do arquivo original.
tkfake=types.ModuleType('tkinter'); tkfake.Tk=DummyRoot; tkfake.Canvas=WebCanvas
sys.modules['tkinter']=tkfake
ENGINE=Path(__file__).with_name('LOST_ISLAND_REI_SECRETO.py')
if not ENGINE.exists(): ENGINE=Path(__file__).with_name('LOST_ISLAND_REI_SECRETO (1).py')

if 'game_ns' not in st.session_state:
    ns={'__name__':'lost_island_engine','__file__':str(ENGINE)}
    exec(compile(ENGINE.read_text(encoding='utf-8'),str(ENGINE),'exec'),ns)
    st.session_state.game_ns=ns
ns=st.session_state.game_ns
canvas=ns['canvas']; canvas.delete('all')

# UI
st.markdown('''<style>
.stApp{background:linear-gradient(135deg,#071923,#102d36 55%,#182b32);color:#f4f7f8}
.block-container{max-width:1250px;padding-top:1.2rem}
.game-title{font-size:2.25rem;font-weight:900;letter-spacing:.12em;color:#f5d477;text-shadow:0 3px 18px #d18c3866}
.stButton>button{border:1px solid #45616a;background:linear-gradient(135deg,#1b3942,#28515a);color:#fff;border-radius:10px;font-weight:700;min-height:2.6rem}
.stButton>button:hover{border-color:#f5d477;color:#ffe49a}
</style>''',unsafe_allow_html=True)
st.markdown('<div class="game-title">🏝️ LOST ISLAND</div><div style="color:#a9c4c5;margin-bottom:12px">Aventura de sobrevivência • versão web</div>',unsafe_allow_html=True)

# Ações por clique: os comandos chamam as mesmas funções de teclado do jogo original.
def press(key):
    ns['tecla_pressionada'](SimpleNamespace(keysym=key))
    # Cinemáticas avançam até a próxima cena para não depender de um loop permanente no navegador.
    if ns.get('estado') in ('cinematica_intro','cinematica_saida','cinematica_liberacao','cinematica_boss_ilha'):
        ns['atualizar_cinematica'](99.0)
    elif ns.get('estado') in ('ilha','caverna','ilha_boss','castelo'):
        ns['atualizar'](0.22)
    ns['tecla_soltar'](SimpleNamespace(keysym=key))
    canvas.delete('all')
    state=ns.get('estado')
    draw_map={'menu':'desenhar_menu','cinematica_intro':'desenhar_cinematica_intro','cinematica_saida':'desenhar_cinematica_saida','cinematica_liberacao':'desenhar_cinematica_liberacao','cinematica_boss_ilha':'desenhar_cinematica_boss_ilha','escolha_recompensa_boss':'desenhar_escolha_recompensa_boss','epilogo_boss_ilha':'desenhar_epilogo_boss_ilha','epilogo_rei':'desenhar_epilogo_rei','ilha':'desenhar_ilha','ilha_boss':'desenhar_ilha_boss','castelo':'desenhar_castelo_interno','caverna':'desenhar_caverna','vitoria':None,'derrota':None}
    fn=draw_map.get(state)
    if fn: ns[fn]()
    elif state in ('vitoria','derrota'): ns['desenhar_fim']('FIM DE JOGO' if state=='derrota' else 'RESGATE CONCLUÍDO!','Tente novamente.' if state=='derrota' else 'Você escapou da LOST ISLAND!','#e96c62' if state=='derrota' else '#f3d56b')

# Primeiro desenho, sem iniciar automaticamente.
if ns.get('estado')=='menu': ns['desenhar_menu']()
else:
    state=ns.get('estado'); draw={'ilha':'desenhar_ilha','caverna':'desenhar_caverna','ilha_boss':'desenhar_ilha_boss','castelo':'desenhar_castelo_interno','cinematica_intro':'desenhar_cinematica_intro','cinematica_saida':'desenhar_cinematica_saida','cinematica_liberacao':'desenhar_cinematica_liberacao','cinematica_boss_ilha':'desenhar_cinematica_boss_ilha','escolha_recompensa_boss':'desenhar_escolha_recompensa_boss','epilogo_boss_ilha':'desenhar_epilogo_boss_ilha','epilogo_rei':'desenhar_epilogo_rei'}.get(state)
    if draw: ns[draw]()

components.html(canvas.svg(),height=665,scrolling=False)

st.markdown('### Controles')
if ns.get('estado')=='menu':
    st.caption('Escolha sua classe para iniciar a aventura.')
    cols=st.columns(5)
    for i,(k,v) in enumerate(ns['CLASSES'].items()):
        with cols[i]:
            if st.button(f"{k} · {v['nome']}",key='class_'+k,use_container_width=True): press(k); st.rerun()
else:
    cols=st.columns(4)
    for col,key,label in zip(cols,['w','a','s','d'],['⬆️ Cima','⬅️ Esquerda','⬇️ Baixo','➡️ Direita']):
        with col:
            if st.button(label,key='move_'+key,use_container_width=True): press(key); st.rerun()
    cols=st.columns(5)
    for col,key,label in zip(cols,['space','e','f','g','c'],['⚔️ Atacar','E · Interagir','F · Comer','G · Beber','C · Fogueira']):
        with col:
            if st.button(label,key='act_'+key,use_container_width=True): press('space' if key=='space' else key); st.rerun()
    cols=st.columns(4)
    for col,key,label in zip(cols,['q','r','1','2'],['Q · Fogo','R · Helicóptero','1 · Opção 1','2 · Opção 2']):
        with col:
            if st.button(label,key='extra_'+key,use_container_width=True): press(key); st.rerun()
    if ns.get('estado') in ('castelo','ilha_boss'):
        cols=st.columns(3)
        for col,key in zip(cols,['1','2','3']):
            with col:
                if st.button(f'Runa {key}',key='rune_'+key): press(key); st.rerun()
    if st.button('↻ Reiniciar / voltar ao menu',key='restart'):
        ns['estado']='menu'; ns['desenhar_menu'](); st.rerun()

st.markdown('---')
st.caption('Controles adaptados para navegador. A movimentação é por cliques; a lógica, classes, inimigos, chefes, itens, progressão e objetivos vêm do código original.')
