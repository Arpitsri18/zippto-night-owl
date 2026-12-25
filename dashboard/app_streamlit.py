# Zippto Night Owl dashboard (Streamlit). Run: python -m streamlit run dashboard/app_streamlit.py
# Story: is Night Owl worth continuing, and what should change?
# Sections 1-6 use the official answers (outputs/Q*.csv) and fixed post-launch data: no filter changes them.
# Section 7 (Explore) has the brief's filters: city, hour band, week, experiment group, store drill-down.
import pathlib
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title='Zippto Night Owl', page_icon='🦉', layout='wide')
ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs'
NAVY, NIGHT, DAY, RED, TEAL, GREY = '#1b1f4b', '#5f3dc4', '#f59f00', '#e03131', '#12b886', '#868e96'
BAND = alt.Scale(domain=['Night', 'Day'], range=[NIGHT, DAY])
GROUP = alt.Scale(domain=['control', 'free_delivery'], range=[GREY, TEAL])
STORE_COST, NIGHTS, STORES_PER_CITY = 2300, 56, 4

st.markdown(f"""
<style>
.block-container {{padding-top: 4rem;}}
.hero {{background: linear-gradient(120deg, {NAVY} 0%, {NIGHT} 100%); color: white; padding: 18px 24px; border-radius: 14px; margin-bottom: 14px;}}
.hero h1 {{margin: 0; font-size: 28px; color: white;}} .hero p {{margin: 6px 0 0; opacity: .92; font-size: 14px;}}
.kpi {{background: white; border-radius: 12px; padding: 12px 14px; border-left: 6px solid var(--c); box-shadow: 0 1px 4px rgba(0,0,0,.12); height: 100%;}}
.kpi span {{font-size: 12px; color: #495057;}} .kpi b {{display: block; font-size: 24px; color: {NAVY}; margin-top: 2px;}}
.kpi i {{display: block; font-size: 11px; color: #868e96; font-style: normal; margin-top: 2px;}}
.verdict {{background: #fff4e6; border-left: 6px solid {DAY}; color: #343a40; padding: 12px 16px; border-radius: 8px; margin: 12px 0 4px; font-size: 15px;}}
.legend {{font-size: 13px; margin-bottom: 6px;}} .legend b.n {{color: {NIGHT};}} .legend b.d {{color: {DAY};}}
</style>
""", unsafe_allow_html=True)


@st.cache_data
def load_orders():
    d = pd.read_parquet(ROOT / 'data' / 'orders_econ.parquet')
    d['week'] = pd.to_datetime(d.cal_week).dt.strftime('%Y-%m-%d')
    d['band'] = np.where(d.is_night, 'Night', 'Day')
    return d


@st.cache_data
def load_outputs():
    names = [f'Q{i}' for i in range(1, 13)] + ['X3', 'experiment_effects', 'experiment_weekly', 'dq_log']
    return {n: pd.read_csv(OUT / f'{n}.csv') for n in names}


df, O = load_orders(), load_outputs()
post = df[df.post_launch]
night, day = post[post.is_night], post[~post.is_night]


def kpi(col, label, value, color, note=''):
    col.markdown(f'<div class="kpi" style="--c:{color}"><span>{label}</span><b>{value}</b><i>{note}</i></div>', unsafe_allow_html=True)


def pair_bar(frame, col, fmt, ytitle, height=250):
    base = alt.Chart(frame).encode(x=alt.X('band:N', sort=['Night', 'Day'], title=None, axis=alt.Axis(labelAngle=0)),
                                   y=alt.Y(f'{col}:Q', title=ytitle), color=alt.Color('band:N', scale=BAND, legend=None),
                                   tooltip=['band', alt.Tooltip(f'{col}:Q', format=fmt)])
    return (base.mark_bar(cornerRadiusEnd=4, size=70) + base.mark_text(dy=-8, fontWeight='bold').encode(text=alt.Text(f'{col}:Q', format=fmt))).properties(height=height)


def ranked_bar(frame, x, y, fmt, xtitle, color=NIGHT, height=220):
    base = alt.Chart(frame).encode(x=alt.X(f'{x}:Q', title=xtitle), y=alt.Y(f'{y}:N', sort='-x', title=None), tooltip=[y, alt.Tooltip(f'{x}:Q', format=fmt)])
    return (base.mark_bar(cornerRadiusEnd=4, color=color) + base.mark_text(align='left', dx=4).encode(text=alt.Text(f'{x}:Q', format=fmt))).properties(height=height)


def inr(v, nd=2):
    return f'−₹{abs(v):,.{nd}f}' if v < 0 else f'₹{v:,.{nd}f}'


def finding(title, meaning):
    st.subheader(title)
    return lambda: st.caption('What this means: ' + meaning)


# ---------- story charts (same titles and colours as the designed versions) ----------
PURPLE, CORAL, SOFT, PINK, SILVER = '#7d5fcf', '#e45756', '#e97575', '#f5b7b7', '#c9c9c9'
CITY_ORDER = ['Hyderabad', 'Gurugram', 'Mumbai', 'Bengaluru']


def chart_title(title, subtitle):
    st.markdown(f'<div style="font-size:26px;font-weight:700;line-height:1.2;color:#333">{title}</div>'
                f'<div style="font-size:17px;line-height:1.35;color:#333;margin:6px 0 4px">{subtitle}</div>', unsafe_allow_html=True)


def show_chart(chart):
    st.altair_chart(chart.configure_view(strokeWidth=0).configure_axis(labelFontSize=13, labelColor='#333', domainColor='#ddd', tickColor='#ddd', gridColor='#eee'),
                    width='stretch', theme=None)


def waterfall_chart(nr, rider, packaging, store, mf):
    chart_title(f'A night order earns ₹{nr - rider - packaging:,.0f}, but store cost turns it into −₹{abs(mf):,.0f}',
                f'Rs per night order (00:00–04:00 IST), since launch. Store cost is ₹{STORE_COST:,} per store per night.')
    mv = nr - rider - packaging
    w = pd.DataFrame({'step': ['Net revenue', 'Rider', 'Packaging', 'Night store cost', 'Margin per night order'],
                      'start': [0, nr, nr - rider, mv, 0], 'end': [nr, nr - rider, mv, mf, mf],
                      'value': [nr, -rider, -packaging, -store, mf], 'color': [PURPLE, CORAL, CORAL, CORAL, PURPLE]})
    w['label'] = w.value.map(lambda v: f'{round(v, 2):g}')
    x = alt.X('step:N', sort=list(w.step), title=None, axis=alt.Axis(labelAngle=0, labelExpr="datum.label == 'Margin per night order' ? ['Margin per', 'night order'] : datum.label", labelLimit=200))
    base = alt.Chart(w).encode(x=x, tooltip=['step', alt.Tooltip('value:Q', title='₹', format='.2f')])
    bars = base.mark_bar().encode(y=alt.Y('start:Q', title=None, axis=alt.Axis(values=[0, 50, 100])), y2='end:Q', color=alt.Color('color:N', scale=None))
    top = base.transform_filter("datum.step == 'Net revenue'").mark_text(dy=12, color='white', fontWeight='bold').encode(y='end:Q', text='label:N')
    low = base.transform_filter("datum.step != 'Net revenue' && datum.step != 'Packaging'").mark_text(dy=-12, color='white', fontWeight='bold').encode(y='end:Q', text='label:N')
    small = base.transform_filter("datum.step == 'Packaging'").mark_text(dy=14, color='#222', fontWeight='bold').encode(y='end:Q', text='label:N')
    show_chart((bars + top + low + small).properties(height=400))


def city_loss_chart(q7):
    chart_title('Hyderabad and Gurugram lose over ₹50 per night order',
                'Average margin per night order (₹), since 28 Sep 2026. All four cities are below zero.')
    c = q7[['city', 'cm_per_night_order']].copy()
    c['color'] = c.city.map({'Hyderabad': SOFT, 'Gurugram': SOFT, 'Mumbai': PINK, 'Bengaluru': PINK})
    c['ink'] = c.city.map({'Hyderabad': 'white', 'Gurugram': 'white', 'Mumbai': '#111', 'Bengaluru': '#111'})
    base = alt.Chart(c).encode(y=alt.Y('city:N', sort=CITY_ORDER, title=None),
                               x=alt.X('cm_per_night_order:Q', title=None, scale=alt.Scale(domain=[-55, 0]), axis=alt.Axis(values=list(range(-55, 1, 5)))),
                               tooltip=['city', alt.Tooltip('cm_per_night_order:Q', title='₹ per order', format='.2f')])
    bars = base.mark_bar().encode(color=alt.Color('color:N', scale=None))
    text = base.mark_text(align='left', dx=6, fontWeight='bold').encode(text=alt.Text('cm_per_night_order:Q', format='.2f'), color=alt.Color('ink:N', scale=None))
    show_chart((bars + text).properties(height=400))


def breakeven_chart(q7):
    chart_title('No city gets enough night orders to break even',
                'Night orders per store per night: actual vs needed to cover costs, since 28 Sep 2026')
    be = q7.melt(id_vars='city', value_vars=['actual_per_store_night', 'breakeven'], var_name='what', value_name='orders')
    be['what'] = be.what.map({'actual_per_store_night': 'Actual', 'breakeven': 'Needed to break even'})
    be['orders'] = be.orders.round(1)
    be['label'] = be.orders.map(lambda v: f'{v:g}')
    names = ['Actual', 'Needed to break even']
    base = alt.Chart(be).encode(y=alt.Y('city:N', sort=CITY_ORDER, title=None), yOffset=alt.YOffset('what:N', sort=names),
                                x=alt.X('orders:Q', title=None, scale=alt.Scale(domain=[0, 55]), axis=alt.Axis(values=list(range(0, 56, 5)))),
                                tooltip=['city', 'what', 'orders'])
    bars = base.mark_bar().encode(color=alt.Color('what:N', scale=alt.Scale(domain=names, range=[SOFT, SILVER]),
                                                  legend=alt.Legend(title=None, orient='top', labelFontSize=13, symbolType='square')))
    text = base.mark_text(align='right', dx=-5, fontWeight='bold').encode(text='label:N', color=alt.condition(alt.datum.what == 'Actual', alt.value('white'), alt.value('#111')))
    show_chart((bars + text).properties(height=400))


def lift_chart(ew):
    chart_title("Free delivery's lift faded from +37% to about 0% in 8 weeks",
                'Lift in night orders (%), free delivery vs control, by week since launch')
    e = pd.DataFrame({'week': 'Week ' + ew.wk.astype(str), 'lift': ew.orders_lift_pct.round(1) + 0})
    line = alt.Chart(e).mark_line(color=CORAL, strokeWidth=4, interpolate='monotone', point=alt.OverlayMarkDef(color=CORAL, size=90)).encode(
        x=alt.X('week:N', sort=list(e.week), title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y('lift:Q', title=None, scale=alt.Scale(domain=[0, 40]), axis=alt.Axis(values=[0, 10, 20, 30, 40], labelExpr="datum.value + '%'")),
        tooltip=['week', alt.Tooltip('lift:Q', title='Lift %', format='.0f')])
    show_chart(line.properties(height=400))


# ---------- official numbers used in several sections ----------
q3, q6, q12 = O['Q3'].iloc[0], O['Q6'].set_index('band'), O['Q12'].set_index('experiment_group')
nm, dm = q6.loc['night', 'cm_per_order'], q6.loc['day', 'cm_per_order']
net_pnl = O['X3'].night_net_pnl.iloc[0]
lift = q12.lift_pct_free_vs_control.iloc[0]
eff = O['experiment_effects'].set_index('metric')
tot = eff.loc['TOTAL variable CM per customer (Rs)']
q7 = O['Q7'].copy()
q7['before'] = q7.margin_before_store / q7.night_orders
q7['actual_per_store_night'] = q7.night_orders / (NIGHTS * STORES_PER_CITY)
q7['breakeven'] = STORE_COST / q7.before
nr, mv, mf = night.net_revenue.mean(), night.cm_variable.mean(), night.cm_full.mean()
best = q7.sort_values('cm_per_night_order').iloc[-1]
worst = q7.sort_values('cm_per_night_order').iloc[0]

st.markdown('<div class="hero"><h1>🦉 Zippto Night Owl: is it worth continuing?</h1>'
            '<p>Night = 00:00–04:00 IST, day = every other hour. Since launch = on or after 28 Sep 2026 (8 weeks, 56 nights), cleaned delivered orders. '
            'All times converted from UTC to IST first.</p></div>', unsafe_allow_html=True)
st.markdown('<div class="legend">Night and day colours: <b class="n">■ Night</b> &nbsp; <b class="d">■ Day</b> &nbsp; (experiment: <b style="color:#868e96">■ control</b> '
            '<b style="color:#12b886">■ free delivery</b>)</div>', unsafe_allow_html=True)

NOTES = """
**Definitions.** Night = 00:00–04:00 IST; day = every other hour. Since launch = on or after 28 Sep 2026 00:00 IST. Delivered orders after cleaning.
Margin = 22% goods margin on (GMV − discount) + delivery fee − refund reversal − rider (₹58 night / ₹34 day / ₹42 late evening) − ₹7 packaging − night store cost (₹2,300 per night-enabled store per night, including store-nights with no orders).

**Checks built into the numbers.** UTC timestamps converted to IST before assigning night/day. Refund rows attached to the original order, so night/day, city and experiment group follow the parent order.
All 896 store-nights carry cost (₹2,060,800 in total). The experiment divides by all assigned users, including those with no night order.
"""

# ---------- navigation ----------
PAGES = ['✅ Verdict', '💸 Why it loses', '🧪 Will it grow?', '🎛️ What if?', '🔍 Explore', '🧹 Data quality']
page = st.radio('Choose a question', PAGES, horizontal=True)
st.divider()

if page == PAGES[0]:
    # ---------- 1. Summary ----------
    st.header('Summary')
    c = st.columns(4)
    kpi(c[0], 'Night share of orders', f'{q3.night_share_pct:.2f}%', NIGHT, f'{q3.night_orders:,.0f} of {q3.all_orders:,.0f} orders')
    kpi(c[1], 'Margin per order', f'{inr(nm)} night', RED, f'vs {inr(dm)} by day, store cost included')
    kpi(c[2], 'Night orders per user', f'+{lift:.2f}%', TEAL, f'{q12.loc["free_delivery", "night_orders_per_user"]:.4f} free vs {q12.loc["control", "night_orders_per_user"]:.4f} control')
    kpi(c[3], 'Night profit after store cost', f'−₹{abs(net_pnl) / 1e5:,.2f} lakh', RED, 'over 56 nights, 16 night-enabled stores')
    st.markdown(f'<div class="verdict"><b>Verdict:</b> Night Owl is not worth continuing as it runs today. Each night order earns about ₹{mv:,.0f} before store cost, '
                f'but ₹{STORE_COST:,} per store per night is spread over only ~{O["X3"].actual_orders_per_store_night.iloc[0]:.0f} orders a night when ~{O["X3"].breakeven_orders_per_store_night.iloc[0]:.0f} are needed. '
                f'<b>Change:</b> end free delivery, keep nights only in Bengaluru (Mumbai on probation), pause Gurugram and Hyderabad.</div>', unsafe_allow_html=True)

    st.subheader('What to do, city by city')
    actions = {'Bengaluru': ('KEEP', TEAL), 'Mumbai': ('PROBATION', DAY), 'Gurugram': ('PAUSE', RED), 'Hyderabad': ('PAUSE', RED)}
    per_city = q7.set_index('city')
    for col, (name, (word, colr)) in zip(st.columns(4), actions.items()):
        r = per_city.loc[name]
        kpi(col, name, word, colr, f'{inr(r.cm_per_night_order)} per night order · {r.actual_per_store_night:.0f} orders per store per night, needs {r.breakeven:.0f}')
    st.caption('Next: open "Why it loses" for the cause, or "What if?" to test what would change the answer.')

    # ---------- 2. How big is night? ----------
    st.header('How big is night?')
    by_city = post.groupby('city').agg(orders=('gmv', 'size'), night_orders=('is_night', 'sum')).reset_index()
    by_city['night_share'] = by_city.night_orders / by_city.orders * 100
    aov = post.groupby(['city', 'band']).gmv.mean().reset_index()
    q2 = O['Q2'].assign(net_gmv_lakh=lambda x: x.net_gmv / 1e5)
    top2 = q2.net_gmv.head(2).sum() / q2.net_gmv.sum() * 100
    a, b, c3 = st.columns(3)
    with a:
        done = finding(f'Bengaluru and Mumbai bring {top2:.0f}% of net GMV', 'Two cities carry the business; the other two are about half their size.')
        st.altair_chart(ranked_bar(q2, 'net_gmv_lakh', 'city', ',.0f', 'Net GMV since launch (₹ lakh)'), width='stretch')
        done()
    with b:
        done = finding(f'Night is {q3.night_share_pct:.1f}% of orders, {by_city.night_share.min():.1f}% to {by_city.night_share.max():.1f}% by city', 'Night is a small slice, so a night loss per order is limited in total but real.')
        st.altair_chart(ranked_bar(by_city, 'night_share', 'city', '.1f', 'Night orders as % of all orders (since launch)'), width='stretch')
        done()
    with c3:
        q4 = O['Q4'].set_index('band').aov
        done = finding(f'Night baskets are ₹{q4["day"] - q4["night"]:,.0f} smaller than day baskets', f'Average order value is ₹{q4["night"]:,.2f} at night vs ₹{q4["day"]:,.2f} by day, so less goods margin per order.')
        st.altair_chart(alt.Chart(aov).mark_bar(cornerRadiusEnd=3).encode(
            x=alt.X('city:N', title=None, axis=alt.Axis(labelAngle=0)), xOffset=alt.XOffset('band:N', sort=['Night', 'Day']),
            y=alt.Y('gmv:Q', title='Average order value (₹)'), color=alt.Color('band:N', scale=BAND, legend=alt.Legend(title=None, orient='bottom')),
            tooltip=['city', 'band', alt.Tooltip('gmv:Q', format=',.0f')]).properties(height=220), width='stretch')
        done()

elif page == PAGES[1]:
    # ---------- 3. Does it make money? ----------
    st.header('Does it make money?')
    packaging = 7.0
    rider = nr - mv - packaging
    store = mv - mf
    steps = pd.DataFrame([
        ('Net revenue', 0, nr, 'total'), ('Rider', nr, nr - rider, 'cost'), ('Packaging', nr - rider, mv, 'cost'),
        ('Before store cost', 0, mv, 'total'), ('Night store cost', mv, mf, 'cost'), ('Margin per order', 0, mf, 'total')],
        columns=['step', 'start', 'end', 'kind'])
    steps['label'] = (steps.end - steps.start).map(lambda v: f'{v:+,.1f}')
    steps.loc[steps.kind == 'total', 'label'] = steps.loc[steps.kind == 'total', 'end'].map(lambda v: f'{v:,.1f}')
    a, b = st.columns(2)
    with a:
        waterfall_chart(nr, rider, packaging, store, mf)
        st.caption(f'What this means: per night order: rider ₹{rider:,.0f}, packaging ₹{packaging:,.0f}, then ₹{store:,.0f} of store cost (₹{STORE_COST:,} × 896 store-nights spread over night orders).')
    with b:
        city_loss_chart(q7)
        st.caption(f'What this means: {worst.city} is worst, {best.city} is closest to break-even (−₹{abs(best.cm_per_night_order):,.2f}). No city makes money on a night order once store cost is included.')

    a, b = st.columns(2)
    with a:
        breakeven_chart(q7)
        st.caption('What this means: break-even is the number of orders per store per night at which night margin covers the ₹2,300 store cost.')
    with b:
        hr = post.groupby('hr').agg(orders=('gmv', 'size'), margin=('cm_full', 'mean')).reset_index()
        hr['band'] = np.where(hr.hr < 4, 'Night', 'Day')
        nh = hr[hr.hr < 4]
        done = finding(f'All four night hours lose ₹{abs(nh.margin.max()):,.0f} to ₹{abs(nh.margin.min()):,.0f} per order', 'Margin per order by hour of day. No single night hour is the problem: every one sits about ₹120 below the 06:00–22:00 hours: about ₹70 is store cost, ₹24 the higher rider cost, and ₹26 lower net revenue, mostly from smaller baskets.')
        st.altair_chart(alt.Chart(hr).mark_bar(cornerRadiusEnd=3).encode(
            x=alt.X('hr:O', title='Hour of day (IST)'), y=alt.Y('margin:Q', title='Margin per order (₹)'), color=alt.Color('band:N', scale=BAND, legend=None),
            tooltip=['hr', 'orders', alt.Tooltip('margin:Q', format='.1f')]).properties(height=260), width='stretch')
        done()

    # ---------- 4. Is service good? ----------
    st.header('Is service good?')
    q5 = O['Q5'].assign(band=lambda x: x.band.str.capitalize())
    q9 = O['Q9'].assign(band=lambda x: x.band.str.capitalize())
    n5, d5 = q5.set_index('band').on_time_pct['Night'], q5.set_index('band').on_time_pct['Day']
    n9, d9 = q9.set_index('band').refund_rate_pct['Night'], q9.set_index('band').refund_rate_pct['Day']
    a, b = st.columns(2)
    with a:
        done = finding(f'Night orders are more often on time ({n5:.1f}% vs {d5:.1f}%)', 'Night promises 15 minutes and day promises 10, so the night target is easier to hit.')
        st.altair_chart(pair_bar(q5, 'on_time_pct', '.1f', 'Delivered on time (%)'), width='stretch')
        done()
    with b:
        done = finding(f'Night refunds are higher ({n9:.2f}% of GMV vs {d9:.2f}%)', 'Refunded GMV as % of GMV, refunds counted against the original order.')
        st.altair_chart(pair_bar(q9, 'refund_rate_pct', '.2f', 'Refunded GMV (% of GMV)'), width='stretch')
        done()

elif page == PAGES[2]:
    # ---------- 5. Will it grow? ----------
    st.header('Will it grow?')
    q8 = O['Q8'].iloc[0]
    wk = post.groupby('week').agg(all_orders=('gmv', 'size'), night_orders=('is_night', 'sum')).reset_index()
    nwk = night.groupby('week').agg(margin=('cm_full', 'mean')).reset_index()
    wk = wk.merge(nwk, on='week')
    ew = O['experiment_weekly']
    a, b, c3 = st.columns(3)
    with a:
        st.subheader(f'{q8.night_repeat_pct:.1f}% of night customers come back at night')
        st.markdown(f'<div class="kpi" style="--c:{NIGHT}"><span>Night repeat rate</span><b>{q8.night_repeat_pct:.2f}%</b><i>{q8.repeat_customers:,.0f} of {q8.night_customers:,.0f} night customers ordered at night 2+ times</i></div>', unsafe_allow_html=True)
        st.caption('What this means: the habit exists among those who try night, but only 8,968 customers have tried it. Free delivery did not add night customers (conversion +0.35 pp, not significant).')
    with b:
        done = finding(f'Free delivery lifts night orders per user by {lift:.2f}%', 'Night orders divided by all assigned users, including users with no night order.')
        qq = q12.reset_index()
        qc = alt.Chart(qq).encode(
            x=alt.X('experiment_group:N', title=None, axis=alt.Axis(labelAngle=0)), y=alt.Y('night_orders_per_user:Q', title='Night orders per assigned user'),
            color=alt.Color('experiment_group:N', scale=GROUP, legend=None), tooltip=['experiment_group', 'users', 'night_orders', alt.Tooltip('night_orders_per_user:Q', format='.4f')])
        st.altair_chart((qc.mark_bar(cornerRadiusEnd=4, size=70) + qc.mark_text(dy=-8, fontWeight='bold').encode(text=alt.Text('night_orders_per_user:Q', format='.4f'))).properties(height=250), width='stretch')
        done()
    with c3:
        lift_chart(ew)
        st.caption('What this means: weekly night orders lift of free delivery vs control. It looks like a novelty effect, not a lasting habit.')

    a, b = st.columns(2)
    with a:
        rel = pd.DataFrame({'metric': ['Night orders per customer', 'Night margin per customer', 'Total margin per customer'],
                            'change': [eff.loc['Night orders per customer', 'rel'], eff.loc['Night variable CM per customer (Rs)', 'rel'], tot.rel] * 1})
        rel['change'] = rel.change * 100
        done = finding(f'More orders, less money: total margin per customer is {abs(tot.rel) * 100:.1f}% lower', f'Free delivery cost ₹25 per order. Total variable margin per customer is −₹{abs(tot["diff"]):,.2f} (95% CI −₹{abs(tot.ci_lo):,.1f} to −₹{abs(tot.ci_hi):,.1f}), i.e. worse than control.')
        rc = alt.Chart(rel).encode(
            x=alt.X('change:Q', title='Free delivery vs control (%)'), y=alt.Y('metric:N', sort=None, title=None, axis=alt.Axis(labelLimit=240)),
            tooltip=['metric', alt.Tooltip('change:Q', format='.1f')])
        st.altair_chart((rc.mark_bar(cornerRadiusEnd=4).encode(color=alt.condition(alt.datum.change >= 0, alt.value(TEAL), alt.value(RED)))
                         + rc.mark_text(align='left', dx=5).encode(text=alt.Text('change:Q', format='+.1f'))).properties(height=200), width='stretch')
        done()
    with b:
        drop = (wk.night_orders.iloc[-1] / wk.night_orders.iloc[0] - 1) * 100
        done = finding(f'Night orders fell {abs(drop):.0f}% from launch week to week 7; margin per order slipped from −₹{abs(wk.margin.iloc[0]):,.0f} to −₹{abs(wk.margin.iloc[-1]):,.0f}', 'Weekly night orders (top) and fully loaded margin per night order (bottom), since launch. No sign of growth.')
        base = alt.Chart(wk).encode(x=alt.X('week:N', title='Week (Monday)', axis=alt.Axis(labelAngle=-30)))
        st.altair_chart((base.mark_bar(color=NIGHT, opacity=.8).encode(y=alt.Y('night_orders:Q', title='Night orders'), tooltip=['week', 'night_orders'])
                         ).properties(height=200), width='stretch')
        st.altair_chart(base.mark_line(point=True, color=RED).encode(y=alt.Y('margin:Q', title='₹ per night order', scale=alt.Scale(zero=False, nice=True)),
                                                                     tooltip=['week', alt.Tooltip('margin:Q', format='.1f')]).properties(height=140), width='stretch')
        done()

elif page == PAGES[3]:
    st.header('What would make nights profitable?')
    st.caption('Move a slider and each city updates. This is simple arithmetic on the since-launch averages, not a forecast: it does not predict how customers react.')
    a, b, c3 = st.columns(3)
    store_cost = a.slider('Store cost per store per night (₹)', 1000, 3000, STORE_COST, 100)
    extra = b.slider('Extra margin per night order (₹), e.g. a higher fee', -20, 60, 0, 1)
    growth = c3.slider('Change in night orders (%)', -30, 150, 0, 5)
    sim = q7[['city', 'before', 'actual_per_store_night']].copy()
    sim['orders'] = sim.actual_per_store_night * (1 + growth / 100)
    sim['margin'] = sim.before + extra - store_cost / sim.orders
    sim['total'] = sim.margin * sim.orders * NIGHTS * STORES_PER_CITY
    total = sim.total.sum()
    kpi(st, 'Night result for all four cities over 56 nights', f'{"−" if total < 0 else "+"}₹{abs(total) / 1e5:,.2f} lakh', RED if total < 0 else TEAL,
        f'{(sim.margin >= 0).sum()} of 4 cities break even or better')
    st.write('')
    for col, r in zip(st.columns(4), sim.itertuples()):
        kpi(col, r.city, f'{inr(r.margin)} per order', TEAL if r.margin >= 0 else RED, 'Profit' if r.margin >= 0 else 'Loss')
    st.caption('At the starting positions this matches the reported figures.')

elif page == PAGES[4]:
    # ---------- 7. Explore ----------
    st.header('Explore (filters)')
    st.caption('These filters only change this section. The official answers above never change. Choose Night 00-04 and a week range from 2026-09-28 to see the night margin and repeat rate.')
    weeks = sorted(df.week.unique())
    f1, f2, f3 = st.columns(3)
    cities = f1.multiselect('City', sorted(df.city.unique()), sorted(df.city.unique()))
    bands = f2.multiselect('Hour band', sorted(df.hour_band.unique()), sorted(df.hour_band.unique()))
    groups = f3.multiselect('Experiment group', ['control', 'free_delivery'], ['control', 'free_delivery'])
    w0, w1 = st.select_slider('Week range (Monday start)', options=weeks, value=(weeks[0], weeks[-1]))
    d = df[df.city.isin(cities) & df.hour_band.isin(bands) & df.experiment_group.isin(groups) & df.week.between(w0, w1)]
    store_pick = st.selectbox('Drill into store', ['All'] + sorted(d.store_id.unique()))
    if store_pick != 'All':
        d = d[d.store_id == store_pick]
    if d.empty:
        st.warning('No orders for this selection.')
        st.stop()
    cnt = d.groupby('customer_id').size()
    k = st.columns(6)
    for col, (lab, val, colr) in zip(k, [
            ('Orders', f'{len(d):,}', NIGHT), ('GMV (₹ lakh)', f'{d.gmv.sum() / 1e5:,.1f}', NIGHT), ('AOV (₹)', f'{d.gmv.mean():,.0f}', NIGHT),
            ('Margin / order (₹)', f'{d.cm_full.mean():,.1f}', TEAL if d.cm_full.mean() >= 0 else RED),
            ('Repeat rate', f'{(cnt >= 2).mean():.1%}', NIGHT), ('On-time', f'{d.on_time.mean():.1%}', NIGHT)]):
        kpi(col, lab, val, colr)
    ew2 = d.groupby(['week', 'band']).agg(orders=('gmv', 'size'), margin=('cm_full', 'mean')).reset_index()
    a, b = st.columns(2)
    a.subheader('Orders per week')
    a.altair_chart(alt.Chart(ew2).mark_line(point=True).encode(x=alt.X('week:N', title='Week (Monday)', axis=alt.Axis(labelAngle=-30)), y=alt.Y('orders:Q', title='Orders'),
                   color=alt.Color('band:N', scale=BAND, legend=alt.Legend(title=None, orient='bottom')), tooltip=['week', 'band', 'orders']).properties(height=260), width='stretch')
    b.subheader('Margin per order by week (₹)')
    b.altair_chart(alt.Chart(ew2).mark_line(point=True).encode(x=alt.X('week:N', title='Week (Monday)', axis=alt.Axis(labelAngle=-30)), y=alt.Y('margin:Q', title='₹ per order'),
                   color=alt.Color('band:N', scale=BAND, legend=alt.Legend(title=None, orient='bottom')), tooltip=['week', 'band', alt.Tooltip('margin:Q', format='.1f')]).properties(height=260), width='stretch')
    g = d.groupby('experiment_group').agg(orders=('gmv', 'size'), customers=('customer_id', 'nunique'), aov=('gmv', 'mean'), margin_per_order=('cm_full', 'mean'), on_time=('on_time', 'mean')).reset_index()
    st.subheader('Experiment groups (selection)')
    st.dataframe(g.round(3), hide_index=True)
    st.caption('Totals by group, not per assigned user. The per-user readout is on the "Will it grow?" page and in the report.')
    t = d.groupby(['store_id', 'city']).agg(orders=('gmv', 'size'), aov=('gmv', 'mean'), margin_per_order=('cm_full', 'mean'), total_margin=('cm_full', 'sum'), on_time=('on_time', 'mean')).reset_index().sort_values('total_margin')
    st.subheader('Stores (worst total margin first)')
    st.dataframe(t.round(2), hide_index=True)
    st.caption('Repeat rate = share of customers in the selection with 2+ orders in it. On-time = delivered within promised minutes (night promise 15 min vs 10 by day).')

else:
    # ---------- 6. Data quality and method ----------
    st.header('Data quality and method')
    dq = O['dq_log'].fillna('')
    dq['rows_affected'] = dq.rows_affected.map('{:,}'.format)
    st.dataframe(dq.rename(columns={'issue': 'Cleaning step', 'rows_affected': 'Rows', 'fix': 'What was done'}), hide_index=True, width='stretch', height=490)
    st.markdown(NOTES)
