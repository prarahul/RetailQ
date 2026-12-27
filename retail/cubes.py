"""Build historical summaries without copying buyer IDs, addresses or free-text reviews."""
from .real import ROOT,rows,chunks,digest,SOURCES
from collections import defaultdict,Counter
from zipfile import ZipFile
from pathlib import Path
import gzip,json,io,tempfile,shutil
import pandas as pd

def uci(z):
    from openpyxl import load_workbook
    data=defaultdict(lambda:[0]*5)
    total=excluded=0
    with tempfile.TemporaryFile() as f:
        with z.open(next(i for i in z.namelist() if i.lower().endswith('.xlsx'))) as src:
            shutil.copyfileobj(src,f)
        f.seek(0)
        book=load_workbook(f,read_only=True,data_only=True)
        for sheet in book:
            for inv,sku,label,q,day,p,buyer,region in sheet.iter_rows(min_row=2,max_col=8,values_only=True):
                total+=1
                if not hasattr(day,'strftime') or p is None or q is None or p<0:
                    excluded+=1
                    continue
                label=str(label or 'Unspecified').strip().upper() if p else 'Zero-price lines'
                v=data[(day.strftime('%Y-%m'),region or 'Unknown','Credit / return' if q<0 else 'Non-negative',label)]
                v[0]+=round(p*100)*q
                v[1]+=1
                v[2]+=q
                v[3]+=int(buyer is None)
                v[4]+=int(q<0)
        book.close()
    return data,{'Workbook lines':total,'Excluded invalid or negative price lines':excluded}

def save(k,folder):
    path=Path(folder)/(k+'.zip')
    with ZipFile(path) as z:
        data,audit=globals()[k](z)
    if not data:raise ValueError('No aggregated data')
    dest=ROOT/'cubes'/(k+'.gz')
    dest.parent.mkdir(exist_ok=True)
    out=dict(hash=digest(path),audit=audit,rows=[[*key,*vals] for key,vals in data.items()])
    with gzip.open(dest.with_suffix('.part'),'wt',encoding='utf8',compresslevel=5) as f:
        json.dump(out,f,ensure_ascii=False,allow_nan=False,separators=(',',':'),default=int)
    dest.with_suffix('.part').replace(dest)
    print(k,len(data),audit,[sum(v[i] for v in data.values()) for i in range(len(next(iter(data.values()))))])

def instacart(z):
    import numpy as np
    orders=pd.read_csv(z.open('orders.csv'),usecols=['order_id','eval_set','order_hour_of_day'])
    orders=orders[orders.eval_set!='test']
    hours=np.full(int(orders.order_id.max())+1,-1,dtype='int16')
    hours[orders.order_id]=orders.order_hour_of_day
    products={int(r['product_id']):r for r in rows(z,'products.csv')}
    depts={r['department_id']:r['department'] for r in rows(z,'departments.csv')}
    aisles={r['aisle_id']:r['aisle'] for r in rows(z,'aisles.csv')}
    counts=np.zeros((max(products)+1,24,2),dtype='int64')
    for part in ('prior','train'):
        for df in chunks(z,'order_products__'+part+'.csv',['order_id','product_id','reordered']):
            h=hours[df.order_id]
            if (h<0).any():raise ValueError('Unmatched order')
            np.add.at(counts,(df.product_id.to_numpy(),h,df.reordered.to_numpy()),1)
    top=set(counts.sum(axis=(1,2)).argsort()[-500:])
    data=defaultdict(lambda:[0,0,0])
    for pid,item in products.items():
        dep=depts[item['department_id']]
        aisle=aisles[item['aisle_id']]
        label=item['product_name'] if pid in top else 'Other products'
        for h,(first,repeat) in enumerate(counts[pid].tolist()):
            if not first+repeat:continue
            v=data[(f'{h:02}:00',dep,aisle,label)]
            v[0]+=first+repeat;v[1]+=repeat;v[2]+=first
    return data,{'Baskets with item history':len(orders),'Products bought':int((counts.sum(axis=(1,2))>0).sum()),'Unmatched order lines':0}

def journey(z):
    products={int(r['PRODUCT_ID']):(r['DEPARTMENT'].strip() or 'Unknown',r['BRAND'],r['COMMODITY_DESC'].strip() or 'Unknown') for r in rows(z,'product.csv')}
    data=defaultdict(lambda:[0]*5)
    households=set()
    baskets=set()
    for df in chunks(z,'transaction_data.csv',['household_key','BASKET_ID','WEEK_NO','PRODUCT_ID','SALES_VALUE','QUANTITY','RETAIL_DISC']):
        households.update(df.household_key.unique().tolist())
        baskets.update(df.BASKET_ID.unique().tolist())
        df['sales']=(df.SALES_VALUE*100).round().astype('int64')
        df['disc']=(df.RETAIL_DISC<0).astype('int64')
        df['missing']=(~df.PRODUCT_ID.isin(products)).astype('int64')
        df['lines']=1
        df['group']=df.PRODUCT_ID.map(products).fillna('Unknown')
        for (week,group),amt,lines,qty,disc,missing in df.groupby(['WEEK_NO','group'],sort=False)[['sales','lines','QUANTITY','disc','missing']].sum().itertuples(name=None):
            if group=='Unknown':group=('Unknown',)*3
            v=data[(f"Week {week:03}",*group)]
            for i,x in enumerate([amt,lines,qty,disc,missing]):v[i]+=x
    return data,{'Households':len(households),'Baskets':len(baskets)}

def walmart(z):
    data=defaultdict(lambda:[0]*4)
    dates=set()
    for r in rows(z,'train.csv'):
        v=data[(r['Date'][:7],'Store '+r['Store'],'Department '+r['Dept'],'Holiday' if r['IsHoliday'].lower()=='true' else 'Regular')]
        v[0]+=round(float(r['Weekly_Sales'])*100)
        v[1]+=1;v[2]+=int(float(r['Weekly_Sales'])<0);v[3]+=int(float(r['Weekly_Sales'])==0)
        dates.add(r['Date'])
    return data,{'Observed weeks':len(dates),'First week':min(dates),'Last week':max(dates)}

def olist(z):
    from decimal import Decimal
    def table(name):return rows(z,'olist_'+name+'_dataset.csv')
    states={r['customer_id']:(r['customer_state'],r['customer_unique_id']) for r in table('customers')}
    category={r['product_category_name']:r['product_category_name_english'] for r in rows(z,'product_category_name_translation.csv')}
    items={r['product_id']:category.get(r['product_category_name'],r['product_category_name'] or 'Unknown').replace('_',' ') for r in table('products')}
    cats=defaultdict(set)
    for r in table('order_items'):cats[r['order_id']].add(items.get(r['product_id'],'Unknown'))
    payments=Counter()
    for r in table('order_payments'):payments[r['order_id']]+=int(Decimal(r['payment_value'])*100)
    reviews=defaultdict(list)
    for r in table('order_reviews'):reviews[r['order_id']].append(int(r['review_score']))
    seen=set()
    orders=sorted(table('orders'),key=lambda r:(r['order_purchase_timestamp'],r['order_id']))
    data=defaultdict(lambda:[0]*12)
    for r in orders:
        k=r['order_id']
        state,buyer=states[r['customer_id']]
        cat=next(iter(cats[k])) if len(cats[k])==1 else ('Multiple categories' if cats[k] else 'No item')
        purchase=r['order_purchase_timestamp'][:7]
        cohort='Repeat order' if buyer in seen else 'First observed order'
        seen.add(buyer)
        day=r['order_delivered_customer_date'][:10]
        due=r['order_estimated_delivery_date'][:10]
        delivered=bool(day and due and r['order_status']=='delivered')
        scores=reviews[k]
        fields=[payments[k],1,int(delivered),int(delivered and day<=due),len(scores),sum(x>=4 for x in scores),sum(x<=2 for x in scores),int(not scores),int(k not in payments),int(r['order_status']=='canceled'),int(not cats[k]),int(buyer in seen and cohort=='Repeat order')]
        v=data[purchase,state,cat,cohort]
        for i,val in enumerate(fields):v[i]+=val
    return data,{'Distinct buyers':len(seen),'Orders':len(orders),'Review rows':sum(map(len,reviews.values()))}
