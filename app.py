from pathlib import Path
from dataclasses import replace
import streamlit.components.v1 as components
from nodeshift.studio import studio, frames
import plotly.graph_objects as go
from nodeshift.charts import style
import pandas as pd
import streamlit as st
from nodeshift.engine import (State, head, solve, calibrate, attribution, observation,
                              matched_cases, LABELS)
from nodeshift.charts import nodal, contribution, replay, matched_replay

ROOT = Path(__file__).resolve().parent
COLS=["label","rate_bpd","reservoir_bar","pwf_bar","whp_bar"]
st.set_page_config(page_title="NodeShift | Production Diagnostics",page_icon="◈",layout="wide",initial_sidebar_state="collapsed")
st.markdown("""<style>
.block-container{max-width:1440px;padding-top:3.7rem;padding-bottom:2rem}
[data-testid="stMetric"]{background:linear-gradient(140deg,#ffffff,#f7faff);border:1px solid #dce4ed;border-radius:13px;padding:15px 16px}
[data-testid="stMetricLabel"]{color:#54667a}
[data-testid="stMetricValue"]{font-variant-numeric:tabular-nums}
[data-testid="stPlotlyChart"]{border:1px solid #dce4ed;border-radius:11px;overflow:hidden}
.nsheader{display:flex;align-items:center;gap:14px;margin-bottom:0}
.nslogo{display:grid;place-items:center;background:#e1edff;border:1px solid #bdd3fa;border-radius:13px;width:40px;height:40px;color:#145aca;font-size:27px}
.nstitle{font-size:27px;font-weight:750;letter-spacing:-.8px;line-height:1.1}
.nssub{font-size:12px;letter-spacing:.04em;color:#52647a;margin-top:5px}
.hero{padding:18px 0 10px;font-size:24px;font-weight:750;letter-spacing:-1px;line-height:1.17}
.stTabs [role="tab"]{font-weight:600;padding:11px 18px}

[data-testid="stRadio"] [role="radiogroup"]{gap:5px;padding:5px;background:#eaf0f7;border-radius:12px;width:fit-content}
[data-testid="stRadio"] [role="radiogroup"] label{padding:8px 15px;margin:0;border-radius:8px}
[data-testid="stRadio"] [role="radiogroup"] label:has(input:checked){background:#ffffff;color:#145aca}
[data-testid="stRadio"] [role="radiogroup"] label>div:first-child{position:absolute;opacity:0}
[data-testid="stRadio"] label:focus-within{outline:1px solid #145aca}
</style>""",unsafe_allow_html=True)
st.markdown("""<div class="nsheader"><div class="nslogo">◈</div><div><div class="nstitle">NodeShift</div><div class="nssub">Production engineering &nbsp; / &nbsp; Nodal analysis</div></div></div>""",unsafe_allow_html=True)

def plot(fig,key):
    st.plotly_chart(fig,theme=None,width="stretch",key=key,config={"displaylogo":False,"scrollZoom":False,"modeBarButtonsToRemove":["lasso2d","select2d"]})

@st.cache_data
def demo_data():
    return pd.read_csv(ROOT/"data"/"demo_wells.csv")

def load_csv(file):
    df=pd.read_csv(file)
    missing=[c for c in COLS if c not in df.columns]
    if missing: raise ValueError("Missing columns: "+", ".join(missing))
    df=df[COLS].copy()
    if len(df)<2 or len(df)>5000: raise ValueError("CSV needs 2–5,000 observations.")
    if df.label.isna().any() or df.label.astype(str).str.strip().eq("").any():
        raise ValueError("Each row needs a nonempty label.")
    df["label"]=df.label.astype(str).str.strip()
    if df.label.duplicated().any():raise ValueError("Observation labels must be unique.")
    for col in COLS[1:]:df[col]=pd.to_numeric(df[col],errors="raise")
    return df

def from_row(row,h):
    return calibrate(float(row.rate_bpd),float(row.reservoir_bar),float(row.pwf_bar),float(row.whp_bar),h)

def kpis(base,current):
    p0,p=solve(base),solve(current)
    cols=st.columns(4)
    cols[0].metric("Liquid rate · bbl/d",f"{p.rate:,.0f}",f"{p.rate-p0.rate:+,.0f} bbl/d")
    cols[1].metric("Flowing BHP · bar abs",f"{p.pwf:.1f}" if p.flowing else "No flow",f"{p.pwf-p0.pwf:+.1f} bar" if p.flowing and p0.flowing else None,delta_color="off")
    cols[2].metric("Apparent PI · bbl/d/bar",f"{current.pi:.2f}",f"{(current.pi/base.pi-1)*100:+.1f}%")
    cols[3].metric("Effective K · bar/(kbpd)²",f"{current.resistance:.2f}",f"{current.resistance-base.resistance:+.2f}",delta_color="inverse")

def diagnostics(base,current,key):
    kpis(base,current)
    st.markdown("<div class='hero'>What changed the production rate?</div>",unsafe_allow_html=True)
    left,right=st.columns([1.13,1])
    vals=attribution(base,current)
    with left:
        st.subheader("Nodal operating points")
        plot(nodal(base,current),key+"_nodal")
    with right:
        st.subheader("Rate-change attribution")
        plot(contribution(base,current,vals),key+"_contrib")
        st.caption("Exact signed Shapley decomposition of the modeled rate change; not proof of causality.")
    st.subheader("Return one factor to baseline")
    st.caption("Each row holds the other three parameters at current values. These independent changes cannot be added together.")
    rows=[]
    for factor,label in LABELS.items():
        alt=solve(replace(current,**{factor:getattr(base,factor)}))
        rows.append({"Factor":label,"Current":getattr(current,factor),"Baseline":getattr(base,factor),"Result (bbl/d)":alt.rate,"Change (bbl/d)":alt.rate-solve(current).rate})
    st.dataframe(pd.DataFrame(rows).sort_values("Change (bbl/d)",ascending=False).round(3),hide_index=True,width="stretch")
    st.subheader("Productivity and backpressure sensitivity")
    st.caption("Liquid rate in bbl/d at current reservoir pressure and resistance. The white marker identifies the current case.")
    xs=[current.pi*(.5+i/20) for i in range(21)]
    ys=[current.wellhead_bar*(.5+i/20) for i in range(21)]
    z=[[solve(replace(current,pi=x,wellhead_bar=y)).rate for x in xs] for y in ys]
    fig=go.Figure(go.Heatmap(x=xs,y=ys,z=z,colorscale=["#eff6ff","#a2d9ee","#398cc5","#194298"],colorbar=dict(title="bbl/d"),hovertemplate="PI %{x:.2f}<br>WHP %{y:.2f} bar<br>%{z:,.0f} bbl/d<extra></extra>"))
    fig.add_scatter(x=[current.pi],y=[current.wellhead_bar],mode="markers",marker=dict(size=13,color="white",line=dict(color="#102536",width=3)),showlegend=False)
    fig.update_xaxes(title="PI (bbl/d/bar)")
    fig.update_yaxes(title="Wellhead pressure (bar abs)")
    plot(style(fig,370),key+"_map")
    st.download_button("Export 441 sensitivity cases",pd.DataFrame([(x,y,z[i][j]) for i,y in enumerate(ys) for j,x in enumerate(xs)],columns=["pi_bpd_bar","whp_bar","rate_bpd"]).to_csv(index=False),"sensitivity.csv","text/csv",key=key+"_sweep")
    st.subheader("Animated operating-point replay")
    st.caption("Press Play inside the figure. The sequence interpolates model parameters, not physical time.")
    plot(replay(base,current,tvd),key+"_replay")
    a,b=solve(base),solve(current)
    table=pd.DataFrame({"Factor":[LABELS[k] for k in vals],
       "Contribution (bbl/d)":list(vals.values())})
    closure=(b.rate-a.rate)-sum(vals.values())
    st.caption(f"Modeled attribution closure: {closure:+.9f} bbl/d.")
    st.download_button("Export attribution CSV",table.to_csv(index=False).encode(),file_name="nodeshift_attribution.csv",mime="text/csv",key=key+"_export")
    with st.expander("Pressure budget & calibration review"):
        budget=[]
        for name,s in [("Baseline",base),("Current",current)]:
            p=solve(s)
            budget.append({"Case":name,"Reservoir (bar abs)":s.reservoir_bar,"Inflow drawdown (bar)":p.rate/s.pi,"WHP (bar abs)":s.wellhead_bar,"Hydrostatic (bar)":s.head_bar,"Friction (bar)":s.resistance*(p.rate/1000)**2,"Pwf (bar abs)":p.pwf,"Rate (bbl/d)":p.rate})
        st.dataframe(pd.DataFrame(budget).round(3),hide_index=True,width="stretch")
        if b.flowing:
            st.write("A decline in apparent PI can be consistent with impaired inflow; a rise in effective K can be consistent with greater outflow losses. These are not unique diagnoses. Verify pressure datum, fluid properties, rate basis, stabilized tests and well history.")

mode=st.radio("Workspace",["Overview","Well tests","Scenario lab","Pressure traverse","Methods"],horizontal=True,label_visibility="collapsed",key="workspace")

if mode=="Overview":
    inputs,view=st.columns([1,3.35],gap="medium")
    with inputs,st.container(border=True):
        st.subheader("Well inputs")
        def reset_well():
            for k,v in defaults.items():
                st.session_state[k]=v
        defaults=dict(ns_pr=320,ns_wh=30,ns_pi=18.0,ns_k=1.3,ns_depth=2000,ns_rho=850)
        for k,v in defaults.items():
            st.session_state.setdefault(k,v)
        pr=st.slider("Reservoir pressure · bar abs",50,800,key="ns_pr")
        wh=st.slider("Wellhead pressure · bar abs",1,250,key="ns_wh")
        pi=st.slider("Productivity · bbl/d/bar",0.5,80.0,step=0.5,key="ns_pi")
        k=st.slider("Resistance · bar/(kbpd)²",0.0,30.0,step=0.1,key="ns_k")
        tvd=st.slider("Vertical depth · m",100,5500,step=50,key="ns_depth")
        density=st.slider("Density · kg/m³",500,1250,step=5,key="ns_rho")
        st.button("Reset well",on_click=reset_well,width="stretch")
    with view:
        base=State(pr,pi,wh,k,head(tvd,density))
        if not solve(base).flowing:
            st.warning(f"No positive flowing rate. Reservoir pressure must exceed {wh+base.head_bar:.1f} bar abs for this model. Adjust the inputs or reset the well.")
            st.stop()
        components.html(studio(base),height=660,scrolling=True)
        st.caption("Synthetic liquid well · The moving dots illustrate relative rate. Each frame solves a steady-state case. Dashed lines show the reference well.")
        st.download_button("Download sweep CSV",pd.DataFrame(frames(base),columns=["rate_bpd","pwf_A_bar","pwf_B_bar","PI_A","K_B"]).assign(loss_pct=lambda d:d.index/2).to_csv(index=False),"matched_points.csv","text/csv")
    st.stop()

with st.expander("Well and fluid assumptions",expanded=True):
    x,y=st.columns(2)
    tvd=x.number_input("True vertical depth (m)",min_value=10.0,max_value=10000.0,value=2000.0,step=50.0)
    density=y.number_input("In-situ liquid density (kg/m³)",min_value=100.0,max_value=2000.0,value=850.0,step=10.0)
    st.caption("One common TVD and density for baseline and observed conditions. Use consistent absolute pressure and in-situ liquid rate.")
h=head(tvd,density)

if mode=="Pressure traverse":
    st.markdown("<div class='hero'>Same rate. Different pressure response.</div>",unsafe_allow_html=True)
    base=State(320,18,30,1.3,h)
    if not solve(base).flowing:
        st.error("No positive baseline rate with the selected assumptions.")
        st.stop()
    target=st.slider("Target matched rate decline (%)",5,55,25,step=5)
    plot(matched_replay(base,target/100,tvd),"matched_presentation")
    st.caption("A: productivity loss only · B: outflow resistance increase only. Replay shows paired steady-state operating points, not physical time. Data are synthetic.")

elif mode=="Well tests":
    st.markdown("<div class='hero'>Turn measured well tests into a pressure budget.</div>",unsafe_allow_html=True)
    st.caption("Upload two or more stabilized observations from one well, or explore the synthetic sample.")
    up=st.file_uploader("Upload CSV",type=["csv"],help="Use the supplied template; no company data is included.")
    st.download_button("Download sample CSV",demo_data().to_csv(index=False),file_name="nodeshift_sample.csv",mime="text/csv")
    try: df=load_csv(up) if up else demo_data()
    except (ValueError,TypeError,pd.errors.ParserError) as e:
        st.error(str(e));st.stop()
    c1,c2=st.columns(2)
    old=c1.selectbox("Baseline observation",df.label.tolist(),index=0)
    new=c2.selectbox("Current observation",df.label.tolist(),index=min(1,len(df)-1))
    if old==new:st.warning("The same observation is selected; all modeled changes will be zero.")
    try:
        base=from_row(df.loc[df.label==old].iloc[0],h)
        current=from_row(df.loc[df.label==new].iloc[0],h)
    except ValueError as e:
        st.error(str(e));st.stop()
    diagnostics(base,current,"field")
    with st.expander("Input data & row-level QC"):
        results=[]
        for _,row in df.iterrows():
            try:
                s=from_row(row,h)
                p=solve(s);results.append({"label":row.label,"apparent_PI":s.pi,"effective_K":s.resistance,"rate_residual_bpd":p.rate-row.rate_bpd,"status":"Pass"})
            except ValueError as e:results.append({"label":row.label,"status":str(e)})
        st.dataframe(pd.DataFrame(results),hide_index=True,width="stretch")
        st.caption("QC checks consistency with the assumed model, not measurement accuracy. The calibrated rate residual is a numerical closure check.")

elif mode=="Scenario lab":
    st.markdown("<div class='hero'>Explore competing production constraints.</div>",unsafe_allow_html=True)
    st.caption("Change one or several model inputs, then compare signed rate contributions.")
    with st.expander("Edit reference well"):
        ref=st.columns(4)
        base=State(ref[0].number_input("Reference Pr (bar abs)",1.,1000.,320.),ref[1].number_input("Reference PI",.1,200.,18.),ref[2].number_input("Reference WHP (bar abs)",1.,900.,30.),ref[3].number_input("Reference K",0.,1000.,1.3),h)
    x,y,z,w=st.columns(4)
    pr=x.number_input("Reservoir pressure (bar abs)",min_value=1.0,max_value=1000.0,value=305.0,step=5.0)
    pi=y.number_input("PI (bbl/d/bar)",min_value=.1,max_value=200.0,value=14.0,step=.5)
    whp=z.number_input("WHP (bar abs)",min_value=1.0,max_value=900.0,value=37.0,step=1.0)
    resistance=w.number_input("Effective K (bar/kbpd²)",min_value=0.0,max_value=1000.0,value=4.0,step=.1)
    current=State(pr,pi,whp,resistance,h)
    if not solve(current).flowing:
        st.warning("No positive flowing operating point in the model. The zero-rate result is a model constraint, not a shut-in pressure calculation.")
    diagnostics(base,current,"scenario")

else:
    st.markdown("<div class='hero'>Transparent engineering assumptions.</div>",unsafe_allow_html=True)
    st.markdown("**Single-phase nodal model**")
    st.latex(r"P_{wf,IPR}=P_r-q/J")
    st.latex(r"P_{wf,out}=P_{wh}+\rho gH/10^5+K(q/1000)^2")
    st.latex(r"q=\frac{2(P_r-P_{wh}-\rho gH/10^5)}{1/J+\sqrt{(1/J)^2+4(K/10^6)(P_r-P_{wh}-\rho gH/10^5)}}")
    st.markdown("""
- **Calibration:** apparent PI = q/(Pr − Pwf); effective K = (Pwf − WHP − hydrostatic pressure)/(q/1000)².
- **Attribution:** exact Shapley decomposition over all 16 baseline/current combinations. Four signed contributions sum to modeled rate change; interactions are shared rather than assigned arbitrarily by change order.
- **Replay:** independent steady-state solutions along a linear parameter path; it is not a time-dependent well model.
- **Limits:** fixed-density liquid, linear IPR, quadratic effective outflow loss and common TVD. No multiphase correlations, gas lift, ESP, choke model, PVT, skin estimation, transient response or safety-envelope checks. The pressure traverse assumes distributed uniform losses. K is an aggregate resistance, not a particular obstruction diagnosis.
- **Data:** pressure values are absolute. Rates must be measured/converted to in-situ liquid bbl/d. Do not upload confidential field data to a public app. This model is a portfolio research prototype, not an operational recommendation system.
- **Validation:** analytic identities, inverse calibration, matched-rate scenarios, no-positive-flow handling and additive closure are covered by the repository's tests.
""")
    st.markdown("[Nodal analysis background — SLB Oilfield Review](https://www.slb.com/resource-library/oilfield-review/defining-series/defining-integrated-asset-modeling)")
    st.markdown("[Friction pressure loss background — Darcy-Weisbach](https://www.engineeringtoolbox.com/minor-pressure-loss-ducts-pipes-d_624.html)")
st.divider()
st.caption("NodeShift v0.3 · Single-phase screening prototype · No operational use without independent calibration and engineering validation")
