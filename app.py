import io, os, tempfile
import numpy as np
import streamlit as st
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.io import wavfile

import core
from core import FS, N, HOP, NOTAS

st.set_page_config(page_title='Holocron Sonoro', page_icon='🛰️', layout='wide')

# ------------------------------------------------------------------ tema
TIE_SVG = """
<svg viewBox="0 0 120 100" xmlns="http://www.w3.org/2000/svg">
 <g fill="#12162a" stroke="#9aa3c7" stroke-width="2" stroke-linejoin="round">
  <polygon points="22,0 40,24 40,76 22,100 4,76 4,24"/>
  <polygon points="98,0 116,24 116,76 98,100 80,76 80,24"/>
  <line x1="40" y1="50" x2="52" y2="50"/><line x1="80" y1="50" x2="68" y2="50"/>
  <circle cx="60" cy="50" r="15" fill="#1b2140"/>
 </g>
 <g stroke="#566090" stroke-width="1.2" fill="none">
  <line x1="22" y1="50" x2="22" y2="0"/><line x1="22" y1="50" x2="22" y2="100"/>
  <line x1="22" y1="50" x2="4" y2="24"/><line x1="22" y1="50" x2="4" y2="76"/>
  <line x1="22" y1="50" x2="40" y2="24"/><line x1="22" y1="50" x2="40" y2="76"/>
  <line x1="98" y1="50" x2="98" y2="0"/><line x1="98" y1="50" x2="98" y2="100"/>
  <line x1="98" y1="50" x2="116" y2="24"/><line x1="98" y1="50" x2="116" y2="76"/>
  <line x1="98" y1="50" x2="80" y2="24"/><line x1="98" y1="50" x2="80" y2="76"/>
  <circle cx="60" cy="50" r="7"/>
 </g>
</svg>
"""

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@500;800&family=News+Cycle:wght@400;700&display=swap');

.stApp {
  background:
    radial-gradient(ellipse at top, #0b1026 0%, #000 70%);
}
/* estrelas piscando (duas camadas) */
.stApp::before, .stApp::after {
  content: ''; position: fixed; inset: 0; pointer-events: none; z-index: 0;
  background-repeat: repeat;
}
.stApp::before {
  background-image:
    radial-gradient(1px 1px at 20px 30px, #fff, transparent),
    radial-gradient(1px 1px at 120px 90px, #cfd8ff, transparent),
    radial-gradient(1.5px 1.5px at 200px 160px, #fff, transparent),
    radial-gradient(1px 1px at 60px 180px, #ffe9a8, transparent);
  background-size: 250px 250px; animation: piscar 4s ease-in-out infinite alternate;
}
.stApp::after {
  background-image:
    radial-gradient(1px 1px at 90px 40px, #fff, transparent),
    radial-gradient(1.5px 1.5px at 170px 130px, #cfd8ff, transparent),
    radial-gradient(1px 1px at 30px 120px, #fff, transparent);
  background-size: 310px 310px; animation: piscar 6s ease-in-out infinite alternate-reverse;
}
@keyframes piscar { from { opacity: .35; } to { opacity: 1; } }

h1, h2, h3 { font-family: 'StarJedi','Orbitron',sans-serif !important; letter-spacing: .08em; color: #FFE81F !important; }
.titulo { font-family:'StarJedi','Orbitron',sans-serif; font-weight:800; font-size:2.6rem; color:#FFE81F;
          letter-spacing:.2em; text-align:center; margin:0; text-shadow:0 0 18px #ffe81f55; }
.sub { text-align:center; color:#9aa3c7; letter-spacing:.3em; font-size:.8rem; margin-bottom:.4rem; }

/* TIE fighters atravessando a tela */
.tie { position: fixed; left: -140px; width: 70px; opacity: .55; pointer-events: none; z-index: 1;
       filter: drop-shadow(0 0 6px #6c7bff55); animation: voar linear infinite; }
.tie.t1 { top: 14%; animation-duration: 34s; }
.tie.t2 { top: 62%; width: 46px; opacity: .35; animation-duration: 52s; animation-delay: -20s; }
@keyframes voar { from { transform: translateX(0) rotate(-4deg); } to { transform: translateX(calc(100vw + 280px)) rotate(4deg); } }

/* sabres de luz como divisores */
.sabre { height: 5px; border-radius: 5px; margin: .8rem auto 1.2rem; width: 62%;
         background: linear-gradient(90deg, transparent, #3aa8ff, #eaf7ff 50%, #3aa8ff, transparent);
         box-shadow: 0 0 10px #3aa8ff, 0 0 26px #1e78ff; }
.sabre.vermelho { background: linear-gradient(90deg, transparent, #ff2a2a, #ffeaea 50%, #ff2a2a, transparent);
                  box-shadow: 0 0 10px #ff2a2a, 0 0 26px #c80000; }

.card { border:1px solid #FFE81F66; border-radius:14px; padding:1.2rem 1.5rem;
        background:linear-gradient(135deg,#0d1224cc,#000000cc); box-shadow:0 0 22px #ffe81f22; }
.card .rot { color:#9aa3c7; font-size:.75rem; letter-spacing:.2em; }
.card .tema { font-family:'StarJedi','Orbitron',sans-serif; color:#FFE81F; font-size:1.9rem; font-weight:800; margin:.2rem 0; }
.card .det { color:#cfd6f5; }

/* texto de abertura rolando em perspectiva */
.crawl-wrap { height: 400px; overflow: hidden; position: relative; background: #000;
              border: 1px solid #FFE81F44; border-radius: 12px; perspective: 340px;
              -webkit-mask-image: linear-gradient(transparent 0%, #000 22%);
              mask-image: linear-gradient(transparent 0%, #000 22%); }
.crawl { position: absolute; top: 100%; left: 14%; right: 14%; text-align: justify; color: #FFE81F;
         font-family: 'News Cycle', 'Franklin Gothic Medium', Arial, sans-serif; font-weight: 700;
         font-size: 1.25rem; line-height: 1.5; transform-origin: 50% 100%;
         animation: rolar 70s linear -10s infinite; font-style: normal; }
.crawl h4 { text-align: center; font-family: 'StarJedi','Orbitron',sans-serif; letter-spacing: .1em; margin: 0 0 1rem; }
@keyframes rolar { from { transform: rotateX(24deg) translateY(0); } to { transform: rotateX(24deg) translateY(-330%); } }

.rodape { text-align:center; color:#566090; font-size:.75rem; letter-spacing:.15em; margin-top:2rem; }
</style>
<div class="tie t1">TIE_AQUI</div>
<div class="tie t2">TIE_AQUI</div>
<div class="titulo">HOLOCRON SONORO</div>
<div class="sub">QUE TEMA TOCA NESTA CENA?.... QUE A FORÇA ESTEJA CONOSCO....</div>
<div class="sabre"></div>
""".replace('TIE_AQUI', TIE_SVG), unsafe_allow_html=True)

PASTA_TRILHAS, PASTA_CACHE = 'trilhas_originais', 'cache'
MIME = {'.mp3': 'audio/mpeg', '.wav': 'audio/wav', '.flac': 'audio/flac',
        '.m4a': 'audio/mp4', '.ogg': 'audio/ogg'}


def bonito(nome):
    return nome.replace('_', ' ').title()


# ------------------------------------------------------------------ banco
@st.cache_resource(show_spinner='Acordando o Holocron… (calculando as trilhas)')
def get_banco():
    if os.path.isdir(PASTA_TRILHAS) and any(f.lower().endswith(core.EXTS) for f in os.listdir(PASTA_TRILHAS)):
        if not core.ffmpeg_ok():
            st.error('ffmpeg não encontrado. Instale-o (veja o tutorial) e reinicie o app.')
            st.stop()
        return core.carregar_banco(PASTA_TRILHAS, PASTA_CACHE)
    if os.path.exists('banco.npz'):
        return core.carregar_banco_npz('banco.npz')
    return {}


banco = get_banco()
if not banco:
    st.warning('Nenhuma trilha encontrada. Coloque os arquivos de áudio na pasta `trilhas_originais/` '
               '(ou um `banco.npz`) e recarregue a página, Padawan.')
    st.stop()

chromas = {n: b['chroma'] for n, b in banco.items()}
tem_audio = all(b['audio'] is not None for b in banco.values())


# ------------------------------------------------------------------ utilidades
def wav_bytes(x):
    buf = io.BytesIO()
    wavfile.write(buf, FS, (np.clip(x, -1, 1) * 32767).astype(np.int16))
    return buf.getvalue()


def ruido(x, snr_db, rng):
    if snr_db is None:
        return x
    ps = np.mean(x.astype(np.float64) ** 2)
    return x + np.sqrt(ps / 10 ** (snr_db / 10)) * rng.standard_normal(len(x)).astype(np.float32)


def fig_escura(w=7, h=3):
    fig, ax = plt.subplots(figsize=(w, h))
    fig.patch.set_alpha(0)
    ax.set_facecolor('#05070f')
    for s in ax.spines.values():
        s.set_color('#444a66')
    ax.tick_params(colors='#9aa3c7')
    ax.xaxis.label.set_color('#9aa3c7'); ax.yaxis.label.set_color('#9aa3c7')
    ax.title.set_color('#FFE81F')
    return fig, ax


def mostrar_resultado(x, rotulo):
    if len(x) < 3 * FS:
        st.warning('Trecho muito curto (menos de 3 s). Use pelo menos 10 s para um bom resultado, Padawan.')
        return
    with st.spinner('Consultando os arquivos Jedi…'):
        Q = core.chroma(x)
        ranking = core.identificar(Q, chromas)
    nome, score, tau = ranking[0]
    margem = score - ranking[1][1] if len(ranking) > 1 else score
    inicio = tau * HOP / FS

    c1, c2 = st.columns([3, 2])
    with c1:
        st.markdown(f"""<div class="card"><div class="rot">TEMA IDENTIFICADO</div>
            <div class="tema">{bonito(nome)}</div>
            <div class="det">Casa a partir de <b>{int(inicio // 60)}:{int(inicio % 60):02d}</b> da faixa
            &nbsp;·&nbsp; score <b>{score:.2f}</b> &nbsp;·&nbsp; margem sobre o 2º lugar <b>{margem:.2f}</b></div></div>""",
                    unsafe_allow_html=True)
        st.caption('Score = correlação média entre os acordes (chroma) da cena e da faixa (1 = idêntico). '
                   'Margem pequena (< 0,05) indica resultado incerto.')
    with c2:
        st.markdown('**Sua cena**')
        st.audio(wav_bytes(x), format='audio/wav')
        arq = banco[nome]['arquivo']
        if arq and os.path.splitext(arq)[1].lower() in MIME:
            st.markdown(f'**{bonito(nome)}** (faixa do banco, no ponto onde casou)')
            with open(arq, 'rb') as f:
                st.audio(f.read(), format=MIME[os.path.splitext(arq)[1].lower()], start_time=int(inicio))

    st.subheader('Ranking')
    top = ranking[:6]
    fig, ax = fig_escura(7, 2.8)
    nomes = [bonito(r[0]) for r in top][::-1]
    vals = [r[1] for r in top][::-1]
    cores = ['#FFE81F' if i == len(vals) - 1 else '#3b4a8a' for i in range(len(vals))]
    ax.barh(nomes, vals, color=cores)
    ax.set_xlabel('score')
    st.pyplot(fig, clear_figure=True)

    with st.expander('Ver a matemática por trás (para o relatório)'):
        a, b = st.columns(2)
        with a:
            fig, ax = fig_escura(5, 3)
            t = np.arange(Q.shape[1]) * HOP / FS
            ax.pcolormesh(t, np.arange(12), Q, shading='auto', cmap='magma')
            ax.set_yticks(np.arange(12)); ax.set_yticklabels(NOTAS)
            ax.set_xlabel('tempo (s)'); ax.set_title('Chroma da cena (12 notas)')
            st.pyplot(fig, clear_figure=True)
        with b:
            D = chromas[nome]
            M = Q.T @ D
            fig, ax = fig_escura(5, 3)
            ax.imshow(M, aspect='auto', origin='lower', cmap='magma')
            ax.set_xlabel('frame da faixa'); ax.set_ylabel('frame da cena')
            ax.set_title("M = QᵀD: a diagonal brilhante é o encaixe")
            st.pyplot(fig, clear_figure=True)


# ------------------------------------------------------------------ abas
aba1, aba2, aba3 = st.tabs(['🎬 Identificar', '📀 Holocron (banco)', '📜 Como funciona'])

with aba1:
    opcoes = ['Enviar uma cena']
    if tem_audio:
        opcoes.append('Teste com trecho do banco')
    modo = st.radio('Entrada', opcoes, horizontal=True)

    if modo == 'Enviar uma cena':
        up = st.file_uploader('Arraste o áudio ou vídeo da cena (10 a 30 s funciona melhor)',
                              type=[e[1:] for e in core.EXTS])
        if up is not None:
            if not core.ffmpeg_ok():
                st.error('ffmpeg não encontrado neste computador.')
            else:
                with tempfile.TemporaryDirectory() as tmp:
                    origem = os.path.join(tmp, 'entrada' + os.path.splitext(up.name)[1])
                    with open(origem, 'wb') as f:
                        f.write(up.getbuffer())
                    destino = os.path.join(tmp, 'cena.wav')
                    try:
                        core.converter_arquivo(origem, destino)
                        x = core.ler_audio(destino)
                    except Exception as e:
                        st.error(f'Não consegui ler esse arquivo: {e}')
                        st.stop()
                mostrar_resultado(x, up.name)
    else:
        c1, c2, c3 = st.columns(3)
        faixa = c1.selectbox('Faixa', list(banco), format_func=bonito)
        dur = c2.slider('Duração do trecho (s)', 8, 30, 15)
        snr = c3.slider('Ruído (SNR em dB; menor = mais ruído)', -5, 30, 10)
        sem_ruido = st.checkbox('Sem ruído', value=False)
        if st.button('🎲 Sortear trecho e identificar'):
            rng = np.random.default_rng()
            xa = banco[faixa]['audio']
            L = dur * FS
            ini = int(rng.integers(0, max(1, len(xa) - L)))
            trecho = xa[ini:ini + L]
            st.session_state['x_teste'] = ruido(trecho, None if sem_ruido else snr, rng)
            st.session_state['verdade'] = (faixa, ini / FS)
        if 'x_teste' in st.session_state:
            vf, vi = st.session_state['verdade']
            st.info(f'Resposta correta: **{bonito(vf)}**, trecho sorteado a partir de {vi:.1f} s.')
            mostrar_resultado(st.session_state['x_teste'], 'teste')

with aba2:
    st.write(f'**{len(banco)} faixas** no banco.')
    linhas = [{'Faixa': bonito(n), 'Duração (s)': round(b['chroma'].shape[1] * HOP / FS),
               'Frames (colunas)': b['chroma'].shape[1]} for n, b in banco.items()]
    st.dataframe(linhas, width='stretch', hide_index=True)
    sel = st.selectbox('Ver o chroma de uma faixa', list(banco), format_func=bonito, key='sel_banco')
    C = chromas[sel]
    fig, ax = fig_escura(10, 3)
    ax.pcolormesh(np.arange(C.shape[1]) * HOP / FS, np.arange(12), C, shading='auto', cmap='magma')
    ax.set_yticks(np.arange(12)); ax.set_yticklabels(NOTAS)
    ax.set_xlabel('tempo (s)'); ax.set_title(f'Chroma: {bonito(sel)}')
    st.pyplot(fig, clear_figure=True)

with aba3:
    st.markdown("""
<div class="crawl-wrap"><div class="crawl">
<h4>EPISÓDIO FINAL<br>O TRABALHO DE COCADA</h4>
<p>Há muito tempo, em um notebook muito, muito distante... uma música ecoava ao fundo de cada cena,
e ninguém sabia dizer qual era.</p>
<p>Armada apenas de álgebra linear, a Transformada de Fourier e um banco de trilhas, uma estudante
de Computação Científica decidiu descobrir qual tema tocava em cada cena.</p>
<p>Qual a ideia deste trabalho?</p>
<p>Fazer um identificador de músicas nas cenas de Star Wars! O banco foi alimentado com algumas trilhas e, quando a aplicação
recebe um trecho de uma cena, ela deve identificar qual dessas trilhas está tocando.</p>
<p>Para teste, há também a opção de fazer a comaparação da trilha com ela mesma, mas adicionando ruído.</p>
</div></div>
<div class="sabre vermelho"></div>
""", unsafe_allow_html=True)
    st.markdown("""
**Do som à resposta, em 5 passos**

1. **Vetorização.** O áudio vira um vetor de amostras: 11025 números por segundo
   (pelo teorema de Nyquist–Shannon, isso representa frequências até 5512 Hz sem aliasing).
2. **Fourier (STFT).** Janelas de 4096 amostras, com janela de Hann e 50% de sobreposição, passam pela FFT.
   O resultado é o **espectrograma** `S`: quanta energia há em cada frequência a cada ~0,19 s.
3. **Chroma.** Uma matriz binária `P` (12 × bins) soma as energias por nota, juntando todas as oitavas:
""")
    st.latex(r'C = P \cdot S \qquad (12 \times \text{frames})')
    st.markdown("""
4. **Similaridade.** Com colunas normalizadas, o produto interno entre dois frames é o cosseno do ângulo entre eles:
""")
    st.latex(r'M = Q^{T} D')
    st.markdown("""
5. **Busca.** A cena `Q` desliza ao longo de cada faixa `D`: para cada deslocamento somamos a diagonal de `M`.
   A faixa com a maior soma é a resposta, e o deslocamento diz **em que ponto da faixa** a cena começa.
""")

st.markdown('<div class="sabre"></div><div class="rodape">PROJETO ACADÊMICO · FÃ-PROJETO NÃO OFICIAL · STAR WARS É MARCA DA LUCASFILM/DISNEY</div>',
            unsafe_allow_html=True)
