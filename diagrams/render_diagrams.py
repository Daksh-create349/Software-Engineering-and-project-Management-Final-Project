
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, FancyArrowPatch, Rectangle, Polygon
from matplotlib.path import Path as ArrowPath

ROOT=Path(__file__).resolve().parent
NAVY,BLUE,MUTED,LINE,LIGHT,RED,GREEN=("#17365d","#245b91","#59636e","#c3cfdb","#eff4f8","#a14422","#287d45")
plt.rcParams.update({"font.family":"DejaVu Sans","svg.fonttype":"none"})

def canvas(title,subtitle,vertical=6):
    fig,ax=plt.subplots(figsize=(12,vertical))
    fig.subplots_adjust(left=.045,right=.96,top=.83,bottom=.09)
    fig.text(.05,.94,title,fontsize=20,color=NAVY,weight="bold")
    fig.text(.05,.884,subtitle,fontsize=10,color=MUTED)
    ax.set(xlim=(0,12),ylim=(0,8))
    ax.axis("off")
    return fig,ax

def finish(name,fig):
    for ext in ("png","svg","pdf"):
        fig.savefig(ROOT/f"{name}.{ext}",dpi=220,facecolor="white")
    plt.close(fig)

def box(ax,x,y,label,w=1.7,h=.65,kind="rect",color=NAVY):
    if kind=="use":
        patch=Ellipse((x,y),w,h,fc=LIGHT,ec=color,lw=1.25,zorder=3)
    elif kind=="diamond":
        patch=Polygon([(x-w/2,y),(x,y+h/2),(x+w/2,y),(x,y-h/2)],fc=LIGHT,ec=color,zorder=3)
    else:
        patch=Rectangle((x-w/2,y-h/2),w,h,fc=LIGHT,ec=color,lw=1.25,zorder=3)
    ax.add_patch(patch)
    ax.text(x,y,label,ha="center",va="center",fontsize=9.1,color=NAVY,zorder=4)
    return (x,y,w,h)

def arrow(ax,a,b,label="",color=MUTED,bend=0,style="-|>"):
    ax.add_patch(FancyArrowPatch(a,b,arrowstyle=style,mutation_scale=12,color=color,lw=1.13,
                                connectionstyle=f"arc3,rad={bend}",zorder=2))
    if label:
        x=(a[0]+b[0])/2+(b[1]-a[1])*bend*.27
        y=(a[1]+b[1])/2-(b[0]-a[0])*bend*.37
        vertical=abs(b[0]-a[0])<.12
        ax.text(x+(.14 if vertical else 0),y+(0 if vertical else .11),label,
                ha="left" if vertical else "center",va="center" if vertical else "bottom",fontsize=7.9,color=color,
                bbox=dict(fc="white",ec="none",pad=.5),zorder=5)

def edge(ax,a,b,label="",color=MUTED,bend=0,style="-|>"):
    x,y,aw,ah=a
    u,v,bw,bh=b
    dx,dy=u-x,v-y
    horiz=abs(dx)/max(aw,.01)>abs(dy)/max(ah,.01)
    start=(x+(aw/2 if dx>0 else -aw/2),y) if horiz else (x,y+(ah/2 if dy>0 else -ah/2))
    end=(u-(bw/2 if dx>0 else -bw/2),v) if horiz else (u,v-(bh/2 if dy>0 else -bh/2))
    arrow(ax,start,end,label,color,bend,style)

def diagram(name,title,subtitle,items,links,height=6.7,boundary=False):
    fig,ax=canvas(title,subtitle,height)
    if boundary:
        ax.add_patch(Rectangle((1.92,.28),8.1,7.45,fill=False,ec=LINE,lw=1.3))
        ax.text(2.04,7.45,"CertiSeva",color=NAVY,weight="bold")
    n={}
    for key,x,y,label,*spec in items:
        n[key]=box(ax,x,y,label,*spec)
    for start,end,label,*opts in links:
        edge(ax,n[start],n[end],label,*opts)
    finish(name,fig)

def usecases():
    items=[(key,x,y,label,2.8,.62,"use") for key,x,y,label in [
      ("u1",4,6.7,"UC1 Sign in"),("u2",4,5.55,"UC2 Prepare application"),("u3",4,4.41,"UC3 Assisted application"),
      ("u4",7.88,5.55,"UC4 Upload evidence"),("u5",7.88,4.41,"UC5 Mock payment"),("u6",7.88,3.3,"UC6 Assign Talathi"),
      ("u7",4,3.3,"UC7 Verify and forward"),("u8",4,2.18,"UC8 Request correction"),("u9",7.88,2.18,"UC9 Decide"),
      ("u10",7.88,1.03,"UC10 Sign and deliver"),("u11",4,1.03,"UC11 Track and notify"),("u12",7.88,6.7,"Collector oversight")]]
    items += [(key,x,y,label,1.57,.56) for key,x,y,label in [
      ("c",.91,6.25,"Citizen"),("o",.91,4.41,"Centre operator"),("t",.91,3.3,"Talathi"),("p",.91,1.03,"Tracking user"),
      ("a",11.08,6.7,"Collector"),("g",11.08,4.41,"Mock gateway"),("th",11.08,2.18,"Tehsildar"),("s",11.08,1.03,"Signing worker")]]
    links=[(x,y,"",MUTED,0,"-") for x,y in [("c","u1"),("c","u2"),("o","u3"),("t","u7"),("p","u11"),
          ("a","u12"),("g","u5"),("th","u9"),("s","u10")]]
    links += [("u3","u2","«include»",BLUE),("u2","u4","«include»",BLUE),("u5","u6","«include» on success",BLUE),
              ("u8","u7","«extend»",BLUE),("u10","u9","«extend» on approval",BLUE)]
    diagram("01_Use_Case","Use case diagram","Primary use cases and supplementary administration",items,links,boundary=True)

def classes():
    items=[(key,x,y,label,2.75,1.0) for key,x,y,label in [
       ("u",1.6,6.4,"User\nid, email, role, active"),("s",1.6,4.5,"Session\ndigest, expiry"),
       ("a",5.95,6.4,"Application\nref, state, owner, assigned"),("d",5.95,4.45,"Details\nkind, residence, income\nmodel_dump()"),
       ("doc",10.45,7.0,"Document\nref, kind, media, content"),("pay",10.45,5.2,"Payment\nid, outcome, key, amount"),
       ("cert",10.45,3.4,"Certificate\nnumber, PDF, signature"),("e",1.6,2.7,"Audit event\nactor, state, stamp"),
       ("w",4.2,1.1,"Workflow\ntransition(), complete()"),("sig",8.0,1.1,"Certificate adapter\nissue(), verify()")]]
    links=[("u","a","owner 1 → 0..*"),("u","s","1 → 0..*"),("a","d","contains 1"),
           ("a","doc","owns 0..*"),("a","pay","owns 0..*"),("a","cert","owns 0..1"),("w","a","transitions"),
           ("w","sig","uses"),("sig","cert","creates / checks")]
    fig,ax=canvas("Class diagram","Persistent records, typed input and domain services",6.7)
    nodes={key:box(ax,x,y,label,width,height) for key,x,y,label,width,height in items}
    for source,target,label in links:
        if (source,target)!=("w","a"):
            edge(ax,nodes[source],nodes[target],label)
    route(ax,[(2.975,6.26),(3.28,6.26),(3.28,2.70),(2.975,2.70)],"actor",(3.50,3.58),MUTED)
    route(ax,[(3.85,1.6),(3.85,5.52),(5.24,5.52),(5.24,5.90)],"transitions",(4.5,5.58),MUTED)
    finish("02_Class",fig)

def sequence():
    fig,ax=canvas("Sequence diagram","Apply for a certificate and receive it digitally",8)
    names=["Citizen","Intake API","Mock payment","Talathi","Tehsildar","Signing worker"]
    xs=[.9,2.95,5.03,7.05,9.15,11.1]
    for x,name in zip(xs,names):
        box(ax,x,7.65,name,1.64,.48)
        ax.vlines(x,.05,7.4,lw=1,color=LINE,linestyle="dashed")
    messages=[
      (0,1,"Save draft and upload evidence",False),(0,1,"Declare and begin payment",False),
      (1,2,"Simulate outcome",False),(2,1,"Pending / failed: retry",True),
      (2,1,"Successful confirmation",False),(1,3,"Assign least-loaded active Talathi",False),
      (3,1,"Correction: return with reason",True),(0,1,"Resubmit corrected evidence",True),
      (3,4,"Forward report",False),(4,1,"Reject with reason, or approve",False),
      (4,5,"Sign approved PDF",False),(5,4,"Failure: retry signing",True),(5,1,"PDF + signature",False),
      (1,0,"Commit Issued; notify",False),(0,1,"Download certificate",False)]
    for i,(source,target,label,alt) in enumerate(messages):
        y=7.06-i*.468
        arrow(ax,(xs[source],y),(xs[target],y),label,RED if alt else BLUE)
    finish("03_Sequence",fig)

def route(ax, points, label="", position=None, color=BLUE):
    path = ArrowPath(points, [ArrowPath.MOVETO] + [ArrowPath.LINETO] * (len(points) - 1))
    ax.add_patch(FancyArrowPatch(path=path, arrowstyle="-|>", mutation_scale=13,
                                color=color, linewidth=1.3, zorder=2))
    if label:
        ax.text(*position, label, ha="center", va="bottom", color=color, fontsize=8.4,
                bbox={"fc":"white", "ec":"none", "pad":.7}, zorder=5)


def activity():
    fig, ax = canvas("Activity diagram", "Applicant, portal, Talathi and Tehsildar swimlanes", 11)
    ax.set_ylim(.55,14.9)
    cols = [1.5,4.5,7.5,10.5]
    for x,name in zip(cols,["Citizen / centre","Portal / signer","Talathi","Tehsildar"]):
        ax.add_patch(Rectangle((x-1.47,.72),2.94,14.0,fill=False,ec=LINE))
        ax.add_patch(Rectangle((x-1.47,14.03),2.94,.69,facecolor=LIGHT,edgecolor=LINE))
        ax.text(x,14.38,name,ha="center",va="center",weight="bold",color=NAVY,fontsize=10)

    for c,y,label,kind in [
        (0,13.5,"●  Start","rect"),(0,12.15,"Enter fields and evidence","rect"),
        (1,12.15,"Complete?","diamond"),(1,10.63,"Payment successful?","diamond"),
        (0,10.63,"Retry payment","rect"),(1,8.98,"Assign Talathi","rect"),(2,8.98,"Review evidence","rect"),
        (2,7.48,"Correction required?","diamond"),(0,7.48,"Correct and resubmit","rect"),
        (2,5.95,"Record recommendation","rect"),(3,5.95,"Approved?","diamond"),
        (3,7.48,"Reject with reason  ◎","rect"),(1,4.73,"Signature valid?","diamond"),
        (2,4.73,"Signature Pending","rect"),(3,3.12,"Retry signature","rect"),
        (1,1.77,"Issue certificate","rect"),(0,1.77,"Download PDF  ◎","rect"),
    ]:
        box(ax,cols[c],y,label,2.30,.70,kind)

    routes = [
        ([(1.5,13.15),(1.5,12.5)],"",None,BLUE),
        ([(2.65,12.15),(3.35,12.15)],"",None,BLUE),
        ([(4.5,12.50),(4.5,13.06),(2.18,13.06),(2.18,12.5)],"No: amend draft",(3.32,13.12),RED),
        ([(4.5,11.8),(4.5,10.98)],"Yes",(4.79,11.28),BLUE),
        ([(3.35,10.63),(2.65,10.63)],"No",(3.0,10.81),RED),
        ([(1.5,10.28),(1.5,9.87),(3.63,9.87),(3.63,10.54)],"New attempt",(2.44,9.93),RED),
        ([(4.5,10.28),(4.5,9.33)],"Yes",(4.8,9.71),BLUE),
        ([(5.65,8.98),(6.35,8.98)],"",None,BLUE),
        ([(7.5,8.63),(7.5,7.83)],"",None,BLUE),
        ([(6.35,7.48),(2.65,7.48)],"Yes: return with reason",(4.50,7.57),RED),
        ([(1.5,7.83),(1.5,8.25),(6.08,8.25),(6.08,8.81),(6.35,8.81)],"Resubmitted evidence",(4.22,8.32),RED),
        ([(7.5,7.13),(7.5,6.30)],"No",(7.79,6.64),BLUE),
        ([(8.65,5.95),(9.35,5.95)],"",None,BLUE),
        ([(10.5,6.30),(10.5,7.13)],"No",(10.80,6.64),RED),
        ([(10.5,5.60),(10.5,5.30),(4.5,5.30),(4.5,5.08)],"Yes: request signature",(7.54,5.38),BLUE),
        ([(5.65,4.73),(6.35,4.73)],"No",(6.0,4.89),RED),
        ([(7.5,4.38),(7.5,3.12),(9.35,3.12)],"",None,RED),
        ([(10.5,2.77),(10.5,2.30),(5.91,2.30),(5.91,4.555),(5.075,4.555)],"",None,RED),
        ([(4.5,4.38),(4.5,2.12)],"Yes",(4.13,3.08),GREEN),
        ([(3.35,1.77),(2.65,1.77)],"",None,GREEN),
    ]
    for points,label,position,color in routes:
        route(ax,points,label,position,color)
    finish("04_Activity",fig)


def states():
    fig,ax=canvas("Application state diagram","Payment, review, decision and signature transitions",8.5)
    ax.set_ylim(.52,12.8)
    for x,y,label in [
        (1.4,11.1,"Draft"),(4.4,11.1,"Payment Pending"),(7.4,11.1,"Submitted"),
        (10.4,11.1,"Under Verification"),(7.4,9.35,"Correction Required"),
        (10.4,7.48,"Verified"),(7.4,7.48,"Pending Approval"),
        (4.4,7.48,"Rejected"),(7.4,4.73,"Approved"),(10.4,4.73,"Signature Pending"),
        (7.4,2.15,"Issued"),
    ]:
        box(ax,x,y,label,2.28,.70)
    ax.text(1.4,12.33,"●",color=NAVY,ha="center",va="center")
    for points,label,position,color in [
        ([(1.4,12.18),(1.4,11.45)],"",None,BLUE),
        ([(2.54,11.1),(3.26,11.1)],"Complete",(2.90,11.29),BLUE),
        ([(5.54,11.1),(6.26,11.1)],"Paid",(5.90,11.29),BLUE),
        ([(8.54,11.1),(9.26,11.1)],"Start",(8.90,11.29),BLUE),
        ([(3.98,11.45),(3.98,12.05),(4.82,12.05),(4.82,11.45)],"Failed or pending",(4.4,12.15),RED),
        ([(10.03,10.75),(10.03,9.35),(8.54,9.35)],"Request correction",(9.29,9.54),RED),
        ([(7.4,9.70),(7.4,10.75)],"Resubmit",(7.96,10.13),RED),
        ([(10.74,10.75),(10.74,7.83)],"Eligible and checked",(9.72,8.56),BLUE),
        ([(9.26,7.48),(8.54,7.48)],"Forward",(8.90,7.66),BLUE),
        ([(11.54,11.1),(11.87,11.1),(11.87,6.22),(7.75,6.22),(7.75,7.13)],"Recommend rejection",(9.80,6.35),RED),
        ([(6.26,7.48),(5.54,7.48)],"Reject",(5.90,7.66),RED),
        ([(7.05,7.13),(7.05,5.08)],"Approve",(6.57,5.93),GREEN),
        ([(8.54,4.73),(9.26,4.73)],"Sign fails",(8.90,4.91),RED),
        ([(9.98,5.08),(9.98,5.68),(10.82,5.68),(10.82,5.08)],"Retry fails",(10.4,5.79),RED),
        ([(7.4,4.38),(7.4,2.50)],"Signed",(7.02,3.38),GREEN),
        ([(10.4,4.38),(10.4,2.15),(8.54,2.15)],"Signed on retry",(9.48,2.35),GREEN),
        ([(7.4,1.80),(7.4,1.24)],"",None,GREEN),
        ([(4.4,7.13),(4.4,6.48)],"",None,RED),
    ]:
        route(ax,points,label,position,color)
    ax.text(7.4,1.05,"◎",ha="center",va="center",color=NAVY)
    ax.text(4.4,6.28,"◎",ha="center",va="center",color=NAVY)
    finish("05_State",fig)


def scheduling():
    fig,ax=canvas("Activity-on-node network","Elapsed weeks at each activity node. Orange traces the critical path.",5.4)
    coords=[("A",.9,4,"2 wk  |  0–2"),("B",2.9,6.4,"1 wk  |  2–3"),
        ("C",4.9,6.4,"4 wk  |  3–7"),("D",2.9,2.15,"3 wk  |  2–5"),
        ("E",4.9,2.15,"3 wk  |  5–8"),("F",7.0,4,"2 wk  |  8–10"),
        ("G",9.0,4,"1 wk  |  10–11"),("H",11.0,4,"1 wk  |  11–12")]
    n={k:box(ax,x,y,k+"\n"+l,1.55,1.05,color=RED if k not in "BC" else BLUE) for k,x,y,l in coords}
    for a,b in ["AB","BC","CF","AD","DE","EF","FG","GH"]:
        edge(ax,n[a],n[b],color=RED if a+b not in ("AB","BC","CF") else BLUE)
    ax.text(6,.75,"A–D–E–F–G–H · 12 weeks",ha="center",fontsize=15,color=RED,weight="bold")
    finish("06_Network",fig)

    fig,ax=plt.subplots(figsize=(12,6.5))
    fig.subplots_adjust(left=.29,right=.95,top=.82,bottom=.15)
    fig.text(.06,.93,"Baseline Gantt",fontsize=20,color=NAVY,weight="bold")
    fig.text(.06,.88,"Task bars in elapsed weeks. Every diamond represents a zero-duration checkpoint.",fontsize=10,color=MUTED)
    rows=[(0,2,"A  Requirements"),(2,3,"B  Form design"),(3,7,"C  Intake module"),(2,5,"D  Verification workflow"),
          (5,8,"E  Signature integration"),(8,10,"F  Testing"),(10,11,"G  Staff training"),(11,12,"H  Go-live")]
    for i,(a,b,label) in enumerate(rows):
        ax.barh(i,b-a,left=a,color=RED if i not in (1,2) else BLUE,height=.46,zorder=3)
        ax.scatter([b],[i],marker="D",s=45,color=NAVY,edgecolor="white",zorder=4)
        ax.text(b+.17,i,str(b),va="center",fontsize=9)
    ax.set_yticks(range(8),[x[2] for x in rows]);ax.invert_yaxis();ax.set_xticks(range(17))
    ax.set_xlim(0,16.25);ax.grid(axis="x",color=LINE,alpha=.6)
    ax.axvline(16,color=NAVY,lw=1.5,ls="--");ax.set_xlabel("Week 0 to week 16 approximate deadline")
    ax.spines[["top","right","left"]].set_visible(False);ax.tick_params(axis="y",length=0)
    finish("07_Gantt",fig)

def capacity():
    fig,axs=plt.subplots(2,3,figsize=(12,7.4))
    fig.subplots_adjust(left=.08,right=.96,top=.82,bottom=.09,hspace=.65,wspace=.52)
    fig.text(.06,.93,"Verification capacity and visit targets",fontsize=20,color=NAVY,weight="bold")
    fig.text(.06,.879,"Case-study planning inputs and calculated results",fontsize=10,color=MUTED)
    def bars(ax,title,labels,numbers,unit=""):
        ax.bar(labels,numbers,color=[BLUE,RED,BLUE,RED][:len(labels)],width=.56)
        ax.set_ylim(0,max(numbers)*1.22);ax.set_title(title,color=NAVY,fontsize=10,weight="bold")
        for i,num in enumerate(numbers):
            ax.text(i,num+max(numbers)*.04,f"{num:,}"+unit,ha="center",fontsize=8)
        ax.spines[["right","top","left"]].set_visible(False);ax.set_yticks([]);ax.tick_params(axis="x",labelsize=8,length=0)
    bars(axs[0,0],"Monthly volume",["Demand","Capacity"],[5500,6160])
    bars(axs[0,1],"Daily volume",["Demand","Capacity"],[250,280])
    bars(axs[0,2],"Capacity share",["Used","Spare"],[89.29,10.71],"%")
    bars(axs[1,0],"Staffing capacity",["14","13","12","11"],[6160,5720,5280,4840])
    axs[1,0].axhline(5500,color=NAVY,ls="--",lw=1)
    bars(axs[1,1],"Projected monthly visits",["Current","Target max"],[17600,5500])
    axs[1,2].axis("off")
    axs[1,2].text(.03,.72,"660",color=RED,weight="bold",fontsize=29)
    axs[1,2].text(.03,.52,"spare reviews per month\nwith all 14 Talathis",color=NAVY,fontsize=10)
    finish("08_Capacity",fig)

def risks():
    fig,ax=canvas("Probability–impact matrix","Exposure = probability × impact · Low 1–5 · Medium 6–12 · High 15–25",6.4)
    ids={(4,5):"R01",(4,4):"R02 R03",(3,5):"R04 R05",(4,3):"R06",(3,4):"R07",
         (2,5):"R08",(3,3):"R09 R10\nR11 R12 R13",(2,4):"R14"}
    for p in range(1,6):
        for i in range(1,6):
            x=1.52+i*1.54;y=.28+p*1.3
            score=p*i;color="#f8e3dd" if score>=15 else "#faefd9" if score>=6 else "#e6f0e8"
            ax.add_patch(Rectangle((x-.77,y-.65),1.52,1.27,fc=color,ec="white"))
            ax.text(x-.65,y+.37,str(score),fontsize=8,color=MUTED)
            ax.text(x,y-.05,ids.get((p,i),"—"),ha="center",va="center",fontsize=9,color=NAVY,weight="bold")
    for i in range(1,6):
        ax.text(1.52+i*1.54,.63,str(i),ha="center")
        ax.text(1.93,.28+i*1.3,str(i),ha="center",va="center")
    ax.text(6.15,0,"Impact",ha="center",color=NAVY,weight="bold")
    ax.text(.8,4.45,"Probability",rotation=90,color=NAVY,weight="bold",ha="center")
    finish("09_Risk_Matrix",fig)

def supporting(name,title,subtitle,items,links):
    fig,ax=canvas(title,subtitle,5.2)
    nodes={key:box(ax,x,y,label,2.16,1.0) for key,x,y,label in items}
    for x,y,label in links:
        edge(ax,nodes[x],nodes[y],label,BLUE)
    finish(name,fig)

usecases();classes();sequence();activity();states();scheduling();capacity();risks()
supporting("10_Architecture","Architecture and component view","Single FastAPI deployment, local signer process and persisted SQLite storage",
    [("browser",1.4,4,"Browser UI"),("api",4.35,4,"FastAPI routes"),
     ("domain",7.35,6.25,"Domain and workflow"),("data",10.5,6.25,"SQLite storage"),
     ("auth",7.35,4,"Auth and administration"),("worker",7.35,1.8,"Certificate adapter"),("key",10.5,1.8,"PDF signing worker")],
    [("browser","api","HTTP"),("api","domain","state commands"),("api","auth","session / role"),
     ("domain","data","transaction"),("api","worker","PDF operations"),("worker","key","process JSON")])
supporting("11_ERD","Entity-relationship view","Implemented tables and key relationships",
    [("u",1.5,6,"users\nPK id"),("s",1.5,2.7,"sessions\nFK user_id"),("a",5.9,6,"applications\nPK ref • FK owner / assigned"),
     ("e",5.9,2.7,"audit\nFK actor / ref"),("d",10.45,7.0,"documents\nPK ref + kind"),
     ("p",10.45,4.6,"payments\nunique ref + key"),("c",10.45,2.1,"certificates\nunique ref")],
    [("u","s","1 to many"),("u","a","1 to many"),("u","e","actor"),("a","e","0 to many"),
     ("a","d","1 to many"),("a","p","1 to many"),("a","c","0 or 1")])
supporting("12_Deployment","Deployment view","Local workstation or one Docker Compose service with a mounted data directory",
    [("browser",1.5,4.4,"Computer browser"),("server",4.55,4.4,"Uvicorn / FastAPI\nloopback port 8000"),
     ("data",7.55,6.2,"Data directory\nSQLite"),
     ("process",7.55,2.2,"Signing subprocess"),("key",10.5,2.2,"Data directory\nEd25519 key files")],
    [("browser","server","HTTP"),("server","data","SQL reads/writes"),("server","process","local execution"),("process","key","read/generate")])
supporting("13_DFD_Context","Context level data-flow diagram","External actors and boundary exchanges",
    [("applicant",1.45,6.05,"Citizen or centre"),("officer",1.45,2.1,"Talathi / Tehsildar"),
     ("portal",5.95,4.15,"0  CertiSeva portal"),("collector",10.5,6,"Collector"),
     ("verifier",10.5,2.15,"Public verifier")],
    [("applicant","portal","details, proof, follow-up"),("officer","portal","review and decision"),
     ("portal","collector","metrics, audit, CSV"),("verifier","portal","number or PDF")])
supporting("14_DFD_Level_1","Level 1 data-flow diagram","Logical decomposition and local stores",
    [("intake",1.45,6.1,"1  Intake and payments"),("work",4.5,6.1,"2  Verify and decide"),
     ("issue",7.5,6.1,"3  Issue and deliver"),("public",10.5,6.1,"4  Track and check"),
     ("records",2.9,2.1,"D1 Applications, documents,\npayments and audit"),
     ("certs",9.1,2.1,"D2 Certificate PDF\nand signature")],
    [("intake","work","paid application"),("work","issue","approval"),("issue","public","issued record"),
     ("intake","records","intake record"),("work","records","state and audit"),("issue","certs","signed bytes"),
     ("public","certs","lookup")])

