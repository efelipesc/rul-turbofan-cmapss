import pandas as pd
import streamlit as st

st.set_page_config(page_title="Painel de Manutenção — RUL", layout="wide")
st.title("Painel de alerta de manutenção")
st.caption("NASA C-MAPSS · previsão de vida útil restante (RUL) · AutoNBEATSx")


@st.cache_data
def carregar():
    return pd.read_csv("tabela_auditoria_rul_AutoNBEATSx.csv")


dados = carregar()

# ---------------------------------------------------------------------------
# Controle principal: o limiar de alerta
# ---------------------------------------------------------------------------
st.sidebar.header("Configuração do alerta")
limiar = st.sidebar.slider(
    "Disparar alerta quando a RUL prevista for menor que (ciclos):",
    min_value=5, max_value=80, value=30, step=5,
)
st.sidebar.caption(
    "Este é o botão de decisão de negócio: menor limiar = menos alarmes falsos, "
    "porém mais risco de motor falhar sem aviso. Maior limiar = o oposto."
)

# Faixas de saude FIXAS, independentes do limiar de alerta escolhido na barra lateral --
# "Saudavel" nunca deveria depender de onde a pessoa arrasta o controle de negocio.
dados["status"] = pd.cut(
    dados["rul_previsto"],
    bins=[-1, 20, 50, float("inf")],
    labels=["Crítico", "Atenção", "Saudável"],
)
CORES_STATUS = {"Crítico": "#B01E1E", "Atenção": "#c8860d", "Saudável": "#0E6E56"}

alertado = dados["rul_previsto"] < limiar
de_fato_critico = dados["rul_verdadeiro"] < limiar
verdadeiro_positivo = int((alertado & de_fato_critico).sum())
falso_positivo = int((alertado & ~de_fato_critico).sum())
falso_negativo = int((~alertado & de_fato_critico).sum())
revocacao = verdadeiro_positivo / max(verdadeiro_positivo + falso_negativo, 1)
precisao = verdadeiro_positivo / max(verdadeiro_positivo + falso_positivo, 1)

# ---------------------------------------------------------------------------
# KPIs no topo
# ---------------------------------------------------------------------------
col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Motores alertados", int(alertado.sum()))
col2.metric("Alertas corretos", verdadeiro_positivo)
col3.metric("Alarmes falsos", falso_positivo)
col4.metric("Falhas sem aviso", falso_negativo, delta_color="inverse")
col5.metric("Revocação / Precisão", f"{revocacao:.0%} / {precisao:.0%}")

if falso_negativo > 0:
    st.error(
        f"⚠ Com este limiar, {falso_negativo} motor(es) falhariam sem nenhum aviso prévio."
    )
else:
    st.success("Com este limiar, nenhum motor de teste falharia sem aviso.")

st.divider()

# ---------------------------------------------------------------------------
# Duas visões: frota (lista) e trade-off do limiar
# ---------------------------------------------------------------------------
aba_frota, aba_limiar = st.tabs(["🚦 Frota agora", "📈 Ajuste de limiar"])

with aba_frota:
    st.subheader("Motores em alerta, do mais crítico ao menos crítico")
    st.info(
        f"Limiar de alerta atual: **{limiar} ciclos** (ajuste na barra lateral e a tabela abaixo "
        "reage na hora). A coluna 'status' é uma faixa de saúde fixa, só para referência "
        "(Crítico < 20 · Atenção 20–50 · Saudável > 50) — ela não muda com o limiar."
    )

    mostrar_apenas_alertados = st.checkbox("Mostrar só os motores alertados pelo limiar atual", value=True)
    visao = dados[dados["rul_previsto"] < limiar] if mostrar_apenas_alertados else dados
    visao = visao.sort_values("rul_previsto")

    st.caption(f"{len(visao)} motor(es) exibido(s) para o limiar de {limiar} ciclos.")

    st.dataframe(
        visao[["unique_id", "status", "rul_previsto", "rul_verdadeiro", "erro_assinado", "tipo"]]
        .rename(columns={
            "unique_id": "Motor", "rul_previsto": "RUL prevista", "rul_verdadeiro": "RUL real",
            "erro_assinado": "Erro (prev. − real)", "tipo": "Tipo de erro",
        }),
        hide_index=True, use_container_width=True, height=420,
    )

    st.caption(
        "RUL real e o tipo de erro só aparecem aqui porque estamos validando com dados de teste "
        "conhecidos. Num sistema em produção, a coluna 'RUL real' não existiria ainda — "
        "é exatamente essa incerteza que o alerta tenta antecipar."
    )

with aba_limiar:
    st.subheader("Como o limiar muda o resultado, para todos os valores de uma vez")

    linhas = []
    for l in range(5, 81, 5):
        al = dados["rul_previsto"] < l
        dc = dados["rul_verdadeiro"] < l
        vp = int((al & dc).sum())
        fp = int((al & ~dc).sum())
        fn = int((~al & dc).sum())
        linhas.append({
            "Limiar": l, "Alertados": int(al.sum()), "Corretos": vp, "Falsos": fp,
            "Sem aviso": fn, "Revocação": vp / max(vp + fn, 1), "Precisão": vp / max(vp + fp, 1),
        })
    tabela_limiares = pd.DataFrame(linhas)

    st.line_chart(tabela_limiares.set_index("Limiar")[["Revocação", "Precisão"]])
    st.dataframe(tabela_limiares, hide_index=True, use_container_width=True)

    st.caption(
        f"A linha vertical do limiar escolhido na barra lateral ({limiar} ciclos) corresponde "
        "à linha destacada acima. Revocação alta significa poucos motores escapando sem aviso; "
        "precisão alta significa poucos alarmes falsos — normalmente não dá para maximizar as duas ao mesmo tempo."
    )
