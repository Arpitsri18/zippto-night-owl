# Zippto Night Owl dashboard (Streamlit). Run: python -m streamlit run dashboard/app_streamlit.py
# Same data and KPI definitions as the SQL pipeline; only the presentation is styled.
import pathlib
import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(page_title='Zippto Night Owl', page_icon='🦉', layout='wide')
P = pathlib.Path(__file__).resolve().parents[1] / 'data' / 'orders_econ.parquet'
NAVY, BLUE, ORANGE, GREEN, GREY = '#1b1f4b', '#4c6ef5', '#ff7a45', '#12b886', '#868e96'
GROUP_COLORS = alt.Scale(domain=['control', 'free_delivery'], range=[BLUE, ORANGE])

st.markdown(f"""
<style>
.block-container {{padding-top: 4rem;}}
.hero {{background: linear-gradient(120deg, {NAVY} 0%, #5f3dc4 100%); color: white; padding: 18px 24px; border-radius: 14px; margin-bottom: 14px;}}
.hero h1 {{margin: 0; font-size: 28px; color: white;}} .hero p {{margin: 4px 0 0; opacity: .85; font-size: 13px;}}
.kpi {{background: white; border-radius: 12px; padding: 12px 14px; border-left: 6px solid var(--c); box-shadow: 0 1px 4px rgba(0,0,0,.12);}}
.kpi span {{font-size: 12px; color: #495057;}} .kpi b {{display: block; font-size: 24px; color: {NAVY}; margin-top: 2px;}}
</style>
<div class="hero"><h1>🦉 Zippto Night Owl</h1>
<p>Delivered orders, 3 Aug to 22 Nov 2026 (IST). Margin = fully loaded contribution margin per delivered order:
22% goods margin on (GMV − discount) + delivery fee − refund reversal − rider − ₹7 packaging − night store cost (₹2,300 per store per night).</p></div>
""", unsafe_allow_html=True)


@st.cache_data
def load():
    d = pd.read_parquet(P)
    d['week'] = pd.to_datetime(d.cal_week).dt.strftime('%Y-%m-%d')
    d['period'] = d.post_launch.map({True: 'Since launch', False: 'Pre-launch'})
    return d


df = load()
sb = st.sidebar
sb.header('Filters')
cities = sb.multiselect('City', sorted(df.city.unique()), sorted(df.city.unique()))
bands = sb.multiselect('Hour band', sorted(df.hour_band.unique()), sorted(df.hour_band.unique()))
groups = sb.multiselect('Experiment group', ['control', 'free_delivery'], ['control', 'free_delivery'])
weeks = sorted(df.week.unique())
w0, w1 = sb.select_slider('Week range (Monday start)', options=weeks, value=(weeks[0], weeks[-1]))
d = df[df.city.isin(cities) & df.hour_band.isin(bands) & df.experiment_group.isin(groups) & df.week.between(w0, w1)]
store = sb.selectbox('Drill into store', ['All'] + sorted(d.store_id.unique()))
if store != 'All':
    d = d[d.store_id == store]
if d.empty:
    st.warning('No orders for this selection.')
    st.stop()


def kpi(col, label, value, color):
    col.markdown(f'<div class="kpi" style="--c:{color}"><span>{label}</span><b>{value}</b></div>', unsafe_allow_html=True)


cnt = d.groupby('customer_id').size()
k = st.columns(7)
for col, (lab, val, colr) in zip(k, [
        ('Orders', f'{len(d):,}', BLUE), ('GMV (₹ lakh)', f'{d.gmv.sum()/1e5:,.1f}', '#7950f2'), ('AOV (₹)', f'{d.gmv.mean():,.0f}', '#15aabf'),
        ('Margin / order (₹)', f'{d.cm_full.mean():,.1f}', GREEN if d.cm_full.mean() >= 0 else '#fa5252'),
        ('Total margin (₹ lakh)', f'{d.cm_full.sum()/1e5:,.2f}', ORANGE),
        ('Repeat rate', f'{(cnt >= 2).mean():.1%}', '#fab005'), ('On-time', f'{d.on_time.mean():.1%}', '#e64980')]):
    kpi(col, lab, val, colr)

st.caption('To reproduce the brief\'s night figures (Q6 margin −24.36, Q8 repeat 85.72%): set Hour band = Night 00-04 and Week range from 2026-09-28. Without filters the KPIs cover all 16 weeks and all hour bands.')

t1, t2, t3, t4 = st.tabs(['Trends', 'Cities and hours', 'Experiment groups', 'Stores (drill-down)'])

with t1:
    wk = d.groupby('week').agg(orders=('gmv', 'size'), margin_per_order=('cm_full', 'mean')).reset_index()
    a, b = st.columns(2)
    a.subheader('Orders per week')
    a.altair_chart(alt.Chart(wk).mark_area(line={'color': BLUE}, color=alt.Gradient(gradient='linear', stops=[alt.GradientStop(color='white', offset=0), alt.GradientStop(color=BLUE, offset=1)], x1=1, x2=1, y1=1, y2=0))
                   .encode(x=alt.X('week:N', title='Week (Monday)'), y=alt.Y('orders:Q', title='Orders'), tooltip=['week', 'orders']).properties(height=280))
    b.subheader('Margin per order by week (₹)')
    b.altair_chart(alt.Chart(wk).mark_line(point=True, color=ORANGE).encode(x=alt.X('week:N', title='Week (Monday)'), y=alt.Y('margin_per_order:Q', title='₹ per order'),
                   tooltip=['week', alt.Tooltip('margin_per_order:Q', format='.1f')]).properties(height=280))

with t2:
    cty = d.groupby('city').agg(orders=('gmv', 'size'), margin_per_order=('cm_full', 'mean'), total_margin=('cm_full', 'sum')).reset_index()
    hr = d.groupby('hr').agg(orders=('gmv', 'size'), margin_per_order=('cm_full', 'mean')).reindex(range(24)).reset_index()
    hr['night'] = hr.hr < 4
    a, b = st.columns(2)
    a.subheader('Margin per order by city (₹)')
    a.altair_chart(alt.Chart(cty).mark_bar(cornerRadiusEnd=4).encode(x=alt.X('margin_per_order:Q', title='₹ per order'), y=alt.Y('city:N', sort='-x', title=None),
                   color=alt.condition(alt.datum.margin_per_order >= 0, alt.value(GREEN), alt.value('#fa5252')),
                   tooltip=['city', 'orders', alt.Tooltip('margin_per_order:Q', format='.1f'), alt.Tooltip('total_margin:Q', format=',.0f')]).properties(height=240))
    b.subheader('Orders by hour of day (night in orange)')
    b.altair_chart(alt.Chart(hr.dropna()).mark_bar(cornerRadiusEnd=3).encode(x=alt.X('hr:O', title='Hour (IST)'), y=alt.Y('orders:Q', title='Orders'),
                   color=alt.condition(alt.datum.night, alt.value(ORANGE), alt.value(BLUE)), tooltip=['hr', 'orders']).properties(height=240))
    st.subheader('Margin per order by hour (₹)')
    st.altair_chart(alt.Chart(hr.dropna()).mark_bar(cornerRadiusEnd=3).encode(x=alt.X('hr:O', title='Hour (IST)'), y=alt.Y('margin_per_order:Q', title='₹ per order'),
                    color=alt.condition(alt.datum.night, alt.value(ORANGE), alt.value(BLUE)), tooltip=['hr', alt.Tooltip('margin_per_order:Q', format='.1f')]).properties(height=240))

with t3:
    g = d.groupby('experiment_group').agg(orders=('gmv', 'size'), aov=('gmv', 'mean'), margin_per_order=('cm_full', 'mean'), on_time=('on_time', 'mean'), customers=('customer_id', 'nunique')).reset_index()
    st.subheader('Control vs free delivery (current filters)')
    st.dataframe(g.round(3), hide_index=True)
    gw = d.groupby(['week', 'experiment_group']).agg(orders=('gmv', 'size'), margin_per_order=('cm_full', 'mean')).reset_index()
    a, b = st.columns(2)
    a.subheader('Orders per week by group')
    a.altair_chart(alt.Chart(gw).mark_line(point=True).encode(x=alt.X('week:N', title='Week'), y=alt.Y('orders:Q'), color=alt.Color('experiment_group:N', scale=GROUP_COLORS, title='Group'),
                   tooltip=['week', 'experiment_group', 'orders']).properties(height=260))
    b.subheader('Margin per order by group (₹)')
    b.altair_chart(alt.Chart(gw).mark_line(point=True).encode(x=alt.X('week:N', title='Week'), y=alt.Y('margin_per_order:Q'), color=alt.Color('experiment_group:N', scale=GROUP_COLORS, title='Group'),
                   tooltip=['week', 'experiment_group', alt.Tooltip('margin_per_order:Q', format='.1f')]).properties(height=260))
    st.caption('Orders per week by group are totals, not per assigned user. See the report for the per-user, ITT experiment readout with confidence intervals.')

with t4:
    st.subheader('Stores (pick one in the sidebar to drill down)')
    t = d.groupby(['store_id', 'city']).agg(orders=('gmv', 'size'), aov=('gmv', 'mean'), margin_per_order=('cm_full', 'mean'), total_margin=('cm_full', 'sum'), on_time=('on_time', 'mean')).reset_index().sort_values('total_margin')
    st.dataframe(t.round(2), hide_index=True)

st.caption('Repeat rate = share of customers in the selection with 2+ orders in it. On-time = delivered within promised minutes (night promise 15 min vs 10 by day).')
