import os,json
from pathlib import Path
def track():
    os.environ['MLFLOW_ENABLE_ARTIFACTS_PROGRESS_BAR']='false'
    import mlflow
    mlflow.set_tracking_uri('sqlite:///experiments.db')
    mlflow.set_experiment('ProcureBench')
    d=json.loads(Path('web/results.json').read_text())
    with mlflow.start_run(run_name='SmolLM2 · LoRA comparison') as run:
        mlflow.log_params({k:d[k] for k in ['model','revision','train','test','validation','seed','sha256','device','trainable','parameters','selected']})
        mlflow.log_params(dict(rank=8,alpha=16,dropout=.05,batch=8,lr=.001))
        for e in d['epochs']:mlflow.log_metrics({'loss':e['loss'],'validation_f1':e['validation']},step=e['epoch'])
        for r in d['runs']:
            name=r['name'].replace(' + ','_').replace(' ','_')
            mlflow.log_metrics({name+'.'+k:r[k] for k in ['f1','critical','p50','p95','DE','EN']})
        mlflow.log_metric('training_seconds',d['seconds'])
        mlflow.log_artifact('web/results.json')
        if Path('adapter/adapter_model.safetensors').exists():mlflow.log_artifacts('adapter',artifact_path='adapter')
        print('Recorded',run.info.run_id)
if __name__=='__main__':track()
