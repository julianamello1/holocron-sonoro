# Holocron Sonoro: identificando trilhas de Star Wars em cenas

Programa que recebe o áudio de uma cena e descobre **qual faixa da trilha sonora está tocando ao fundo** e **em que ponto da faixa a cena se encaixa**. Feito como trabalho final da disciplina de Computação Científica e Análise de Dados (UFRJ).

A matemática é álgebra linear do começo ao fim: áudio como vetor, transformada de Fourier, multiplicação de matrizes, produto interno e decomposição em valores singulares (SVD).

> **Projeto acadêmico e não oficial.** Star Wars é marca da Lucasfilm/Disney. Este repositório **não contém áudios nem trechos de filmes**: você usa as suas próprias cópias das faixas e das cenas.

![Aplicação](docs/img/app.png)

## Sumário

- [A ideia](#a-ideia)
- [Como funciona](#como-funciona)
- [O SVD](#o-svd-análise-complementar)
- [Estrutura do repositório](#estrutura-do-repositório)
- [Como usar na sua máquina](#como-usar-na-sua-máquina)
- [Avaliação e resultados](#avaliação-e-resultados)
- [Limitações](#limitações)
- [Tecnologias](#tecnologias)
- [Relação com a disciplina](#relação-com-a-disciplina)

## A ideia

O áudio bruto é uma lista enorme de números, e duas listas não se comparam diretamente: duas gravações da mesma música, com volume ou mixagem um pouco diferentes, ficam muito diferentes número por número.

A solução é transformar cada áudio em uma **impressão digital de 12 números por instante**, um para cada nota musical (dó, dó#, ré...). Depois, a impressão da cena **desliza** ao longo da impressão de cada faixa do banco, e a posição em que elas mais se parecem diz qual é a música e onde a cena começa.

## Como funciona

![O caminho em 5 passos](docs/img/1_caminho_5_passos.png)

O processo tem cinco passos:

1. **Áudio vira vetor.** O som é medido 11 025 vezes por segundo, e cada medida é uma amostra.
2. **Fourier em janelas (STFT).** Janelas de 4096 amostras, com janela de Hann e 50% de sobreposição, passam pela FFT e geram o espectrograma `S`.
3. **Chroma.** Uma matriz `P` agrupa as frequências em 12 notas: `C = P · S`.
4. **Similaridade.** O produto interno entre os frames da cena e os da faixa gera `M = Qᵀ · D`.
5. **Busca.** Soma-se a diagonal de `M` para cada deslocamento possível. O maior valor dá o **score** e o **ponto da faixa**.

### Parâmetros

| Parâmetro | Valor | Por quê |
|---|---|---|
| `FS` (taxa de amostragem) | 11 025 Hz | Nyquist: precisa ser mais que o dobro de 4000 Hz. É 44 100 ÷ 4, com folga |
| `N` (janela) | 4096 amostras (≈ 0,37 s) | bins de 2,69 Hz, que separam as notas graves |
| `HOP` (passo) | 2048 amostras (≈ 0,19 s) | 50% de sobreposição, que compensa as pontas da janela de Hann |
| faixa do chroma | 100 a 4000 Hz | região das notas musicais |

### Os 5 passos em detalhe

**Amostragem e Nyquist.** Pelo teorema de Nyquist–Shannon, com taxa `FS` só se representam frequências até `FS/2` (aqui, 5512 Hz). Uma frequência acima disso se disfarça de `FS − f` (aliasing). Por isso o `ffmpeg` aplica um filtro passa-baixa antes de reduzir a taxa, e converte para mono.

**Espectrograma.** A FFT de uma janela diz quanta energia existe em cada **bin** (faixa de frequência de 2,69 Hz; o bin `k` fica em `f = k·FS/N`). O espectrograma `S` empilha o resultado de cada janela como uma coluna: linhas são frequências e colunas são instantes.

![Fourier em janelas](docs/img/4_fourier_espectrograma.png)

**Chroma.** A matriz `P` (12 × 2048) tem 0 e 1 e rotula cada bin com uma nota: `m = 69 + 12·log2(f/440)`, `nota = round(m) mod 12`. O resto da divisão por 12 junta todas as oitavas. Depois do produto `C = P·S`, aplicam-se log, centralização (média das 12 notas em cada instante) e normalização (comprimento 1 por coluna).

![Matriz Chroma](docs/img/5_matriz_chroma.png)

**Similaridade e busca.** Com colunas de comprimento 1, o produto interno é o cosseno entre dois frames. O score é a média do cosseno ao longo da melhor diagonal, e o ponto é `τ · HOP / FS` segundos.

![Similaridade e diagonal (matriz M)](docs/img/6_similaridade_diagonal.png)

### Dicionário das matrizes

| Nome | Forma | O que é |
|---|---|---|
| `x` | vetor de amostras | o áudio |
| `S` | 2048 × nframes | espectrograma: linhas = bins, colunas = janelas |
| `P` | 12 × 2048 | rótulo fixo de cada bin com uma nota (0 ou 1) |
| `C` | 12 × nframes | chroma: linhas = notas, colunas = frames |
| `Q`, `D` | 12 × frames | chroma da cena e chroma de uma faixa |
| `M` | Tq × Td | similaridade entre cada frame da cena e cada frame da faixa |

## O SVD (análise complementar)

O SVD **não faz parte da identificação** e **não está no app**. Ele é uma análise feita no notebook para responder: *as 12 dimensões do chroma são todas necessárias, ou poucas combinações de notas bastam para identificar a faixa?*

- Junta-se o chroma de todas as faixas em `Call` (12 × total de frames) e fatora-se `Call = U Σ Vᵀ`.
- As colunas de `U` são os **eixos** (receitas de 12 pesos, um por nota), e `Σ` dá o peso de cada um.
- Mantém-se `k` eixos: `Uk` são as `k` primeiras colunas de `U`, e `Y = Ukᵀ · D` dá as **coordenadas** de cada frame (a mesma `Uk` é usada na cena).
- Como o chroma é centralizado, as 12 notas somam zero em cada instante: o posto é no máximo 11, então `k` vai de 1 a 11.
- O experimento mede a acurácia para cada `k`, e a escolha de `k` segue o critério do cotovelo.


## Estrutura do repositório

```
.
├── app.py                  # interface web (Streamlit)
├── core.py                 # motor: STFT, chroma, similaridade, banco
├── requirements.txt        # dependências Python
├── packages.txt            # dependência de sistema (ffmpeg), para deploy
├── .streamlit/config.toml  # tema da aplicação
├── notebooks/              # notebook explicado, célula por célula, linha por linha
├── docs/img/               # imagens usadas neste README
├── trilhas_originais/                # (vazia) coloque aqui as suas faixas

```

O `core.py` é o motor (sem interface) e o `app.py` chama as suas funções. O notebook contém os experimentos de acurácia por ruído, o SVD e a avaliação com cenas reais, que o app não faz.

## Como usar na sua máquina

### Requisitos

- **Python 3.10 ou superior**
- **ffmpeg** instalado e disponível no terminal (`ffmpeg -version` deve funcionar)
  - Windows: `winget install Gyan.FFmpeg`
  - Linux/WSL: `sudo apt install ffmpeg`
  - macOS: `brew install ffmpeg`

### Instalação

```bash
git clone [LINK_DO_REPOSITÓRIO]
cd NOME_DO_REPOSITORIO

python -m venv .venv
# Windows (PowerShell):  .venv\Scripts\Activate.ps1
# Linux/macOS/WSL:       source .venv/bin/activate

pip install -r requirements.txt ipykernel
```

### 1. Prepare o banco de trilhas

Coloque os arquivos de áudio das faixas na pasta `trilhas_originais/` (mp3, wav, flac, m4a, ogg, mp4, mkv ou avi). **Uma música por arquivo, inteira**, com nomes curtos, sem espaços e sem `__`:

```
trilhas/imperial_march.mp3
trilhas/main_title.mp3
```

O nome do arquivo (sem a extensão) é o nome da faixa mostrado no resultado. O nome da pasta é definido por `PASTA_TRILHAS` no início do `app.py`.

### 2. Rode a aplicação

```bash
streamlit run app.py
```

O navegador abre em `http://localhost:8501`. Na primeira vez, o app converte as faixas com o ffmpeg e calcula o chroma de cada uma (as cópias convertidas ficam em `cache/`); nas seguintes, abre bem mais rápido.

- **Aba Identificar:** arraste o áudio ou vídeo de uma cena (de 15 a 30 s funciona melhor). O app mostra o tema identificado, o ponto da faixa, o score, a margem sobre o 2º lugar, o ranking e, no expansor, o chroma da cena e a matriz `M`.
- **"Teste com trecho do banco":** sorteia um trecho de uma faixa, com ruído ajustável, e serve para demonstrar sem precisar de cenas.
- **Aba Holocron:** lista as faixas e mostra o chroma de cada uma.

![Primeira tela, comparação com faixa do banco](docs/img/7_app2.png)

![Segunda tela, banco de faixas](docs/img/8_app3.png)

![Segunda tela, exemplo de chroma de faixa](docs/img/9_app3.png)

![Terceira tela, "Como funciona"](docs/img/10_app4.png)

![Terceira tela, breve explicação](docs/img/11_app4.png)

Se você adicionar faixas com o app aberto, pare-o (`Ctrl+C`) e rode de novo, porque o banco fica guardado em memória.

### 3. Rode os experimentos (notebook)

Abra o notebook em `notebooks/` no Google Colab ou no VS Code/Jupyter. Para avaliar cenas reais, nomeie cada arquivo como `NOME_DA_FAIXA__descricao`:

```
cenas_originais/imperial_march__vader_chega.mp4
```

A parte antes do `__` precisa ser **idêntica** ao nome da faixa, porque é assim que o notebook sabe a resposta certa e calcula a acurácia. Os caminhos são definidos na primeira célula (`BASE`, `DIR_*`). O notebook traz a acurácia por nível de ruído, o experimento com SVD e a avaliação das cenas reais.

### Publicar sem os áudios (opcional)

```bash
python core.py exportar
```

Gera `banco.npz`, que guarda só as matrizes de chroma (12 notas por frame) e não permite reconstruir a música. O app usa esse arquivo se a pasta de faixas estiver vazia (sem os players de áudio e sem o modo de teste). O comando lê a pasta definida na última linha do `core.py`.

## Avaliação e resultados

O projeto usa dois tipos de teste:

- **Cenas sintéticas:** trechos recortados das próprias faixas, com ruído branco somado em níveis de SNR de 20 dB a −5 dB. Têm gabarito, validam o código e medem a robustez ao ruído, mas são mais fáceis que a realidade (um teto otimista).
- **Cenas reais:** recortes de filmes, nomeados com o gabarito. Medem o desempenho no problema de verdade.

As métricas são **top-1** (a faixa certa em 1º) e **top-3** (entre as três primeiras), comparadas com o acaso (`1/n` e `3/n` para `n` faixas).

Exemplo de resultado (com cena real):

Cena: Anakin's betrayal, The Jedi Purge
  1. anakins_betrayl                score 0.866 | começa em ~19.5 s da faixa
  2. duel_of_the_fates              score 0.471 | começa em ~130.4 s da faixa
  3. yodas_theme                    score 0.444 | começa em ~82.3 s da faixa


## Limitações

- **Conjunto fechado:** o método sempre devolve a faixa de maior score, mesmo quando a música da cena não está no banco.
- **Temas repetidos:** trilhas de filme reaproveitam temas, então uma cena pode casar com mais de uma faixa.
- **Versão da gravação:** a música do filme pode ser diferente da faixa do álbum.
- **Diálogo e efeitos** cobrindo a música reduzem a acurácia.
- **Tom e andamento:** o método supõe o mesmo tom e o mesmo andamento.
- **Silêncio:** frames sem energia viram colunas zero no chroma e aparecem como linhas uniformes em `M`, e o score fica abaixo de 1 mesmo com o áudio idêntico.
- **O chroma ignora ritmo e timbre.**

![Silêncio no chroma](docs/img/8_silencio_linhas_uniformes.png)

*(Figuras ilustrativas geradas com música sintética.)*

**Ideias para continuar:** comparar com as 12 rotações do chroma (robustez ao tom), alinhamento temporal (DTW) para variações de andamento, um limiar de score e margem para declarar resultado incerto, e NMF para separar música de diálogo.

## Tecnologias

Python · NumPy (vetores, matrizes e FFT) · SciPy (leitura de WAV) · Matplotlib (gráficos) · ffmpeg (conversão e filtro anti-aliasing) · Streamlit (aplicação web) · Google Colab / Jupyter (notebook) · Claude

## Relação com a disciplina

| Conceito da disciplina | Onde aparece |
|---|---|
| Dados como tipos e troca de tipos | áudio → vetor → espectrograma → chroma |
| Matriz de Fourier e mudança de base | a FFT de cada janela |
| Modelo linear `A = B·C` | `C = P·S` e `Y = Ukᵀ·D` |
| Produto interno / similaridade | `M = Qᵀ·D` |
| Busca dentro de um áudio (convolução/correlação) | soma das diagonais de `M` |
| SVD, posto e aproximação de posto baixo | experimento do SVD sobre o chroma |

