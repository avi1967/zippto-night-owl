import streamlit as st, pandas as pd
from ask import chat
st.set_page_config(page_title="Zippto Night Owl",page_icon="🦉",layout="wide")
@st.cache_data
def load():
    d=pd.read_parquet("data/orders_clean.parquet")
    d["week"]=(d.ts-pd.Timestamp("2026-08-03")).dt.days//7+1
    d["band"]=pd.cut(d.hr,[-1,3,5,11,16,21,23],labels=["00-04 night","04-06","06-12","12-17","17-22","22-24"]).astype(str)
    return d
d=load(); st.title("Zippto Night Owl")
def pick(label,col):
    opts=sorted(d[col].unique()); return st.sidebar.multiselect(label,opts,placeholder="All") or opts
f=d[d.city.isin(pick("City","city"))&d.band.isin(pick("Hour band","band"))&d.grp.isin(pick("Experiment group","grp"))]
a,b=st.sidebar.slider("Week (night launch = week 9)",1,16,(9,16)); f=f[f.week.between(a,b)]
if f.empty: st.info("No orders match these filters."); st.stop()
def kpis(g):
    n=g.customer_id.value_counts()
    return {"Orders":len(g),"GMV ₹":g.gmv.sum(),"AOV ₹":g.gmv.mean(),"Margin/order ₹":g.cm.mean(),"Repeat %":100*(n>=2).mean(),"On-time %":100*g.on_time.mean()}
for c,(k,v) in zip(st.columns(6),kpis(f).items()): c.metric(k,f"{v:,.0f}" if k in("Orders","GMV ₹") else f"{v:,.1f}")
st.caption("Margin includes night store cost allocated per order by city. Repeat % = customers with 2+ orders within the selection.")
metric=st.selectbox("Weekly trend",list(kpis(f)))
split=st.radio("Split by",["city","band","grp"],horizontal=True)
st.line_chart(pd.DataFrame([{"week":w,split:s,metric:kpis(g)[metric]} for (w,s),g in f.groupby(["week",split])]),x="week",y=metric,color=split)
st.subheader("Drill down: city → store → orders")
city=st.selectbox("City",sorted(f.city.unique())); c=f[f.city==city]
st.dataframe(pd.DataFrame([{"store":s,**kpis(g)} for s,g in c.groupby("store_id")]).round(1),hide_index=True)
store=st.selectbox("Store",sorted(c.store_id.unique()))
st.dataframe(c[c.store_id==store][["order_id","ts","grp","gmv","discount","delivery_fee","refund","cm","on_time"]].sort_values("ts",ascending=False).head(500),hide_index=True)
st.subheader("Experiment (since launch, unfiltered)")
st.dataframe(pd.read_csv("data/experiment_results.csv").round(4),hide_index=True)
w=pd.read_csv("data/weekly_lift.csv"); st.caption("Weekly night-order lift of free delivery, %"); st.line_chart(w,x="week",y="lift")
st.subheader("Night demand forecast, next 4 weeks")
st.line_chart(pd.read_csv("data/forecast.csv",parse_dates=["date"]),x="date",y=["forecast","lo","hi"])
st.subheader("Do night users order more during the day?")
users=pd.read_csv("data/experiment_assignment.csv").customer_id
night=set(d[d.post&d.is_night].customer_id)
day=d[~d.is_night]
t=pd.DataFrame({"before":day[~day.post].customer_id.value_counts(),"after":day[day.post].customer_id.value_counts()}).reindex(users).fillna(0)/8
t["customers"]=t.index.map(lambda c:"Ordered at night" if c in night else "Did not")
st.dataframe(t.groupby("customers")[["before","after"]].mean().round(3))
st.caption("Day orders per customer per week, 8 weeks before and after launch. No meaningful change; observational comparison.")
chat(d)
