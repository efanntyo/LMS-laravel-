"""Verify corpus ownership across caller/result mutations and real HTTP retrieval."""
import json
import threading
from urllib.request import urlopen
from search import LessonSearch
from evaluate import evaluate
from service import create_server


def walkthrough():
    rows=[{'id':'original','title':'Alpha','text':'alpha source','metadata':{'tag':'synthetic'}}]
    engine=LessonSearch(rows)
    original=engine.search('alpha')
    rows[0].update(id='changed',title='Different',text='unrelated replacement')
    rows[0]['metadata']['tag']='caller changed'
    rows.append({'id':'extra','title':'Alpha','text':'alpha extra'})
    exposed=engine.lessons;exposed[0]['id']='changed through view'
    exposed[0]['metadata']['tag']='view changed'
    tokens=engine.corpus;tokens[0].clear()
    result=engine.search('alpha')
    if result!=original:raise ValueError('caller mutation changed indexed evidence')
    result[0]['metadata']['tag']='result changed'
    if engine.search('alpha')!=original:raise ValueError('result mutation changed indexed evidence')
    dataset={'schema_version':1,'dataset_id':'snapshot-control','cases':[
        {'id':'one','query':'alpha','relevant_ids':['original']}]}
    report=evaluate(engine,dataset,(1,))
    if report['macro_recall_at_k']!={'1':1.0}:raise ValueError('evaluation identity drift')
    server=create_server(engine)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        with urlopen(f'http://127.0.0.1:{server.server_port}/search?query=alpha',timeout=5) as response:
            http=json.load(response)
        if http!={'results':original,'abstained':False}:raise ValueError('HTTP evidence differs')
    finally:
        server.shutdown();server.server_close();thread.join(timeout=5)
    return {'synthetic':True,'checks_passed':True,'stable_source_id':'original',
            'stable_citation':'lesson:original','metadata_tag':'synthetic',
            'caller_view_and_result_mutations_isolated':True,
            'evaluation_recall_at_1':1.0,'http_matches_snapshot':True}


if __name__=='__main__':
    print(json.dumps(walkthrough(),indent=2))
