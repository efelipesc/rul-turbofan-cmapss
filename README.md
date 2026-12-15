# Previsão da vida útil restante (RUL) de motores turbofan — NASA C-MAPSS

Modelo de deep learning que estima quantos ciclos de voo um motor ainda aguenta antes de falhar, a partir das leituras dos sensores. Inclui um painel em Streamlit que transforma a previsão em alerta de manutenção.

Projeto da disciplina **PPGTI3003 — Aprendizagem Profunda** (PPgTI/IMD-UFRN), Prof. Josenalde Oliveira.
Autores: **Ewerton Felipe de Souza Cordeiro** e **Maria Jamilli Lemos de Macedo**.

[Abrir o notebook no Colab](https://colab.research.google.com/drive/1kQSMl7l9a4mSfZJvg6iX-zgICM3BDG9U?usp=sharing)

---

## O problema

Em manutenção preditiva, a pergunta é: **quantos ciclos este motor ainda aguenta?** Errar para mais (prever mais vida do que o motor tem) significa falha sem aviso. Errar para menos significa manutenção antes da hora. Por isso, além do erro médio, o projeto avalia o score assimétrico da NASA, que pune mais a previsão tardia.

## Dados

NASA C-MAPSS: simulações de motores turbofan rodando até a falha, com 21 sensores e 3 configurações operacionais por ciclo.

- Os **4 subconjuntos** (FD001 a FD004) foram unificados: **709 motores de treino** e **707 de teste**.
- FD002 e FD004 operam em 6 condições diferentes; FD003 e FD004 têm 2 modos de falha.

## O que foi feito

**Curadoria dos dados**
- Recuperação dos 6 regimes operacionais por K-Means, com k = 6 confirmado por cotovelo e silhouette (0,9997).
- Normalização de cada sensor dentro do seu regime, com estatísticas calculadas só no treino.
- Seleção de 14 dos 21 sensores: 7 descartados por não variarem dentro do regime ou variarem só no nível da resolução do instrumento.
- Alvo de treino limitado a 125 ciclos; avaliação feita contra a RUL verdadeira, sem limite.

**Modelagem** (NeuralForecast)
- **NBEATSx** treinado do zero, com janela de 550 ciclos, sensores como covariáveis e o modo de falha como atributo estático.
- Busca de hiperparâmetros com **Optuna** (AutoNBEATSx).
- Comparação com **LSTM** (AutoLSTM), o modelo de referência da literatura para essa tarefa, nos mesmos dados.
- Teste automático de vazamento: o notebook para se a previsão mudar quando a RUL do histórico é trocada por valores sem sentido.
- Importância dos sensores por permutação.

## Resultados

Conjunto de teste completo (707 motores), comparado com a RUL verdadeira:

| Modelo | RMSE | MAE | Score NASA |
|---|---|---|---|
| Baseline (vida média do treino) | 48,68 | 38,61 | 3.109.815,87 |
| AutoLSTM (Optuna) | 25,88 | 18,40 | 17.430,85 |
| NBEATSx (manual) | 23,54 | 16,15 | 151.922,53 |
| **AutoNBEATSx (Optuna)** | **21,06** | **13,37** | **7.789,30** |

RMSE e MAE em ciclos. Menor é melhor em todas as colunas.

Melhor modelo (AutoNBEATSx) por subconjunto:

| Subconjunto | Motores | RMSE | MAE |
|---|---|---|---|
| FD001 | 100 | 12,35 | 8,81 |
| FD002 | 259 | 23,30 | 14,66 |
| FD003 | 100 | 12,36 | 8,88 |
| FD004 | 248 | 23,95 | 15,66 |

Na faixa crítica (motores a menos de 25 ciclos da falha), o RMSE do AutoNBEATSx é de **4,55 ciclos**.

## Painel de manutenção

O `app_painel_manutencao.py` é um painel em Streamlit que usa as previsões do AutoNBEATSx. Você escolhe o limiar de alerta (em ciclos) e o painel mostra quantos motores seriam alertados, quantos alarmes seriam falsos e quantos motores falhariam sem aviso, além da curva de revocação e precisão para cada limiar.

<!-- Coloque aqui um print do painel: ![Painel](painel.png) -->

## Como rodar

**Notebook:** abra o link do Colab acima. Ele baixa o C-MAPSS, confere a integridade dos 12 arquivos e instala as dependências (`neuralforecast`, `optuna`).

**Painel:** o painel lê o arquivo `tabela_auditoria_rul_AutoNBEATSx.csv`, gerado pelo notebook. Coloque esse arquivo na mesma pasta do app e rode:

```bash
pip install streamlit pandas
streamlit run app_painel_manutencao.py
```

## Estrutura

| Arquivo | Conteúdo |
|---|---|
| `Deep_RUL_v3.ipynb` | Notebook completo: curadoria, modelagem, avaliação e artefatos |
| `app_painel_manutencao.py` | Painel de alerta de manutenção (Streamlit) |
| `cmapss_config.json` | Parâmetros da curadoria (sensores mantidos, limite de RUL, semente) |
