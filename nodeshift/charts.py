"""Plotly charts; animation represents parameter interpolation, not physical time."""
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from .engine import solve, interpolate, LABELS

CYAN="#145aca"; AMBER="#c65a13"; PURPLE="#b5a0ff"; BASE="#76869b"
RED="#c53f59"; GREEN="#008168"; GRID="#dfe7ef"; TEXT="#314258"
def style(fig,height=430):
    fig.update_layout(template="plotly_white",paper_bgcolor="#ffffff",plot_bgcolor="#ffffff",
        font=dict(family="Inter, Arial, sans-serif",color=TEXT,size=12),
        margin=dict(l=55,r=25,t=45,b=55),height=height,legend=dict(orientation="h",y=1.12,x=0),
        hoverlabel=dict(bgcolor="#eaf3ff"),uirevision="nodeshift")
    fig.update_xaxes(gridcolor=GRID,zerolinecolor=GRID)
    fig.update_yaxes(gridcolor=GRID,zerolinecolor=GRID)
    return fig

def nodal(base,current):
    b,c=solve(base),solve(current)
    qmax=max(b.rate,c.rate,100)*1.35
    qs=np.linspace(0,qmax,160)
    fig=go.Figure()
    for s,tag,color,dash in [(base,"Baseline",BASE,"dash"),(current,"Current",CYAN,"solid")]:
        fig.add_scatter(x=qs,y=[s.inflow(q) for q in qs],name=f"{tag} IPR",line=dict(color=color,dash=dash,width=2.5))
        fig.add_scatter(x=qs,y=[s.outflow(q) for q in qs],name=f"{tag} outflow",line=dict(color=AMBER if tag=="Current" else color,dash="solid" if tag=="Current" else "dot",width=2.5))
        p=solve(s)
        if p.flowing:
            fig.add_scatter(x=[p.rate],y=[p.pwf],mode="markers",name=f"{tag} point",marker=dict(size=11,color=color,line=dict(color="#ffffff",width=2)))
    fig.update_xaxes(title="Liquid rate (bbl/d)",range=[0,qmax])
    fig.update_yaxes(title="Bottomhole pressure (bar abs)")
    return style(fig)

def contribution(base,current,values):
    b,c=solve(base),solve(current)
    v=list(values.values())
    fig=go.Figure(go.Waterfall(x=["Baseline",*[LABELS[k] for k in values],"Current"],
        measure=["absolute",*["relative"]*len(v),"total"],y=[b.rate,*v,0],
        connector=dict(line=dict(color=BASE,dash="dot")),increasing=dict(marker=dict(color=GREEN)),
        decreasing=dict(marker=dict(color=RED)),totals=dict(marker=dict(color=CYAN)),
        text=[f"{b.rate:,.0f}",*[f"{x:+,.0f}" for x in v],f"{c.rate:,.0f}"],
        textposition="outside",cliponaxis=False))
    fig.update_yaxes(title="Liquid rate (bbl/d)",rangemode="tozero")
    fig.update_layout(showlegend=False)
    return style(fig,380)

def replay(base, current, tvd):
    b,c=solve(base),solve(current)
    qmax=max(b.rate,c.rate,100)*1.25
    qs=np.linspace(0,qmax,100); depths=np.linspace(0,tvd,70)
    def series(s):
        p=solve(s)
        profile = [s.wellhead_bar + (s.head_bar+s.resistance*(p.rate/1000)**2)*z/tvd for z in depths] if p.flowing else [None]*len(depths)
        return [
          go.Scatter(x=qs,y=[s.inflow(q) for q in qs],mode="lines",name="IPR",line=dict(color=CYAN,width=3)),
          go.Scatter(x=qs,y=[s.outflow(q) for q in qs],mode="lines",name="Outflow",line=dict(color=AMBER,width=3)),
          go.Scatter(x=[p.rate] if p.flowing else [],y=[p.pwf] if p.flowing else [],mode="markers",name="Operating point",marker=dict(size=14,color=GREEN,line=dict(color="#ffffff",width=2))),
          go.Scatter(x=profile,y=depths,mode="lines",name="Current pressure profile",line=dict(color=CYAN,width=3)),
          go.Scatter(x=[p.pwf] if p.flowing else [],y=[tvd] if p.flowing else [],mode="markers",name="Flowing BHP",marker=dict(size=13,color=GREEN),showlegend=False)]
    fig=make_subplots(rows=1,cols=2,subplot_titles=("Nodal operating point","Well pressure traverse"),horizontal_spacing=.15)
    for i,trace in enumerate(series(base)):fig.add_trace(trace,row=1,col=1 if i<3 else 2)
    bp=[base.wellhead_bar+(base.head_bar+base.resistance*(b.rate/1000)**2)*z/tvd for z in depths] if b.flowing else [None]*len(depths)
    fig.add_trace(go.Scatter(x=bp,y=depths,name="Baseline profile",line=dict(color=BASE,dash="dash")),row=1,col=2)
    states=[interpolate(base,current,i/30) for i in range(31)]
    frames=[]
    for i,s in enumerate(states):
        p=solve(s)
        headline=f"Replay · {i/30:.0%} of parameter change · {p.rate:,.0f} bbl/d"
        if p.flowing: headline+=f" · Pwf {p.pwf:.1f} bar"
        else: headline+=" · no positive flowing point"
        frames.append(go.Frame(name=str(i),data=series(s),traces=list(range(5)),layout=go.Layout(title=dict(text=headline))))
    fig.frames=frames
    pvals=[v for s in states for v in (s.inflow(qmax),s.inflow(0),s.outflow(0),s.outflow(qmax))]
    fig.update_xaxes(title="Liquid rate (bbl/d)",range=[0,qmax],row=1,col=1)
    fig.update_yaxes(title="Pressure (bar abs)",range=[min(pvals)-5,max(pvals)+5],row=1,col=1)
    fig.update_xaxes(title="Pressure (bar abs)",range=[0,max(pvals)+5],row=1,col=2)
    fig.update_yaxes(title="TVD (m)",range=[tvd,0],row=1,col=2)
    style(fig,500)
    fig.update_layout(title=dict(text=f"Replay · baseline · {b.rate:,.0f} bbl/d",x=0.01),
       margin=dict(l=55,r=25,t=95,b=125),legend=dict(y=1.14),
       updatemenus=[dict(type="buttons",direction="left",x=0,y=-.19,xanchor="left",yanchor="top",
          buttons=[dict(label="▶ Play",method="animate",args=[None,dict(frame=dict(duration=130,redraw=True),transition=dict(duration=0),fromcurrent=False)]),
                   dict(label="Ⅱ Pause",method="animate",args=[[None],dict(frame=dict(duration=0,redraw=False),mode="immediate")])],
          bgcolor="#edf2fa",font=dict(color="#15345b"))],
       sliders=[dict(active=0,x=.22,len=.75,y=-.18,currentvalue=dict(prefix="Parameter change: "),steps=[
           dict(label=f"{i/30:.0%}" if i%5==0 else "",method="animate",args=[[str(i)],dict(mode="immediate",frame=dict(duration=0,redraw=True),transition=dict(duration=0))]) for i in range(31)])])
    return fig

def matched_replay(base, decline, tvd):
    """Two one-factor scenarios forced to the same rate at every frame."""
    from .engine import matched_cases
    p0=solve(base)
    qmax=p0.rate*1.25
    qs=np.linspace(0,qmax,120); depths=np.linspace(0,tvd,65)
    def traces(fraction):
        a,b=matched_cases(base,decline*fraction);pa,pb=solve(a),solve(b)
        def profile(s,p):
            return [s.wellhead_bar+(p.pwf-s.wellhead_bar)*z/tvd for z in depths]
        return [
            go.Scatter(x=qs,y=[a.inflow(q) for q in qs],name="A · IPR",line=dict(color=CYAN,width=3)),
            go.Scatter(x=qs,y=[b.outflow(q) for q in qs],name="B · Outflow",line=dict(color=AMBER,width=3)),
            go.Scatter(x=[pa.rate],y=[pa.pwf],name="A · Point",mode="markers",marker=dict(color=CYAN,size=13)),
            go.Scatter(x=[pb.rate],y=[pb.pwf],name="B · Point",mode="markers",marker=dict(color=AMBER,size=13)),
            go.Scatter(x=profile(a,pa),y=depths,name="A · Pressure traverse",line=dict(color=CYAN,width=3),showlegend=False),
            go.Scatter(x=profile(b,pb),y=depths,name="B · Pressure traverse",line=dict(color=AMBER,width=3),showlegend=False)]
    fig=make_subplots(rows=1,cols=2,subplot_titles=("Same rate, different flowing BHP","Pressure traverse · depth"),horizontal_spacing=.15)
    for i,t in enumerate(traces(0)):
        fig.add_trace(t,row=1,col=1 if i<4 else 2)
    fig.add_trace(go.Scatter(x=qs,y=[base.inflow(q) for q in qs],name="Baseline IPR",line=dict(color=BASE,dash="dash")),row=1,col=1)
    fig.add_trace(go.Scatter(x=qs,y=[base.outflow(q) for q in qs],name="Baseline outflow",line=dict(color=BASE,dash="dot")),row=1,col=1)
    fig.add_trace(go.Scatter(x=[base.wellhead_bar+(p0.pwf-base.wellhead_bar)*z/tvd for z in depths],y=depths,name="Baseline pressure",line=dict(color=BASE,dash="dash"),showlegend=False),row=1,col=2)
    frames=[]
    for i in range(31):
        f=i/30
        a,b=matched_cases(base,decline*f);pa,pb=solve(a),solve(b)
        title=f"Rate decline {decline*f:.0%} · Both {pa.rate:,.0f} bbl/d · ΔPwf {abs(pb.pwf-pa.pwf):.1f} bar"
        frames.append(go.Frame(name=str(i),data=traces(f),traces=list(range(6)),layout=go.Layout(title=dict(text=title))))
    fig.frames=frames
    a,b=matched_cases(base,decline)
    ymax=max(base.reservoir_bar,b.outflow(qmax)); ymin=min(a.inflow(qmax),base.outflow(0))
    style(fig,590)
    fig.update_layout(title=dict(text=f"Baseline · both {p0.rate:,.0f} bbl/d",x=.01),
       margin=dict(l=65,r=25,t=95,b=125),legend=dict(y=1.14),
       updatemenus=[dict(type="buttons",direction="left",x=0,y=-.17,xanchor="left",yanchor="top",
          buttons=[dict(label="▶ Play",method="animate",args=[None,dict(frame=dict(duration=180,redraw=True),transition=dict(duration=0),fromcurrent=False)]),
          dict(label="Ⅱ Pause",method="animate",args=[[None],dict(frame=dict(duration=0,redraw=False),mode="immediate")])],
          bgcolor="#edf2fa",font=dict(color="#15345b"))],
       sliders=[dict(active=0,x=.23,len=.74,y=-.17,currentvalue=dict(prefix="Matched rate loss: "),steps=[
          dict(label=f"{decline*i/30:.0%}" if i%5==0 else "",method="animate",args=[[str(i)],dict(mode="immediate",frame=dict(duration=0,redraw=True),transition=dict(duration=0))]) for i in range(31)])])
    fig.update_xaxes(title="Liquid rate (bbl/d)",range=[0,qmax],row=1,col=1)
    fig.update_yaxes(title="Flowing BHP (bar abs)",range=[ymin-5,ymax+5],row=1,col=1)
    fig.update_xaxes(title="Pressure (bar abs)",range=[0,max(solve(b).pwf,p0.pwf)+15],row=1,col=2)
    fig.update_yaxes(title="TVD (m)",range=[tvd,0],row=1,col=2)
    return fig
