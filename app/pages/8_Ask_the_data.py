import plotly.express as px
import streamlit as st
from lib import setup, db
from chat import PRESETS, api_key, question_to_sql, run

setup("Ask the data", "💬")
key = api_key()
st.caption("Ask a question in plain English. The app writes a read-only SQL query, runs it on the cleaned data and "
           "shows the SQL so you can check it. " + ("Live mode (Claude)." if key else
           "Demo mode: no API key is configured, so pick one of the preset questions."))

if key:
    question = st.text_input("Your question", placeholder="e.g. Which city has the best night margin?")
else:
    question = st.selectbox("Preset question", list(PRESETS))

if question:
    try:
        sql = question_to_sql(question, key) if key else PRESETS[question]
        df = run(db(), sql)
        st.dataframe(df, hide_index=True, use_container_width=True)
        num = df.select_dtypes("number").columns
        if len(df) > 1 and len(num) and len(df.columns) >= 2 and df.columns[0] not in num:
            st.plotly_chart(px.bar(df, x=df.columns[0], y=num[-1]), use_container_width=True)
        with st.expander("SQL used"):
            st.code(sql, language="sql")
        st.caption("AI-written SQL can be wrong. Check the query before trusting the number.")
    except Exception as e:  # show the error, never crash the page
        st.error(f"Couldn't answer that: {e}")
