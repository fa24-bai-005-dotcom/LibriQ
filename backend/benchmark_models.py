"""Compare TF-IDF text baselines on one held-out split without changing the deployed model."""
from __future__ import annotations
import argparse, json, time
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression, SGDClassifier
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, classification_report, confusion_matrix

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'model_artifacts'

def make_model(kind):
    if kind=='logistic_regression': clf=LogisticRegression(max_iter=1000,class_weight='balanced')
    elif kind=='multinomial_nb': clf=MultinomialNB(alpha=.5)
    elif kind=='linear_svc': clf=LinearSVC(class_weight='balanced')
    else: clf=SGDClassifier(loss='modified_huber',max_iter=1500,class_weight='balanced',random_state=42)
    return Pipeline([('tfidf',TfidfVectorizer(ngram_range=(1,2),max_features=100000,min_df=2,sublinear_tf=True)),('classifier',clf)])

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('csv'); ap.add_argument('--text-column',default='text'); ap.add_argument('--label-column',default='label'); ap.add_argument('--test-size',type=float,default=.2); a=ap.parse_args()
    frame=pd.read_csv(a.csv)
    if not {a.text_column,a.label_column}.issubset(frame.columns): raise SystemExit(f"CSV needs {a.text_column!r} and {a.label_column!r} columns")
    frame=frame[[a.text_column,a.label_column]].dropna(); frame.columns=['text','label']; frame.text=frame.text.astype(str).str.strip(); frame.label=frame.label.astype(str).str.lower().str.strip(); frame=frame[(frame.text.str.len()>=20)].drop_duplicates('text')
    if frame.label.nunique()<2 or frame.label.value_counts().min()<5: raise SystemExit('Need at least two classes and five samples per class')
    xtr,xte,ytr,yte=train_test_split(frame.text,frame.label,test_size=a.test_size,random_state=42,stratify=frame.label)
    OUT.mkdir(exist_ok=True); rows=[]
    for name in ['logistic_regression','multinomial_nb','linear_svc','sgd_modified_huber']:
        model=make_model(name); started=time.perf_counter(); model.fit(xtr,ytr); elapsed=time.perf_counter()-started; pred=model.predict(xte)
        item={'model':name,'accuracy':float(accuracy_score(yte,pred)),'macro_f1':float(f1_score(yte,pred,average='macro')),'macro_precision':float(precision_score(yte,pred,average='macro',zero_division=0)),'macro_recall':float(recall_score(yte,pred,average='macro',zero_division=0)),'training_seconds':round(elapsed,3),'classification_report':classification_report(yte,pred,output_dict=True,zero_division=0),'confusion_matrix':confusion_matrix(yte,pred,labels=sorted(frame.label.unique())).tolist()}
        rows.append(item)
    rows.sort(key=lambda x:(x['macro_f1'],x['accuracy']),reverse=True); best=rows[0]['model']
    result={'status':'completed','dataset':Path(a.csv).name,'samples':len(frame),'train_samples':len(xtr),'test_samples':len(xte),'labels':sorted(frame.label.unique()),'split':'shared stratified random split; use source/event-aware external test before generalization claims','best_model':best,'models':rows,'created_at':datetime.now(timezone.utc).isoformat(),'warning':'Scores describe only this dataset and split. They are not a factual truth score. Benchmarking does not deploy a model; use train_text_model.py for a validated atomic deployment.'}
    (OUT/'model_comparison.json').write_text(json.dumps(result,indent=2),encoding='utf-8'); print(json.dumps({'best_model':best,'comparison_file':str(OUT/'model_comparison.json'),'models':[{k:v for k,v in x.items() if k!='classification_report'} for x in rows]},indent=2))
if __name__=='__main__': main()
