"""Production déterministe d'un projet Power BI portable, modèle Import et pages PBIR."""
import json
import zlib
import base64
import hashlib
from uuid import uuid5,NAMESPACE_URL
from pathlib import Path

SCHEMA='https://developer.microsoft.com/json-schemas/fabric/'
POWER=Path(__file__).resolve().parent


def uuid(key):
    return str(uuid5(NAMESPACE_URL,'urn:report:'+key))


def code(key):
    return hashlib.sha256(key.encode()).hexdigest()[:20]


def save(path,obj,schema=None):
    if schema:
        obj={'$schema':SCHEMA+schema+'/schema.json',**obj}
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def lit(value):
    return {'expr':{'Literal':{'Value':value}}}


def color(value):
    return {'solid':{'color':lit("'"+value+"'")}}


def props(**kwargs):
    return [{'properties':kwargs}]


def embedded(rows,types):
    # Flux DEFLATE brut, compatible avec Binary.Decompress dans Power Query.
    raw=json.dumps(rows,ensure_ascii=False,separators=(',',':')).encode('utf-8')
    packed=base64.b64encode(zlib.compress(raw,9)[2:-4]).decode('ascii')
    cast={'string':'type text','int64':'Int64.Type','double':'type number'}
    pairs=', '.join('{"'+k+'", '+cast[v]+'}' for k,v in types.items())
    return ['let',
            f'  Source = Json.Document(Binary.Decompress(Binary.FromText("{packed}", BinaryEncoding.Base64), Compression.Deflate)),',
            '  Lignes = Table.FromRecords(Source),',
            '  Types = Table.TransformColumnTypes(Lignes, {'+pairs+'}, "en-US")',
            'in','  Types']


class Project:
    def __init__(self,name,accent):
        self.name=name
        self.accent=accent
        self.report=POWER/(name+'.Report')
        self.model=POWER/(name+'.SemanticModel')
        self.tables=[]
        self.relationships=[]
        self.pages=[]
        self.refs={}

    def table(self,name,rows,integers=(),numbers=(),measures=()):
        types={k:('int64' if k in integers else 'double' if k in numbers else 'string') for k in rows[0]}
        tag=self.name+'.'+name
        cols=[]
        for field,typ in types.items():
            cols.append(dict(name=field,dataType=typ,sourceColumn=field,summarizeBy='none',lineageTag=uuid(tag+'.'+field)))
            self.refs[name+'.'+field]='Column'
        ms=[]
        for field,expr,mask in measures:
            ms.append(dict(name=field,expression=expr,formatString=mask,lineageTag=uuid(tag+'.'+field)))
            self.refs[name+'.'+field]='Measure'
        source=dict(type='m',expression=embedded(rows,types))
        table=dict(name=name,lineageTag=uuid(tag),columns=cols,
                   partitions=[dict(name=name,mode='import',source=source)],
                   annotations=[dict(name='PBI_ResultType',value='Table')])
        if ms:table['measures']=ms
        self.tables.append(table)

    def relate(self,fact,foreign,dimension,primary):
        self.relationships.append(dict(name=uuid(self.name+fact+foreign+dimension+primary),
            fromTable=fact,fromColumn=foreign,toTable=dimension,toColumn=primary))

    def projection(self,key):
        entity,field=key.split('.',1)
        return dict(field={self.refs[key]:dict(Expression=dict(SourceRef=dict(Entity=entity)),Property=field)},
                    queryRef=key,nativeQueryRef=field)

    def visual(self,vtype,pos,fields=None,title='',text='',size=16):
        self.counter+=1
        identifier=code(self.page_id+':'+str(self.counter))
        x,y,w,h=pos
        position=dict(x=x,y=y,width=w,height=h,z=self.counter*1000,tabOrder=self.counter*1000)
        box=dict(background=props(show=lit('true'),color=color('#FFFFFF'),transparency=lit('0D')))
        visual=dict(visualType=vtype,visualContainerObjects=box)
        if title:
            box['title']=props(show=lit('true'),text=lit("'"+title.replace("'","''")+"'"),
                               fontColor=color(self.accent),fontSize=lit('13D'))
        if fields:
            state={key:dict(projections=[self.projection(ref) for ref in values]) for key,values in fields.items()}
            if 'Category' in state:
                state['Category']['projections'][0]['active']=True
            visual['query']=dict(queryState=state)
        if vtype=='textbox':
            box['background']=props(show=lit('false'))
            style=dict(fontFamily='Segoe UI',fontSize=f'{size}px',color=self.accent)
            paragraph=dict(textRuns=[dict(value=text,textStyle=style)],horizontalTextAlignment='left')
            visual['objects']=dict(general=props(paragraphs=[paragraph]))
        elif vtype=='slicer':
            visual['objects']=dict(data=props(mode=lit("'Dropdown'")),header=props(show=lit('true')))
        elif vtype=='cardVisual':
            visual['objects']={k:[dict(properties=dict(fontSize=lit(s)),selector=dict(id='default'))]
                               for k,s in [('value','22D'),('label','11D')]}
        save(self.page_dir/'visuals'/identifier/'visual.json',
             dict(name=identifier,position=position,visual=visual),
             'item/report/definition/visualContainer/2.9.0')

    def page(self,tab,heading,note,slicers,cards,charts,detail):
        self.counter=0
        self.page_id=code(self.name+':'+tab)
        self.pages.append(self.page_id)
        self.page_dir=self.report/'definition'/'pages'/self.page_id
        background=props(color=color('#F2F5FA'),transparency=lit('0D'))
        save(self.page_dir/'page.json',dict(name=self.page_id,displayName=tab,displayOption='FitToPage',
             height=800,width=1360,objects=dict(background=background)),'item/report/definition/page/2.1.0')
        self.visual('textbox',(24,8,1312,50),text=heading,size=26)
        self.visual('textbox',(24,57,1312,40),text=note,size=15)
        for group,y,h,kind,role in [(slicers,103,73,'slicer','Values'),(cards,188,100,'cardVisual','Data')]:
            step=1324//len(group)
            for i,ref in enumerate(group):
                self.visual(kind,(24+i*step,y,step-12,h),{role:[ref]})
        for i,(title,category,metrics) in enumerate(charts):
            self.visual('clusteredColumnChart',(24+i*662,302,650,245),
                        {'Category':[category],'Y':metrics},title)
        title,refs=detail
        self.visual('tableEx',(24,560,1312,220),{'Values':refs},title)

    def save(self):
        save(POWER/(self.name+'.pbip'),dict(version='1.0',artifacts=[dict(report=dict(path=self.report.name))],
             settings=dict(enableAutoRecovery=True)),'pbip/pbipProperties/1.0.0')
        for folder,kind in [(self.report,'Report'),(self.model,'SemanticModel')]:
            save(folder/'.platform',dict(metadata=dict(type=kind,displayName=self.name),
                config=dict(version='2.0',logicalId=uuid(folder.name))),'gitIntegration/platformProperties/2.0.0')
        save(self.model/'definition.pbism',dict(version='1.0',settings={}),
             'item/semanticModel/definitionProperties/1.0.0')
        model=dict(culture='fr-FR',sourceQueryCulture='fr-FR',defaultPowerBIDataSourceVersion='powerBI_V3',
                   tables=self.tables,relationships=self.relationships,annotations=[
                   dict(name='PBI_QueryOrder',value=json.dumps([t['name'] for t in self.tables],ensure_ascii=False)),
                   dict(name='__PBI_TimeIntelligenceEnabled',value='0')])
        save(self.model/'model.bim',dict(name=self.name,compatibilityLevel=1600,model=model))
        save(self.report/'definition.pbir',dict(version='4.0',datasetReference=dict(byPath=dict(path='../'+self.model.name))),
             'item/report/definitionProperties/2.0.0')
        base=self.report/'definition'
        save(base/'report.json',dict(themeCollection={},settings=dict(useEnhancedTooltips=True,
             useStylableVisualContainerHeader=True,defaultDrillFilterOtherVisuals=True)),
             'item/report/definition/report/3.3.0')
        save(base/'version.json',{'version':'2.0.0'},'item/report/definition/versionMetadata/1.0.0')
        save(base/'pages'/'pages.json',dict(pageOrder=self.pages,activePageName=self.pages[0]),
             'item/report/definition/pagesMetadata/1.1.0')

