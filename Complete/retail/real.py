"""Streaming, source-specific metrics. No personal identifiers in the output."""
from collections import Counter,defaultdict
from pathlib import Path
from zipfile import ZipFile
import io,csv,json,datetime,tempfile,shutil,os
from openpyxl import load_workbook

ROOT=Path(__file__).resolve().parents[1]/'datasets'

def rows(z,name):
    files=[f for f in z.namelist() if Path(f).name.lower()==name.lower()]
    if len(files)!=1: raise ValueError(f'Expected one {name}')
    with z.open(files[0]) as f,io.TextIOWrapper(f,encoding='utf-8-sig',errors='replace',newline='') as stream:
        yield from csv.DictReader(stream)

def report(kpis,trend,rank,unit,period,dimension,note):
    return dict(kpis=kpis,trend=sorted(trend.items()),rank=rank.most_common(12),unit=unit,period=period,dimension=dimension,note=note)

def uci(z):
    time,areas=Counter(),Counter()
    n=bad=missing=returns=0
    with tempfile.TemporaryFile() as f:
        with z.open(next(i for i in z.namelist() if i.lower().endswith('.xlsx'))) as data:shutil.copyfileobj(data,f)
        f.seek(0)
        book=load_workbook(f,read_only=True,data_only=True)
        for sheet in book:
            for inv,sku,description,q,date,price,cust,region in sheet.iter_rows(min_row=2,max_col=8,values_only=True):
                n+=1
                missing+=cust is None
                if not date or not hasattr(date,'strftime') or price is None or q is None or price<0:
                    bad+=1
                    continue
                returns+=q<0
                pennies=round(price*100)*q
                time[date.strftime('%Y-%m')]+=pennies
                areas[region or 'Unknown']+=pennies
        book.close()
    if not n: raise ValueError('Empty workbook')
    return report({'Invoice lines':n,'Missing customer IDs':missing,'Negative quantities':returns,'Excluded lines':bad},
        {k:v/100 for k,v in time.items()},Counter({k:v/100 for k,v in areas.items()}),'GBP','Monthly net sales','Countries by net sales','Both worksheets. Negative quantities reduce sales. Excludes invalid dates, missing prices or quantities and negative prices. Prices rounded to pence. Boundary months may be partial.')

def olist(z):
    orders,states=Counter(),Counter()
    dest={r['customer_id']:r['customer_state'] for r in rows(z,'olist_customers_dataset.csv')}
    delivered=ontime=0
    for r in rows(z,'olist_orders_dataset.csv'):
        orders[r['order_purchase_timestamp'][:7]]+=1
        states[dest.get(r['customer_id'],'Unknown')]+=1
        date=r['order_delivered_customer_date'][:10]
        due=r['order_estimated_delivery_date'][:10]
        if date and due and r['order_status']=='delivered':
            delivered+=1
            ontime+=date<=due
    ratings=Counter(int(r['review_score']) for r in rows(z,'olist_order_reviews_dataset.csv'))
    return report({'Orders':sum(orders.values()),'Dated deliveries':delivered,'On time':f'{ontime/delivered:.2%}','Reviews rated 4–5':f'{(ratings[4]+ratings[5])/sum(ratings.values()):.2%}'},orders,states,'orders','Monthly orders','Customer states','Orders include all statuses. On time compares actual and estimated calendar dates for delivered orders with both dates. Ratings use review rows, independently of deliveries.')

def walmart(z):
    months,stores=Counter(),Counter()
    weeks=set()
    depts=set()
    n=0
    for r in rows(z,'train.csv'):
        n+=1
        v=round(float(r['Weekly_Sales'])*100)
        months[r['Date'][:7]]+=v
        stores['Store '+r['Store']]+=v
        weeks.add(r['Date'])
        depts.add(r['Dept'])
    return report({'Store-department weeks':n,'Stores':len(stores),'Departments':len(depts),'Weeks':len(weeks)},
        {k:v/100 for k,v in months.items()},Counter({k:v/100 for k,v in stores.items()}),'USD','Sales by week-ending month','Stores by sales','Training file only. Weekly sales are assigned to the month of the recorded date. Includes negative values. Forecast test rows have no observed sales.')

def chunks(z,name,cols):
    import pandas as pd
    path=next(i for i in z.namelist() if Path(i).name.lower()==name)
    with z.open(path) as f:
        yield from pd.read_csv(f,usecols=cols,chunksize=250000)

def instacart(z):
    count,reordered=0,0
    products=Counter()
    hours=Counter()
    names={int(r['product_id']):r['product_name'] for r in rows(z,'products.csv')}
    for df in chunks(z,'orders.csv',['order_hour_of_day','eval_set']):
        hours.update(df.loc[df.eval_set!='test','order_hour_of_day'].value_counts().to_dict())
    for part in ('prior','train'):
        for df in chunks(z,'order_products__'+part+'.csv',['product_id','reordered']):
            count+=len(df)
            reordered+=int(df.reordered.sum())
            products.update(df.product_id.value_counts().to_dict())
    return report({'Baskets':sum(hours.values()),'Product lines':count,'Products bought':len(products),'Reordered lines':f'{reordered/count:.2%}'},
        {f'{h:02}:00':v for h,v in hours.items()},Counter({names[k]:v for k,v in products.most_common(12)}),'count','Orders by hour','Products by line count','Prior and train baskets only. Reorder rate counts product lines marked as previously purchased. Product counts are lines, not quantities. This release has no item prices.')

def journey(z):
    weeks,stores=Counter(),Counter()
    households=set()
    baskets=set()
    n=0
    for df in chunks(z,'transaction_data.csv',['household_key','BASKET_ID','STORE_ID','WEEK_NO','SALES_VALUE']):
        n+=len(df)
        households.update(df.household_key.unique().tolist())
        baskets.update(df.BASKET_ID.unique().tolist())
        df['cents']=(df.SALES_VALUE*100).round().astype('int64')
        weeks.update(df.groupby('WEEK_NO').cents.sum().to_dict())
        stores.update(df.groupby('STORE_ID').cents.sum().to_dict())
    return report({'Households':len(households),'Baskets':len(baskets),'Transaction lines':n,'Stores':len(stores)},
        {f'Week {k:03}':v/100 for k,v in weeks.items()},Counter({'Store '+str(k):v/100 for k,v in stores.items()}),'USD','Weekly sales','Stores by sales','Complete Journey panel. Sums recorded sales value without reapplying discounts. Week numbers are relative to the dataset. Household IDs stay within this panel.')

SOURCES={
'uci':('UCI Online Retail II','Daqing Chen · UCI · CC BY 4.0','https://archive.ics.uci.edu/dataset/502/online+retail+ii'),
'olist':('Olist Brazil','Olist · CC BY-NC-SA 4.0','olistbr/brazilian-ecommerce'),
'walmart':('Walmart Forecasting','Walmart · Kaggle copy by aslanahmedov','aslanahmedov/walmart-sales-forecast'),
'journey':('The Complete Journey','dunnhumby · Kaggle copy by frtgnn','frtgnn/dunnhumby-the-complete-journey'),
'instacart':('Instacart Market Basket','Instacart 2017 · Kaggle copy by yasserh','yasserh/instacart-online-grocery-basket-analysis-dataset')
}
def source_url(k,download=False):
    name,credit,slug=SOURCES[k]
    if k=='uci':
        return 'https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip' if download else slug
    return 'https://www.kaggle.com/'+('api/v1/datasets/download/' if download else 'datasets/')+slug

def digest(path):
    import hashlib
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def refresh(k,folder,fetch=False):
    import urllib.request
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    current=folder/(k+'.zip')
    path=current
    if not path.exists():
        if not fetch: raise FileNotFoundError(current)
        path=current.with_suffix('.part')
        with urllib.request.urlopen(source_url(k,True),timeout=120) as body,path.open('wb') as f:
            shutil.copyfileobj(body,f)
    sha=digest(path)
    dest=ROOT/(k+'.json')
    if dest.exists() and json.loads(dest.read_text()).get('sha256')==sha:
        if current!=path:path.replace(current)
        return 'Verified archive matches included analysis'
    with ZipFile(path) as z:
        result={'uci':uci,'olist':olist,'walmart':walmart,'journey':journey,'instacart':instacart}[k](z)
        if not result['trend'] or not result['rank']:raise ValueError('Empty dataset')
    if current!=path:path.replace(current)
    result.update(sha256=sha,bytes=current.stat().st_size)
    tmp=dest.with_suffix('.tmp')
    tmp.write_text(json.dumps(result,allow_nan=False))
    tmp.replace(dest)
    return 'Updated analysis'
