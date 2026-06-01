"""训练浏览器可用的紧凑随机森林并导出为单一 model.json(含问卷规格、人格映射)。"""
import json, numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import cross_val_score, StratifiedKFold
from src import persona as P

SEED = 42
df = pd.read_csv("data/processed/nfcs_2009_2024_tracking_with_labels.csv", low_memory=False)

# ---- 问卷规格:用户可作答的题(value 对应 NFCS 真实编码)----
NUM, CAT = "numeric", "categorical"
QUIZ = [
 {"field":"A3a","type":CAT,"q":"你的年龄段?","opts":{1:"18–24 岁",2:"25–34 岁",3:"35–44 岁",4:"45–54 岁",5:"55–64 岁",6:"65 岁及以上"}},
 {"field":"A50a","type":CAT,"q":"你的性别?","opts":{1:"男",2:"女"}},
 {"field":"A5","type":NUM,"q":"你的最高学历?","opts":{1:"高中以下",2:"高中",3:"职业教育/证书",4:"大专在读",5:"大专",6:"本科",7:"研究生及以上"}},
 {"field":"A8","type":NUM,"q":"你的家庭年收入大致处于?(人民币)","opts":{1:"5 万以下",2:"5–10 万",3:"10–15 万",4:"15–20 万",5:"20–30 万",6:"30–50 万",7:"50–80 万",8:"80–120 万",9:"120–200 万",10:"200 万以上"}},
 {"field":"A9","type":CAT,"q":"你目前的就业状态?","opts":{1:"自雇/自由职业",2:"全职受雇",3:"兼职受雇",4:"操持家务",5:"在校学生",6:"因病/残退出",7:"暂时失业",8:"已退休"}},
 {"field":"Ea_1","type":CAT,"q":"你是否拥有自住房?","opts":{1:"拥有",2:"租住/其他"}},
 {"field":"B14","type":CAT,"q":"你是否持有非退休类投资(股票/债券/基金等)?","opts":{1:"持有",2:"没有"}},
 {"field":"C1","type":CAT,"q":"你是否参加了职工基本养老保险或企业(职业)年金?","opts":{1:"参加了",2:"没有"}},
 {"field":"C4","type":CAT,"q":"你是否有个人养老金账户或商业养老保险(非单位提供)?","opts":{1:"有",2:"没有"}},
 {"field":"F1","type":NUM,"q":"你持有的信用卡数量大致?","opts":{7:"没有(0 张)",1:"1 张",2:"2–3 张",3:"4–8 张",4:"9–12 张",5:"13–20 张",6:"20 张以上"}},
 {"field":"J1","type":NUM,"q":"你对当前财务状况的满意度?(1 很不满意 → 10 非常满意)","opts":{i:str(i) for i in range(1,11)}},
 {"field":"J3","type":CAT,"q":"过去一年你的收支情况?","opts":{1:"有结余(支出<收入)",2:"入不敷出(支出>收入)",3:"收支基本持平"}},
 {"field":"J32","type":NUM,"q":"你对自己信用记录的评价?","opts":{1:"很差",2:"较差",3:"一般",4:"良好",5:"很好"}},
 {"field":"M1_1","type":NUM,"q":"“我很擅长打理日常财务” 的认同度?(1 完全不同意 → 7 完全同意)","opts":{i:str(i) for i in range(1,8)}},
 {"field":"M4","type":NUM,"q":"你对自己整体金融知识的评价?(1 很低 → 7 很高)","opts":{i:str(i) for i in range(1,8)}},
 {"field":"M20","type":CAT,"q":"你就读的学校或工作单位是否开设过理财/金融教育课程?你参加了吗?","opts":{3:"没有开设过",1:"开设过,但我没参加",2:"开设过,我参加了"}},
]
MISSING = {98, 99, 98.0, 99.0}

# ---- 构建固定列布局 + 编码器 ----
def build_layout():
    layout=[]
    for item in QUIZ:
        f=item["field"]
        if item["type"]==NUM:
            col=pd.to_numeric(df[f],errors="coerce").replace(list(MISSING),np.nan)
            med=float(np.nanmedian(col))
            layout.append({"kind":"num","field":f,"impute":med})
        else:
            cats=[int(k) for k in item["opts"].keys()]
            for c in cats:
                layout.append({"kind":"onehot","field":f,"cat":c})
    return layout

LAYOUT = build_layout()
FNAMES = [(c["field"] if c["kind"]=="num" else f'{c["field"]}={c["cat"]}') for c in LAYOUT]

def encode_row(row):
    v=[]
    for c in LAYOUT:
        x=row.get(c["field"])
        try: x=float(x)
        except (TypeError,ValueError): x=np.nan
        if x in MISSING: x=np.nan
        if c["kind"]=="num":
            v.append(c["impute"] if (x is None or np.isnan(x)) else x)
        else:
            v.append(1.0 if (x==c["cat"]) else 0.0)
    return v

def encode_df(d):
    return np.array([encode_row(r) for r in d[[*{c['field'] for c in LAYOUT}]].to_dict("records")],dtype=float)

# 更快的向量化编码
def encode_fast(d):
    cols={}
    for c in LAYOUT:
        s=pd.to_numeric(d[c["field"]],errors="coerce")
        s=s.where(~s.isin(list(MISSING)))
        if c["kind"]=="num":
            cols_key=f'{c["field"]}__num'
            cols[len(cols)]=s.fillna(c["impute"]).to_numpy(float)
        else:
            cols[len(cols)]=(s==c["cat"]).astype(float).to_numpy()
    return np.column_stack([cols[i] for i in range(len(cols))])

TASKS={"literacy":("lit_class",["低","中","高"]),
       "risk":("risk_class",["保守","平衡","进取"]),
       "resilience":("resilience_class",["脆弱","韧性充足"])}

RF_PARAMS={"literacy":dict(max_depth=10),"risk":dict(max_depth=11),"resilience":dict(max_depth=12)}

def export_tree(t):
    cl,cr,fe,th,val=t.children_left,t.children_right,t.feature,t.threshold,t.value
    nodes=[]
    for i in range(t.node_count):
        if cl[i]==-1:  # leaf
            p=val[i][0]; p=(p/p.sum()).round(4).tolist()
            nodes.append({"v":p})
        else:
            nodes.append({"f":int(fe[i]),"t":round(float(th[i]),4),"l":int(cl[i]),"r":int(cr[i])})
    return nodes

model={"version":1,"features":[{"field":i["field"],"type":i["type"],"q":i["q"],
        "opts":[{"value":int(k),"label":v} for k,v in i["opts"].items()]} for i in QUIZ],
       "layout":LAYOUT,"feature_names":FNAMES,"tasks":{}}

for task,(target,classes) in TASKS.items():
    sub=df.dropna(subset=[target]).copy()
    # 子采样训练以控时/控大小(分层 60k)
    if len(sub)>60000:
        sub=sub.groupby(target,group_keys=False,observed=True).sample(frac=60000/len(sub),random_state=SEED)
    X=encode_fast(sub); y=sub[target].to_numpy()
    rf=RandomForestClassifier(n_estimators=60,min_samples_leaf=30,max_features="sqrt",
                              class_weight="balanced",n_jobs=-1,random_state=SEED,**RF_PARAMS[task])
    # 交叉验证给出诚实精度
    cv=StratifiedKFold(5,shuffle=True,random_state=SEED)
    f1=cross_val_score(rf,X,y,cv=cv,scoring="f1_macro",n_jobs=-1).mean()
    acc=cross_val_score(rf,X,y,cv=cv,scoring="balanced_accuracy",n_jobs=-1).mean()
    rf.fit(X,y)
    model["tasks"][task]={"classes":[str(c) for c in rf.classes_],
                          "trees":[export_tree(e.tree_) for e in rf.estimators_],
                          "cv_macro_f1":round(float(f1),3),"cv_bal_acc":round(float(acc),3),
                          "n_train":int(len(sub))}
    print(f"{task}: classes={list(rf.classes_)} cv_macroF1={f1:.3f} cv_balAcc={acc:.3f} trees=60 nodes/tree~{np.mean([e.tree_.node_count for e in rf.estimators_]):.0f}")

# ---- 人格映射 + 元数据 ----
grid={}
for (lit,risk),(cn,en,desc) in P.PERSONA_GRID.items():
    m=P.PERSONA_META[cn]
    grid[f"{lit}|{risk}"]={"name_cn":cn,"name_en":en,"emblem":m["emblem"],"emoji":m["emoji"],
                           "color":m["color"],"tagline":m["tagline"],"long":m["long"]}
model["persona_grid"]=grid
model["resilience_levels"]={"脆弱":{"label":"脆弱","desc":"应急缓冲较薄,需优先建立 3 个月应急金、理清债务。"},
                            "韧性充足":{"label":"韧性充足","desc":"具备较好的抗风险缓冲,可稳步推进投资与长期规划。"}}

import os; os.makedirs("export",exist_ok=True)
json.dump(model,open("export/model.json","w"),ensure_ascii=False,separators=(",",":"))
sz=os.path.getsize("export/model.json")/1024
print(f"\n[导出] export/model.json  {sz:.0f} KB  特征列={len(LAYOUT)}  人格={len(grid)}")
