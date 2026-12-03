import json, argparse
from pathlib import Path
from decimal import Decimal
from idp import FIELDS,save_json
p=argparse.ArgumentParser();p.add_argument('--results',default='outputs/results.json');p.add_argument('--truth',default='samples/expected.json');p.add_argument('--output',default='outputs/evaluation.json');a=p.parse_args()
truth=json.loads(Path(a.truth).read_text()); results={r['file']:r for r in json.loads(Path(a.results).read_text())}
assert set(results)==set(truth),'Results must match fixture set exactly'
route=correct=total=0
for file,t in truth.items():
 r=results[file]; route+=r['status']==t['status']
 if t['record']:
  for k in FIELDS:
   total+=1; pred=r.get('record',{}).get(k); expected=t['record'][k]
   try: correct+=(Decimal(pred)==Decimal(expected) if k in ('subtotal','tax','total') else pred==expected)
   except (TypeError,ArithmeticError): pass
metrics={'fixtures':len(truth),'routing_correct':route,'routing_accuracy':route/len(truth),'valid_fixture_fields_correct':correct,'valid_fixture_fields_total':total,'valid_fixture_field_accuracy':correct/total,'unsafe_auto_approvals':sum(t['status']=='needs_review' and results[f]['status']=='validated' for f,t in truth.items()),'scope':'Synthetic labelled fixtures only; not a production or LLM accuracy benchmark.'}
save_json(a.output,metrics);print(json.dumps(metrics,indent=2))
