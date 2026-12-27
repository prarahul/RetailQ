"""Regenerate the editable report, query and model from the sibling CSV."""
from pathlib import Path
import json,csv,base64,gzip,hashlib
root=Path(__file__).resolve().parent
schema='https://developer.microsoft.com/json-schemas/fabric/'
report='RetailIQ.Report'
model='RetailIQ.SemanticModel'
def save(file_name,key,**obj):
    path=root/file_name
    path.parent.mkdir(parents=True,exist_ok=True)
    if key:obj={'$schema':schema+key+'/schema.json',**obj}
    path.write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf8')
save('RetailIQ.pbip','pbip/pbipProperties/1.0.0',version='1.0',artifacts=[{'report':{'path':report}}],settings={'enableAutoRecovery':True})
save(report+'/definition.pbir','item/report/definitionProperties/2.0.0',version='4.0',datasetReference={'byPath':{'path':'../'+model}})
save(model+'/definition.pbism','item/semanticModel/definitionProperties/1.0.0',version='1.0',settings={})
data=(root/'Olist.csv').read_bytes()
names=next(csv.reader([data.decode('utf-8-sig').splitlines()[0]]))
columns=[dict(name=n,sourceColumn=n,dataType='dateTime' if i==0 else 'string' if i<4 else 'decimal' if i==4 else 'int64',summarizeBy='none' if i<4 else 'sum') for i,n in enumerate(names)]
columns[0]['formatString']='yyyy-MM'
blob=base64.b64encode(gzip.compress(data,mtime=0)).decode()
parts=', '.join('"'+blob[i:i+10000]+'"' for i in range(0,len(blob),10000))
query=(root/'Olist.pq').read_text(encoding='utf8').splitlines()
query[1]='    SourceBytes = Binary.Decompress(Binary.FromText(Text.Combine({'+parts+'}), BinaryEncoding.Base64), Compression.GZip),'
query[2]=query[2].replace('File.Contents(FilePath)','SourceBytes')
measures=[]
for line in (root/'Measures.dax').read_text(encoding='utf8').splitlines():
    if not line:continue
    name,expr=line.split(' = ',1)
    fmt='0.00%' if name in ['On time rate','Positive review rate','Overall on time'] else '#,0.00' if name in ['Gap pp','Total payments'] else '#,0'
    measures.append(dict(name=name,expression=expr,formatString=fmt))
table=dict(name='Olist',columns=columns,measures=measures,partitions=[dict(name='Olist',mode='import',source=dict(type='m',expression=query))])
save(model+'/model.bim',None,name='RetailIQ',compatibilityLevel=1567,model=dict(culture='en-US',defaultPowerBIDataSourceVersion='powerBI_V3',tables=[table]))
folder=report+'/definition/'
base='item/report/definition/'
save(folder+'report.json',base+'report/2.0.0',themeCollection={})
save(folder+'version.json',base+'versionMetadata/1.0.0',version='2.0.0')
page='c35049e7c1a7422eaf01'
save(folder+'pages/pages.json',base+'pagesMetadata/1.0.0',pageOrder=[page],activePageName=page)
folder+='pages/'+page+'/'
save(folder+'page.json',base+'page/2.0.0',displayName='Olist | Delivery and payments',displayOption='FitToPage',name=page,width=1280,height=720)
def visual(idx,kind,x,y,w,h,**roles):
    ident=hashlib.sha256(str(idx).encode()).hexdigest()[:20]
    state={}
    for role,n in roles.items():
        field={'Column' if n in names else 'Measure':dict(Expression=dict(SourceRef=dict(Entity='Olist')),Property=n)}
        state[role]=dict(projections=[dict(field=field,queryRef='Olist.'+n)])
    pos=dict(x=x,y=y,z=idx,width=w,height=h,tabOrder=idx)
    save(folder+'visuals/'+ident+'/visual.json',base+'visualContainer/2.1.0',name=ident,position=pos,visual=dict(visualType=kind,query=dict(queryState=state)))
for i,n in enumerate(['Total orders','Late deliveries','On time rate','Positive review rate','Gap pp']):
    visual(i,'card',12+i*253,10,244,116,Values=n)
for i,n in enumerate(['State','Category','Buyer type']):
    visual(i+5,'slicer',10,138+i*192,238,182,Values=n)
visual(8,'lineChart',260,138,1008,274,Category='MonthStart',Y='Total payments')
visual(9,'clusteredBarChart',260,424,495,284,Category='State',Y='Late deliveries')
visual(10,'clusteredColumnChart',765,424,503,284,Category='MonthStart',Y='On time rate')

# The study tables have independent populations and intentionally no relationships.
tables=[table]
order=[page]
import io
def study_chart(key,idx,label,unit,data,kind,x,y,w,h):
    ident=hashlib.sha256(f'{key}{idx}'.encode()).hexdigest()[:20]
    entity=key.title()+str(idx)
    buf=io.StringIO()
    writer=csv.writer(buf)
    writer.writerow(['Label','Amount'])
    writer.writerows(data)
    encoded=base64.b64encode(gzip.compress(buf.getvalue().encode(),mtime=0)).decode()
    code=['let',f'    Bytes = Binary.Decompress(Binary.FromText("{encoded}",BinaryEncoding.Base64),Compression.GZip),',
          '    Rows = Csv.Document(Bytes,[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
          '    Data = Table.PromoteHeaders(Rows,[PromoteAllScalars=true])',
          'in','    Table.TransformColumnTypes(Data,{{"Label",type text},{"Amount", type number}},"en-US")']
    columns=[dict(name=label,sourceColumn='Label',dataType='string',summarizeBy='none'),
             dict(name='Amount',sourceColumn='Amount',dataType='double',isHidden=True)]
    tables.append(dict(name=entity,columns=columns,measures=[dict(name=unit,expression=f"SUM('{entity}'[Amount])",formatString='#,0.00')],
                       partitions=[dict(name=entity,mode='import',source=dict(type='m',expression=code))]))
    state={}
    for role,n in [('Category',label),('Y',unit)]:
        field={'Column' if role=='Category' else 'Measure':dict(Expression=dict(SourceRef=dict(Entity=entity)),Property=n)}
        state[role]=dict(projections=[dict(field=field,queryRef=entity+'.'+n)])
    pos=dict(x=x,y=y,z=idx,width=w,height=h,tabOrder=idx)
    save(folder+'visuals/'+ident+'/visual.json',base+'visualContainer/2.1.0',name=ident,position=pos,visual=dict(visualType=kind,query=dict(queryState=state)))
for key,title,dim,measure,metrics in [
 ('uci','UCI | Identified buyers','Purchase month','Gross purchases GBP',[(0,1,'Buyers per segment'),(1,3,'Retention pct')]),
 ('walmart','Walmart | Store performance','Calendar month','Mean weekly sales USD',[(0,2,'Weekly sales by type USD'),(1,1,'Store sales USD')]),
 ('instacart','Instacart | Basket patterns','Product','Prior lines in thousands',[(0,4,'Top pair lift'),(1,2,'Repeat estimate pct')]),
 ('journey','Complete Journey | Panel','Study week','Panel sales USD',[(0,1,'Households per frequency group'),(2,1,'Households by brand preference')])]:
    study=json.loads((root.parent/'datasets'/(key+'-study.json')).read_text())
    page=hashlib.sha256(key.encode()).hexdigest()[:20]
    order.append(page)
    folder=report+'/definition/pages/'+page+'/'
    save(folder+'page.json',base+'page/2.0.0',displayName=title,displayOption='FitToPage',name=page,width=1280,height=720)
    trend=[[f'{i:03} · {k}',v] for i,(k,v) in enumerate(study['trend'],1)]
    study_chart(key,0,dim,measure,trend,'clusteredColumnChart',12,10,1256,324)
    for j,(idx,col,name) in enumerate(metrics):
        b=study['blocks'][idx]
        data=[[str(r[0]),r[col]] for r in b['rows']]
        study_chart(key,j+1,b['head'][0],name,data,'clusteredBarChart',12+632*j,345,620,362)
save(report+'/definition/pages/pages.json',base+'pagesMetadata/1.0.0',pageOrder=order,activePageName=order[0])
save(model+'/model.bim',None,name='RetailIQ',compatibilityLevel=1567,model=dict(culture='en-US',defaultPowerBIDataSourceVersion='powerBI_V3',tables=tables))
