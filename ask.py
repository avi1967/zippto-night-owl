"""Ask the data: question -> SQL (Gemini) -> read-only DuckDB on the cleaned orders."""
import duckdb, requests, streamlit as st

SCHEMA = """DuckDB table o: one row per delivered, cleaned order. Columns: order_id, customer_id, store_id,
city (Bengaluru, Mumbai, Gurugram, Hyderabad), ts (IST timestamp), hr, is_night (00:00-04:00), post (since night launch 2026-09-28),
gmv, discount, delivery_fee, refund, net_revenue, rider, packaging, store_alloc, cm (contribution margin, INR),
on_time (bool), grp (free_delivery or control). Net GMV = sum(gmv-refund)."""
EXAMPLES = {
 "Night vs day margin per order since launch": "SELECT is_night, round(avg(cm),2) margin FROM o WHERE post GROUP BY 1",
 "Night margin by city": "SELECT city, round(avg(cm),2) margin FROM o WHERE post AND is_night GROUP BY 1 ORDER BY 2",
 "Weekly night orders by group": "SELECT date_trunc('week',ts) AS week, grp, count(*) orders FROM o WHERE post AND is_night GROUP BY 1,2 ORDER BY 1,2",
}

def run(df, sql):
    con = duckdb.connect()
    con.register("o", df)
    con.execute("SET enable_external_access=false")  # no file or network access from SQL
    con.execute("SET lock_configuration=true")
    s = con.extract_statements(sql)
    if len(s) != 1 or s[0].type != duckdb.StatementType.SELECT:
        raise ValueError("Only a single SELECT query is allowed.")
    return con.execute(sql).df().head(200)

def to_sql(question, key, model):
    r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": key}, timeout=60,
        json={"contents": [{"parts": [{"text": f"{SCHEMA}\nReply with one SELECT query only, no explanation.\nQuestion: {question}"}]}]})
    r.raise_for_status()
    text = "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"])
    return text.replace("```sql", "").replace("```", "").strip()

def chat(df):
    st.subheader("Ask the data")
    try:
        key, model = st.secrets.get("GEMINI_API_KEY"), st.secrets.get("GEMINI_MODEL", "gemini-3.8-flash")
    except Exception:  # no secrets file
        key, model = None, None
    q = st.selectbox("Try an example", list(EXAMPLES), index=None)
    typed = st.text_input("Or type your own question", disabled=not key, max_chars=300)
    if not key:
        st.caption("Free-text questions need GEMINI_API_KEY in the app secrets. Examples work without it.")
    if not st.button("Ask") or not (typed or q):
        return
    try:
        if typed:
            if st.session_state.get("asked", 0) >= 20:
                st.warning("Question limit reached for this session."); return
            st.session_state.asked = st.session_state.get("asked", 0) + 1
        sql = to_sql(typed, key, model) if typed else EXAMPLES[q]
        st.code(sql, language="sql")
        st.dataframe(run(df, sql), hide_index=True)
        st.caption("Uses all cleaned orders; sidebar filters do not apply. Check the SQL before relying on an answer.")
    except Exception as e:
        st.error(f"Could not answer that ({type(e).__name__}). Try rephrasing.")
