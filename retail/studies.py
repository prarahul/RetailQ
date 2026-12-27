"""Only release aggregate observations. Study scopes are deliberately independent."""
from collections import defaultdict,Counter
from pathlib import Path
from zipfile import ZipFile
from datetime import timedelta
import json,shutil,tempfile
from .real import ROOT,rows,chunks,digest

def block(title,head,items,note):
    return dict(title=title,head=head.split('|'),rows=list(items),note=note)
def save(key,study):
    path=ROOT/'raw'/(key+'.zip')
    h=digest(path)
    if h!=json.loads((ROOT/(key+'.json')).read_text())['sha256']:raise ValueError('Refresh source before study')
    with ZipFile(path) as z:result=study(z)
    result.update(hash=h,key=key)
    dest=ROOT/(key+'-study.json')
    dest.with_suffix('.tmp').write_text(json.dumps(result,allow_nan=False,default=int))
    dest.with_suffix('.tmp').replace(dest)
    print(key,result['headline'],flush=True)

def uci(z):
    from openpyxl import load_workbook
    customers=defaultdict(lambda:defaultdict(int))
    months=Counter()
    active=defaultdict(set)
    with tempfile.TemporaryFile() as f:
        with z.open(next(p for p in z.namelist() if p.lower().endswith('.xlsx'))) as src:
            shutil.copyfileobj(src,f)
        f.seek(0)
        book=load_workbook(f,read_only=True,data_only=True)
        for sheet in book:
            for inv,sku,name,q,dt,p,buyer,region in sheet.iter_rows(min_row=2,max_col=8,values_only=True):
                if not hasattr(dt,'date') or not p or not q or p<0 or q<0 or not buyer or not inv:continue
                day=dt.date()
                if sheet!=book.worksheets[0] and day<cut:continue
                amount=round(p*100)*q
                customers[buyer][day,inv]+=amount
                month=str(day)[:7]
                months[month]+=amount
                active[month].add(buyer)
            if sheet==book.worksheets[0]:cut=max(max(v)[0] for v in customers.values())+timedelta(days=1)
        book.close()
    end=max(max(v)[0] for v in customers.values())+timedelta(days=1)
    cohorts=defaultdict(lambda:[0]*4)
    for v in customers.values():
        r=(end-max(v)[0]).days
        m=sum(v.values())
        label=('Recent' if r<=90 else 'Older')+(' · repeat' if len(v)>1 else ' · single')+(' · £500+' if m>=50000 else ' · under £500')
        for i,x in enumerate([1,len(v),r,m]):cohorts[label][i]+=x
    labels=sorted(months)
    retention=[]
    for a,b in zip(labels,labels[1:]):
        n=len(active[a]);ret=len(active[a]&active[b])
        retention.append([b,n,ret,round(ret*100/n,2)])
    seq=[months[k]/100 for k in labels[:-1]]
    def estimate(v):return sum(v[-3:])/3
    err=sum(abs(estimate(seq[:i])-seq[i]) for i in range(len(seq)-4,len(seq)))/4
    return dict(headline=f'{len(customers):,} identified buyers · {sum(len(v)>1 for v in customers.values()):,} purchased on multiple invoices.',
        note=f'Positive priced purchases with buyer IDs only. Credits excluded. Worksheet two starts at {cut} to avoid overlapping dates. This study differs from net sales in Sales analytics.',
        metric='Gross identified purchases · GBP',trend=[[k,months[k]/100] for k in labels],blocks=[
        block('Buyer segments','Segment|Buyers|Invoices|Mean days since purchase|Spend · GBP',
              [[k,n,f,round(r/n),round(m/100,2)] for k,(n,f,r,m) in sorted(cohorts.items())],
              f'As of {end}. Recent means within 90 days. Spend is lifetime gross purchases in the study.'),
        block('Monthly retention','Month|Prior buyers|Returned|Retention %',retention,'Share of the preceding month’s buyers purchasing again. Final month may be partial.'),
        block('Historical forecast','Target|Estimate · GBP|Backtest MAE · GBP',[[labels[-1],round(estimate(seq),2),round(err,2)]],'Three-month moving average. Mean absolute error across four prior rolling tests. The final partial month is excluded from training.')])

def build(k):
    save(k,globals()[k])

def instacart(z):
    import numpy as np
    from scipy.sparse import csr_matrix
    products={int(r['product_id']):r['product_name'] for r in rows(z,'products.csv')}
    n=max(products)+1
    counts=np.zeros(n,dtype='int64');again=counts.copy()
    cols=['order_id','product_id','reordered']
    for df in chunks(z,'order_products__prior.csv',cols):
        counts+=np.bincount(df.product_id,minlength=n)
        again+=np.bincount(df.product_id[df.reordered==1],minlength=n)
    top=counts.argsort()[-40:][::-1]
    mapping=np.full(n,-1);mapping[top]=np.arange(len(top))
    xx=[];yy=[]
    for df in chunks(z,'order_products__prior.csv',cols[:2]):
        ids=mapping[df.product_id];sel=ids>=0
        xx.append(df.order_id.to_numpy()[sel]);yy.append(ids[sel])
    x=np.concatenate(xx);y=np.concatenate(yy)
    matrix=csr_matrix((np.ones(len(x),dtype='int32'),(x,y)),shape=(int(max(x))+1,len(top)))
    pairs=(matrix.T@matrix).toarray()
    baskets=0
    for df in chunks(z,'orders.csv',['eval_set']):baskets+=int((df.eval_set=='prior').sum())
    rec=[]
    for i,p in enumerate(top):
        options=[(int(pairs[i,j])*baskets/(float(counts[p])*counts[t]),int(pairs[i,j]),t) for j,t in enumerate(top) if i!=j and pairs[i,j]>=500]
        if options:
            lift,num,t=max(options)
            rec.append([products[p],products[t],num,round(num*100/counts[p],2),round(lift,2)])
    base=again.sum()/counts.sum()
    pred=(again+100*base)/(counts+100)
    err=naive=total=0
    for df in chunks(z,'order_products__train.csv',cols):
        err+=float(((pred[df.product_id]-df.reordered)**2).sum())
        naive+=float(((base-df.reordered)**2).sum())
        total+=len(df)
    return dict(headline=f'{baskets:,} prior baskets · {rec[0][0]} pairs with {rec[0][1]} in {rec[0][3]}% of baskets containing it.',
        metric='Prior product lines · thousands',trend=[[products[p],round(counts[p]/1000,2)] for p in top[:10]],
        note='Counts describe purchases, not money. Suggestions use observed co-occurrence in prior orders. Reorder estimates describe an item already in a basket.',
        blocks=[block('Basket recommendations','With|Suggest|Shared baskets|Confidence %|Lift',rec,'Highest lift among 40 frequent products, minimum 500 shared baskets. Lift compares co-occurrence to independence.'),
        block('Reorder estimates','Product|Prior lines|Estimated repeat %',[[products[p],int(counts[p]),round(100*pred[p],2)] for p in top[:15]],'Historical reorder rate smoothed with 100 observations at the global rate.'),
        block('Prediction check','Held-out lines|Product Brier score|Global baseline',[[total,round(err/total,4),round(naive/total,4)]],'Lower is better. Evaluated against reorder labels from the separate train file, using prior orders only for estimation.')])

def walmart(z):
    from datetime import date
    weeks=Counter();holiday={};stores=Counter();season=defaultdict(list)
    for r in rows(z,'train.csv'):
        k=r['Date'];v=round(float(r['Weekly_Sales'])*100)
        weeks[k]+=v;stores[int(r['Store'])]+=v;holiday[k]=r['IsHoliday'].lower()=='true'
    groups=[]
    for k,v in weeks.items():season[k[5:7]].append(v)
    for flag in [True,False]:
        a=[v for k,v in weeks.items() if holiday[k]==flag]
        groups.append(['Holiday' if flag else 'Regular',len(a),round(sum(a)/100/len(a),2)])
    delta=(groups[0][2]/groups[1][2]-1)*100
    trend=[[date(2000,int(m),1).strftime('%b'),round(sum(v)/len(v)/100,2)] for m,v in sorted(season.items())]
    return dict(headline=f'Holiday weeks averaged {delta:+.1f}% versus regular weeks across {len(weeks)} observed weeks.',
        note='Weekly totals include all observed departments and negative adjustments. Calendar timing, store mix and promotion schedules may also explain differences.',
        metric='Mean weekly sales by calendar month · USD',trend=trend,
        blocks=[block('Holiday comparison','Week type|Weeks|Mean weekly sales · USD',groups,'Descriptive difference across all stores. No causal effect is implied.'),
        block('Store performance','Store|Total sales · USD|Contribution %',[[k,v/100,round(100*v/sum(stores.values()),2)] for k,v in stores.most_common()],'Store identifiers are anonymised.'),
        block('Seasonality','Month|Mean weekly sales · USD',trend,'Week-ending dates determine calendar month. Averages adjust for differing numbers of weeks.')])

def journey(z):
    import pandas as pd
    catalog={int(r['PRODUCT_ID']):r['BRAND'] for r in rows(z,'product.csv')}
    brands=defaultdict(Counter);weekly=Counter();promo=defaultdict(Counter)
    spend=Counter();baskets=defaultdict(set)
    for df in chunks(z,'transaction_data.csv',['household_key','BASKET_ID','WEEK_NO','PRODUCT_ID','SALES_VALUE','RETAIL_DISC','QUANTITY']):
        df['amount']=(df.SALES_VALUE*100).round().astype('int64')
        df['kind']=df.PRODUCT_ID.map(catalog).fillna('Other')
        df['offer']=df.RETAIL_DISC<0
        weekly.update(df.groupby('WEEK_NO').amount.sum().to_dict())
        spend.update(df.groupby('household_key').amount.sum().to_dict())
        for (h,b),amt in df.groupby(['household_key','kind']).amount.sum().items():brands[h][b]+=amt
        for h,b in df[['household_key','BASKET_ID']].drop_duplicates().itertuples(index=False,name=None):baskets[h].add(b)
        for flag,g in df.groupby('offer'):
            promo[flag].update(dict(n=len(g),amount=int(g.amount.sum())))
    freq=defaultdict(list);loyalty=Counter()
    for h,v in spend.items():
        n=len(baskets[h])
        freq['1–49' if n<50 else '50–99' if n<100 else '100+'].append(v)
        a=brands[h]['Private'];b=brands[h]['National']
        if a+b>0:loyalty['Private ≥75%' if a/(a+b)>=.75 else 'National ≥75%' if b/(a+b)>=.75 else 'Mixed']+=1
    totals=sum(spend.values())
    return dict(headline=f'{len(spend):,} households · {sum(map(len,baskets.values())):,} household baskets · USD {totals/100:,.2f} recorded spend.',
        metric='Panel sales · USD by week',trend=[[f'Week {k}',v/100] for k,v in sorted(weekly.items())],
        note='Households are anonymised. Differences in product mix and basket size can affect comparisons.',
        blocks=[block('Household frequency','Baskets per household|Households|Mean spend · USD',[[k,len(freq[k]),round(sum(freq[k])/len(freq[k])/100,2)] for k in ['1–49','50–99','100+'] if freq[k]],'Counts use distinct baskets per household across the full panel.'),
        block('Promotion comparison','Retail discount|Lines|Mean sales per line · USD',[[('Yes' if flag else 'No'),v['n'],round(v['amount']/v['n']/100,2)] for flag,v in sorted(promo.items())],'A negative retail discount marks a discounted line. Coupons are separate. This comparison cannot isolate incremental promotion lift.'),
        block('Brand-type preference','Spend concentration|Households|Share %',[[k,v,round(100*v/sum(loyalty.values()),2)] for k,v in loyalty.most_common()],'Based on private versus national brand spend among households with positive classified spend. Individual brand loyalty is unavailable.')])
