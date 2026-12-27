"""Aggregate-only output for the historical archive. No customer-level exports."""
import json,os
from zipfile import ZipFile
from datetime import date,timedelta
from collections import Counter,defaultdict
from decimal import Decimal
from pathlib import Path
from .real import ROOT,rows,digest
from .cubes import olist

def build(path):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.model_selection import GroupShuffleSplit
    from sklearn.metrics import balanced_accuracy_score
    import numpy as np
    with ZipFile(path) as z:
        def read(k):return rows(z,'olist_'+k+'_dataset.csv')
        buyers={r['customer_id']:r['customer_unique_id'] for r in read('customers')}
        payments=Counter()
        for r in read('order_payments'):
            payments[r['order_id']]+=int(Decimal(r['payment_value'])*100)
        customer=defaultdict(list)
        delivery={}
        months=Counter()
        for r in read('orders'):
            if r['order_status']!='delivered':continue
            k=r['order_id']
            day=date.fromisoformat(r['order_purchase_timestamp'][:10])
            customer[buyers[r['customer_id']]].append((day,payments[k]))
            months[str(day)[:7]]+=payments[k]
            if r['order_delivered_customer_date'] and r['order_estimated_delivery_date']:
                delivery[k]='On time' if r['order_delivered_customer_date'][:10]<=r['order_estimated_delivery_date'][:10] else 'Late'
        asof=max(max(v)[0] for v in customer.values())+timedelta(days=1)
        segments=defaultdict(lambda:[0,0,0,0])
        for v in customer.values():
            rec=(asof-max(v)[0]).days
            spend=sum(x[1] for x in v)
            name=('Recent' if rec<=90 else 'Older')+' · '+('repeat' if len(v)>1 else 'single')+' · '+('R$200+' if spend>=20000 else 'under R$200')
            a=segments[name]
            for i,x in enumerate([1,len(v),spend,rec]):a[i]+=x
        rfm=[[k,n,f,round(r/n),f'{m/100:,.2f}'] for k,(n,f,m,r) in sorted(segments.items())]
        text=[];scores=[];groups=[]
        reviews=defaultdict(lambda:[0,0])
        for r in read('order_reviews'):
            oid=r['order_id']
            score=int(r['review_score'])
            if oid in delivery:
                a=reviews[delivery[oid]]
                a[0]+=1
                a[1]+=int(score>=4)
            comment=r['review_comment_message'].strip().lower()
            if comment:
                text.append(comment);scores.append(score);groups.append(comment)
    x=np.array(text)
    y=np.array(scores)
    eligible=np.flatnonzero(y!=3)
    a,b=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=42).split(eligible,groups=x[eligible]))
    train,test=eligible[a],eligible[b]
    model=make_pipeline(TfidfVectorizer(max_features=18000,ngram_range=(1,2),min_df=4),
                        LogisticRegression(class_weight='balanced',max_iter=300,random_state=42,solver='liblinear'))
    model.fit(x[train],y[train]>=4)
    acc=balanced_accuracy_score(y[test]>=4,model.predict(x[test]))
    prob=model.predict_proba(x)[:,1]
    sentiment=[['Positive',int(sum(prob>=.65))],['Uncertain',int(sum((prob>.35)&(prob<.65)))],['Negative',int(sum(prob<=.35))]]
    # Backtest one-step predictions on the final four complete months.
    from sklearn.linear_model import Ridge
    import pandas as pd
    keys=sorted(months)[1:-1]
    if len(keys)<12 or len(pd.period_range(keys[0],keys[-1],freq='M'))!=len(keys):
        keys=sorted(months)[-19:-1]
    assert len(keys)>=12 and len(pd.period_range(keys[0],keys[-1],freq='M'))==len(keys)
    vals=np.array([months[k]/100 for k in keys])
    def predict(i):
        xx=np.array([[j,*list(vals[j-3:j]/100000)] for j in range(3,i+1)])
        return max(0,float(Ridge(alpha=10).fit(xx[:-1],vals[3:i]).predict(xx[-1:])[0]))
    err=np.mean([abs(predict(i)-vals[i]) for i in range(len(vals)-4,len(vals))])
    naive=np.mean(abs(np.diff(vals[-5:])))
    result=dict(hash=digest(path),asof=str(asof),rfm=rfm,sentiment=sentiment,n=len(text),test=len(test),
        accuracy=round(float(acc)*100,1),reviews=[[k,n,p,round(p*100/n,2)] for k,(n,p) in sorted(reviews.items())],
        series=[(k,round(v,2)) for k,v in zip(keys,vals)],forecast=f'{predict(len(vals)):,.2f}',
        target=str(pd.Period(keys[-1],freq='M')+1),err=f'{err:,.2f}',naive=f'{naive:,.2f}',better=bool(err<naive))
    dest=ROOT/'study.json'
    dest.with_suffix('.tmp').write_text(json.dumps(result,allow_nan=False))
    dest.with_suffix('.tmp').replace(dest)
    return result
