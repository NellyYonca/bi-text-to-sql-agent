"""UI Streamlit del agente de BI text-to-SQL."""
import streamlit as st

from src.agent import ask

st.set_page_config(page_title="Agente de BI text-to-SQL", page_icon="🤖")
st.title("🤖 Agente de BI text-to-SQL")
st.caption("Preguntas de negocio en español sobre datos sintéticos de seguros. "
           "Portafolio de Nallely Yonca.")

examples = [
    "¿Cuál fue la prima emitida por ramo en 2025?",
    "Muéstrame los 5 agentes con mayor prima en 2025",
    "¿Cuál es la siniestralidad por región?",
    "¿Cuántas pólizas activas hay por canal de venta?",
    "Prima por mes en 2025",
]
question = st.text_input("Tu pregunta", value=examples[0])
st.write("Ejemplos:", " · ".join(examples))

if st.button("Preguntar") and question:
    try:
        answer = ask(question)
    except ValueError as exc:
        st.warning(str(exc))
    else:
        st.success(answer.explanation)
        rows = [dict(zip(answer.columns, row)) for row in answer.rows]
        st.dataframe(rows, use_container_width=True)
        if len(answer.columns) >= 2 and all(
            isinstance(r[answer.columns[1]], (int, float)) for r in rows
        ):
            st.bar_chart(rows, x=answer.columns[0], y=answer.columns[1])
        with st.expander("SQL generado (validado, solo lectura)"):
            st.code(answer.sql, language="sql")
