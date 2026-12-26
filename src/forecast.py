"""Rebuild Retail Outlook from the included US Census snapshot."""
from pathlib import Path
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key] = '1'

import json
import sqlite3
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results'
DATA = ROOT / 'data'
MODELS = ['seasonal', 'momentum', 'ridge', 'boosted']
NAMES = dict(seasonal='Last year', momentum='3-month trend', ridge='Ridge regression',
             boosted='Gradient boosting')


def check(raw):
    if raw.duplicated(['series','month']).any() or raw.isna().any().any():
        raise ValueError('Null observation or duplicate sector-month')
    if (raw.sales_millions <= 0).any() or raw.series.nunique() != 6:
        raise ValueError('Expected positive sales for six sectors')
    if len(raw[['series','sector']].drop_duplicates()) != 6 or raw.sector.nunique()!=6:
        raise ValueError('Unstable or overlapping labels')
    expected = pd.date_range('1992-01-01','2026-10-01',freq='MS').strftime('%Y-%m-%d').tolist()
    for _,g in raw.groupby('series'):
        if sorted(g.month.tolist()) != expected:
            raise ValueError('Unexpected calendar gap or snapshot size')


def frame(cx, raw):
    check(raw)
    raw.to_sql('sales',cx,if_exists='replace',index=False)
    cx.execute('CREATE UNIQUE INDEX sales_key ON sales(series,month)')
    cx.executescript((ROOT/'src/features.sql').read_text())
    f = pd.read_sql('SELECT * FROM features ORDER BY series, origin',cx)
    panel=[]
    for h in [1,2,3]:
        x=f.copy()
        x['horizon']=h
        x['month']=(pd.to_datetime(x.origin)+pd.DateOffset(months=h)).dt.strftime('%Y-%m-%d')
        x['seasonal']=x['base'+str(h)]
        x['momentum']=x.seasonal*(1+x.growth3)
        # Only the label may refer to an observation after the forecast origin.
        panel.append(x.merge(raw[['month','series','sales_millions']],on=['month','series'],
                             how='left',validate='many_to_one').rename(columns={'sales_millions':'actual'}))
    return pd.concat(panel,ignore_index=True)


def features(panel):
    z=panel[['yoy','old_yoy','growth3','growth6','growth12']].clip(-.3,.3).copy()
    z['cross_sector']=panel.groupby('origin').growth3.transform('median').clip(-.3,.3)
    z['annual_shape']=panel.seasonal*12/panel.sales12
    return pd.concat([z,pd.get_dummies(panel[['series','horizon']].astype(str),dtype=float)],axis=1)


def predict(panel, cutoff, selection):
    train=panel.month.le(cutoff) & panel.actual.notna()
    x=features(panel)
    y=(panel.loc[train,'actual']/panel.loc[train,'seasonal']-1).clip(-.35,.35)
    out=panel.loc[selection,['series','sector','origin','horizon','month','actual','seasonal','momentum']].copy()
    if out.origin.min() < cutoff:
        raise ValueError('Training labels cross the first forecast origin')
    models={'ridge':Ridge(alpha=5),
            'boosted':HistGradientBoostingRegressor(loss='absolute_error',max_iter=90,
                    learning_rate=.06,max_leaf_nodes=9,l2_regularization=1,random_state=14,early_stopping=False)}
    for name,model in models.items():
        model.fit(x[train],y)
        out[name]=out.seasonal * (1+model.predict(x[selection]))
    return out


def wape(f, model):
    return float((f[model]-f.actual).abs().sum()/f.actual.sum())


def blend(rows, weight):
    return (1-weight)*rows.ridge+weight*rows.boosted


def select_weight(validation):
    # No test data is passed to this search. Prefer simpler ridge on ties.
    return min([i/10 for i in range(11)],
               key=lambda w: (blend(validation,w)-validation.actual).abs().sum())


def evaluate(panel):
    validation=predict(panel,'2021-10-01',panel.month.between('2022-01-01','2023-10-01'))
    scores={m:wape(validation,m) for m in MODELS}
    # Freeze the selection before evaluating the final period.
    selected=min(scores,key=scores.get)
    weight=select_weight(validation)
    test=predict(panel,'2023-10-01',panel.month.between('2024-01-01','2026-10-01'))
    future=predict(panel,'2026-10-01',panel.origin.eq('2026-10-01'))
    for f in (validation,test,future):
        f['forecast']=f[selected]
        f['blend']=blend(f,weight)
        f['model']=selected
    # Historical residuals, pooled across sectors by horizon. These are descriptive bands.
    for h,g in validation.groupby('horizon'):
        lo,hi=(g.actual/g.forecast).quantile([.1,.9])
        for f in [test,future]:
            ix=f.horizon.eq(h)
            f.loc[ix,'lower']=f.loc[ix,'forecast']*lo
            f.loc[ix,'upper']=f.loc[ix,'forecast']*hi
            bl,bh=(g.actual/g.blend).quantile([.1,.9])
            f.loc[ix,'blend_low']=f.loc[ix,'blend']*bl
            f.loc[ix,'blend_high']=f.loc[ix,'blend']*bh
    summary={'challenger':{'boost_weight':weight,
             'validation':wape(validation,'blend'),'test':wape(test,'blend')},
             'selected':selected,'modelNames':NAMES,'validation':scores,
             'test':{m:wape(test,m) for m in MODELS},
             'coverage':float(test.actual.between(test.lower,test.upper).mean())}
    return validation,test,future,summary


def records(df):
    return json.loads(df.to_json(orient='records',double_precision=7))


def main():
    OUT.mkdir(exist_ok=True)
    raw=pd.read_csv(DATA/'census.csv')
    stock=pd.read_csv(DATA/'inventory.csv')
    if stock.sku.duplicated().any() or set(stock.sector)!=set(raw.sector):
        raise ValueError('Check SKU master')
    path=OUT/'retail.sqlite'
    path.unlink(missing_ok=True)
    with sqlite3.connect(path) as cx:
        panel=frame(cx,raw)
        val,test,future,summary=evaluate(panel)
        for key,df in [('backtest',test),('outlook',future),('validation',val),('inventory',stock)]:
            df.to_sql(key,cx,if_exists='replace',index=False)
            df.to_csv(OUT/(key+'.csv'),index=False,float_format='%.6f')
        cx.executescript((ROOT/'src/scorecard.sql').read_text())
        score=pd.read_sql('SELECT * FROM scorecard',cx)
        score.to_csv(OUT/'scorecard.csv',index=False)
    print(json.dumps(summary,indent=2))
    print(score.round(4).to_string(index=False))
    payload=dict(summary=summary,backtest=records(test),outlook=records(future),
                 history=records(raw),inventory=records(stock))
    (OUT/'metrics.json').write_text(json.dumps(summary,indent=2))
    template=(ROOT/'src/dashboard.html').read_text(encoding='utf-8')
    (ROOT/'Retail-Outlook.html').write_text(template.replace('/*PAYLOAD*/',json.dumps(payload,
             separators=(',',':')).replace('<',r'\u003c')),encoding='utf-8')


if __name__=='__main__':
    main()
