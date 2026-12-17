"""Núcleo do projeto: STFT, chroma (matriz P), casamento e banco de trilhas."""
import os, sys, glob, shutil, subprocess
import numpy as np
from scipy.io import wavfile

FS, N, HOP = 11025, 4096, 2048
FMIN, FMAX = 100.0, 4000.0
NOTAS = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
EXTS = ('.mp3', '.wav', '.flac', '.m4a', '.ogg', '.mp4', '.mkv', '.avi', '.webm')


# ---------- conversão e leitura ----------
def ffmpeg_ok():
    return shutil.which('ffmpeg') is not None


def converter_arquivo(origem, destino):
    """Qualquer áudio/vídeo -> WAV mono 11025 Hz (o ffmpeg filtra antes de reduzir: sem aliasing)."""
    os.makedirs(os.path.dirname(destino) or '.', exist_ok=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', origem,
                    '-vn', '-ac', '1', '-ar', str(FS), destino],
                   check=True, capture_output=True)


def ler_audio(caminho):
    fs, y = wavfile.read(caminho)
    assert fs == FS, f'{caminho}: fs={fs}'
    if y.ndim > 1:
        y = y[:, 0]
    if y.dtype.kind == 'i':
        y = y / np.iinfo(y.dtype).max
    return y.astype(np.float32)


# ---------- Fourier ----------
def espectrograma(x):
    assert len(x) >= N, 'áudio curto demais'
    nf = 1 + (len(x) - N) // HOP
    idx = np.arange(N)[None, :] + HOP * np.arange(nf)[:, None]
    seg = x[idx].astype(np.float64) * np.hanning(N)
    X = np.abs(np.fft.rfft(seg, axis=1))
    return X[:, 1:N // 2 + 1].T                # (N/2) x nf


# ---------- matriz P e chroma ----------
def matriz_P():
    nbins = N // 2
    P = np.zeros((12, nbins))
    for k in range(1, nbins + 1):
        f = k * FS / N
        if FMIN <= f <= FMAX:
            m = 69 + 12 * np.log2(f / 440)
            P[int(np.round(m)) % 12, k - 1] = 1
    return P


P = matriz_P()


def normalizar_colunas(C):
    n = np.linalg.norm(C, axis=0, keepdims=True)
    return np.where(n > 1e-8, C / np.maximum(n, 1e-8), 0.0)


def chroma(x):
    S = espectrograma(x)
    S = S / (S.max() + 1e-12)
    S = np.log1p(100 * S)
    C = P @ S
    C = C - C.mean(axis=0, keepdims=True)
    return normalizar_colunas(C)


# ---------- casamento ----------
def pontuar(Q, D):
    Tq, Td = Q.shape[1], D.shape[1]
    if Tq > Td:
        return -np.inf, 0
    M = Q.T @ D
    scores = np.array([np.trace(M[:, t:t + Tq]) for t in range(Td - Tq + 1)])
    t = int(scores.argmax())
    return float(scores[t] / Tq), t


def identificar(Q, chromas):
    res = [(nome, *pontuar(Q, D)) for nome, D in chromas.items()]
    return sorted(res, key=lambda r: r[1], reverse=True)


# ---------- banco ----------
def carregar_banco(pasta, cache):
    """Converte (se preciso) e calcula o chroma de cada faixa. Devolve dict nome -> info."""
    banco = {}
    arquivos = sorted(f for f in glob.glob(os.path.join(pasta, '*'))
                      if f.lower().endswith(EXTS))
    for arq in arquivos:
        nome = os.path.splitext(os.path.basename(arq))[0]
        wav = os.path.join(cache, nome + '.wav')
        if not os.path.exists(wav) or os.path.getmtime(wav) < os.path.getmtime(arq):
            converter_arquivo(arq, wav)
        x = ler_audio(wav)
        banco[nome] = {'audio': x, 'chroma': chroma(x), 'arquivo': arq}
    return banco


def salvar_banco_npz(banco, caminho='banco.npz'):
    """Guarda só os chromas (12 x frames): não dá para reconstruir o áudio a partir deles."""
    np.savez_compressed(caminho, **{n: b['chroma'].astype(np.float32) for n, b in banco.items()})


def carregar_banco_npz(caminho='banco.npz'):
    d = np.load(caminho)
    return {n: {'audio': None, 'chroma': d[n].astype(np.float64), 'arquivo': None} for n in d.files}


if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'exportar':
    b = carregar_banco('trilhas_originais', 'cache')
    salvar_banco_npz(b)
    print(f'banco.npz salvo com {len(b)} faixas.')
