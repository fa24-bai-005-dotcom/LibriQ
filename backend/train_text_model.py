"""Select a TF-IDF baseline on validation data and safely deploy it after held-out testing."""
from __future__ import annotations
import argparse, json, os, tempfile
from datetime import datetime, timezone
from pathlib import Path
import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.linear_model import LogisticRegression, SGDClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC

ROOT=Path(__file__).resolve().parent
ARTIFACTS=ROOT/'model_artifacts'

def make_model(kind):
    if kind=='logistic_regression': clf=LogisticRegression(max_iter=1200,class_weight='balanced')
    elif kind=='multinomial_nb': clf=MultinomialNB(alpha=.5)
    elif kind=='linear_svc': clf=LinearSVC(class_weight='balanced')
    else: clf=SGDClassifier(loss='modified_huber',max_iter=1800,class_weight='balanced',random_state=42)
    features=FeatureUnion([
        ('word',TfidfVectorizer(ngram_range=(1,2),max_features=100000,min_df=2,sublinear_tf=True)),
        ('char',TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5),max_features=100000,min_df=2,sublinear_tf=True))
    ])
    return Pipeline([('features',features),('classifier',clf)])

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('csv',help='Reviewed CSV with text,label; optional source/event_id enables group split')
    parser.add_argument('--test-size',type=float,default=.2)
    parser.add_argument('--random-state',type=int,default=42)
    args=parser.parse_args()
    if not .1<=args.test_size<=.4: raise SystemExit('--test-size must be between 0.10 and 0.40')
    path=Path(args.csv)
    if not path.exists(): raise SystemExit(f'Dataset file not found: {path}')
    frame=pd.read_csv(path)
    if not {'text','label'}.issubset(frame.columns): raise SystemExit('CSV must contain columns named text and label')
    keep=[c for c in ['text','label','source','event_id'] if c in frame.columns]
    frame=frame[keep].dropna(subset=['text','label']).copy()
    frame['text']=frame['text'].astype(str).str.strip()
    frame['label']=frame['label'].astype(str).str.strip().str.lower()
    frame=frame[frame.text.str.len()>=20].drop_duplicates(subset=['text']).reset_index(drop=True)
    if frame.label.nunique()<2 or frame.label.value_counts().min()<10:
        raise SystemExit('Need at least two labels and ten unique samples per label for train/validation/test evaluation')
    labels=sorted(frame.label.unique())
    group_col=next((c for c in ('event_id','source') if c in frame and frame[c].nunique()>=3),None)
    split_note='Random stratified train/held-out test split; use an external source/event-aware test for generalization claims.'
    if group_col:
        groups=frame[group_col].fillna('unknown').astype(str)
        tr_idx,te_idx=next(GroupShuffleSplit(n_splits=1,test_size=args.test_size,random_state=args.random_state).split(frame.text,frame.label,groups))
        train_frame,test_frame=frame.iloc[tr_idx],frame.iloc[te_idx]
        if train_frame.label.nunique()==2 and test_frame.label.nunique()==2:
            split_note=f'Group split by {group_col}; groups are held apart between training and final test.'
        else:
            train_frame,test_frame=train_test_split(frame,test_size=args.test_size,random_state=args.random_state,stratify=frame.label)
            split_note='Group split did not preserve both labels; used a stratified fallback. External test is still required.'
    else:
        train_frame,test_frame=train_test_split(frame,test_size=args.test_size,random_state=args.random_state,stratify=frame.label)
    # Select the candidate using validation data only; final test remains untouched until selection is complete.
    if group_col and split_note.startswith('Group split by'):
        g=train_frame[group_col].fillna('unknown').astype(str)
        fit_idx,val_idx=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=args.random_state+1).split(train_frame.text,train_frame.label,g))
        fit_frame,val_frame=train_frame.iloc[fit_idx],train_frame.iloc[val_idx]
        if fit_frame.label.nunique()<2 or val_frame.label.nunique()<2:
            fit_frame,val_frame=train_test_split(train_frame,test_size=.2,random_state=args.random_state+1,stratify=train_frame.label)
    else:
        fit_frame,val_frame=train_test_split(train_frame,test_size=.2,random_state=args.random_state+1,stratify=train_frame.label)
    validation=[]
    for name in ['logistic_regression','multinomial_nb','linear_svc','sgd_modified_huber']:
        candidate=make_model(name)
        candidate.fit(fit_frame.text,fit_frame.label)
        pred=candidate.predict(val_frame.text)
        validation.append({'model':name,'validation_macro_f1':float(f1_score(val_frame.label,pred,average='macro')),
                           'validation_accuracy':float(accuracy_score(val_frame.label,pred))})
    validation.sort(key=lambda x:(x['validation_macro_f1'],x['validation_accuracy']),reverse=True)
    selected=validation[0]['model']
    deployed=make_model(selected)
    deployed.fit(train_frame.text,train_frame.label)
    final_pred=deployed.predict(test_frame.text)
    cm=confusion_matrix(test_frame.label,final_pred,labels=labels)
    report=classification_report(test_frame.label,final_pred,output_dict=True,zero_division=0)
    version=datetime.now(timezone.utc).strftime('%Y%m%d.%H%M%S')
    name_map={'logistic_regression':'TF-IDF word+character Logistic Regression','multinomial_nb':'TF-IDF word+character Multinomial Naive Bayes','linear_svc':'TF-IDF word+character Linear SVM','sgd_modified_huber':'TF-IDF word+character SGD Modified Huber'}
    bundle={'model':deployed,'model_name':name_map[selected],'model_version':version,'labels':labels}
    fpr=fnr=None
    if len(labels)==2:
        fpr=float(cm[0,1]/max(1,cm[0].sum()))
        fnr=float(cm[1,0]/max(1,cm[1].sum()))
    metrics={'accuracy':float(accuracy_score(test_frame.label,final_pred)),
        'macro_f1':float(f1_score(test_frame.label,final_pred,average='macro')),
        'macro_precision':float(precision_score(test_frame.label,final_pred,average='macro',zero_division=0)),
        'macro_recall':float(recall_score(test_frame.label,final_pred,average='macro',zero_division=0)),
        'false_positive_rate':fpr,'false_negative_rate':fnr,'confusion_matrix':cm.tolist(),'labels_order':labels,
        'classification_report':report,'samples_total':int(len(frame)),'train_samples':int(len(train_frame)),
        'validation_samples':int(len(val_frame)),'test_samples':int(len(test_frame)),'created_at':datetime.now(timezone.utc).isoformat(),
        'dataset_file':path.name,'model_version':version,'model_name':name_map[selected],
        'selected_by':'validation macro-F1; final test was not used for model selection','validation_comparison':validation,
        'split_note':split_note,'warning':'Metrics describe this dataset and split only; they are not a factual truth score.'}
    ARTIFACTS.mkdir(parents=True,exist_ok=True)
    # Candidate artifact must deserialize and produce a test prediction before atomic replacement.
    with tempfile.TemporaryDirectory(dir=ARTIFACTS) as tmp:
        candidate_path=Path(tmp)/'candidate.joblib'
        metrics_path=Path(tmp)/'metrics.json'
        joblib.dump(bundle,candidate_path)
        loaded=joblib.load(candidate_path)
        loaded['model'].predict(['TruthLens candidate validation sample with enough words to perform a safe prediction.'])
        metrics_path.write_text(json.dumps(metrics,indent=2),encoding='utf-8')
        os.replace(candidate_path,ARTIFACTS/'text_classifier.joblib')
        os.replace(metrics_path,ARTIFACTS/'text_classifier_metrics.json')
    print(json.dumps({'deployed_model':name_map[selected],'model_version':version,'metrics':metrics},indent=2))

if __name__=='__main__': main()
