import json
from pathlib import Path
import pytest
from openpyxl import load_workbook
from idp import run,review,export,Invoice
BASE=Path(__file__).resolve().parents[1]/'samples'
TRUTH=json.loads((BASE/'expected.json').read_text())
@pytest.mark.parametrize('name',TRUTH)
def test_routing(name):
    result=run(BASE/name); assert result['status']==TRUTH[name]['status']; assert 'text' not in result
    if result['status']=='validated': assert Invoice.model_validate(result['record'])==Invoice.model_validate(TRUTH[name]['record'])
def test_review():
    result=run(BASE/'03_bad_total.pdf'); fixed=json.loads((BASE/'correction_03.json').read_text()); final=review(result,'approve','demo-reviewer','Compared to corrected synthetic source',fixed); assert final['status']=='reviewed_approved'; assert final['audit'][-1]['reviewer']=='demo-reviewer'
def test_injection_block():
    result=run(BASE/'05_injection.pdf'); assert not result.get('candidate');
    with pytest.raises(ValueError): review(result,'approve','demo','attempt',TRUTH['01_valid_aed.pdf']['record'])
def test_export(tmp_path):
    results=[run(BASE/name) for name in TRUTH]; dest=tmp_path/'out.xlsx'; export(results,dest); wb=load_workbook(dest); assert wb['Validated invoices'].max_row==3; assert wb['Review queue'].max_row==5
    results[0]['record']['vendor']='=1+1'; export(results,dest); assert load_workbook(dest)['Validated invoices']['B2'].data_type!='f'
def test_langgraph_optional():
    pytest.importorskip('langgraph'); assert run(BASE/'01_valid_aed.pdf',engine='langgraph')['status']=='validated'; assert run(BASE/'05_injection.pdf',engine='langgraph')['status']=='needs_review'
