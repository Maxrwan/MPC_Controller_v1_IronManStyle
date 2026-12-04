"""Static activation diff and read-only gate checks; never dispatch a case."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
from physics_refinement_v2.execution_plan import ROOT, require_case_execution

base='94d339ab277e32355bb88546f683a64813c71f6a'
class StripGate(ast.NodeTransformer):
    def visit_ImportFrom(self,node):
        if node.module=='physics_refinement_v2.execution_plan':
            node.names=[n for n in node.names if n.name!='require_case_execution']
            if not node.names:return None
        return node
    def visit_Expr(self,node):
        if isinstance(node.value,ast.Call) and isinstance(node.value.func,ast.Name) and node.value.func.id=='require_case_execution':return None
        return self.generic_visit(node)
    def visit_If(self,node):
        node=self.generic_visit(node)
        return node if node.body else None

def tree(source):return ast.dump(StripGate().visit(ast.parse(source)),include_attributes=False)
for name in ['scripts/physics_refinement_v2/worker.py','scripts/physics_refinement_v2/run.py']:
    previous=subprocess.check_output(['git','show',base+':'+name],text=True)
    assert tree(previous)==tree((ROOT/name).read_text()),name
name='scripts/physics_refinement_v2/execution_plan.py'
previous=ast.parse(subprocess.check_output(['git','show',base+':'+name],text=True))
current=ast.parse((ROOT/name).read_text())
old={n.name:ast.dump(n,include_attributes=False) for n in previous.body if isinstance(n,ast.FunctionDef) and n.name!='require_case_execution'}
new={n.name:ast.dump(n,include_attributes=False) for n in current.body if isinstance(n,ast.FunctionDef) and n.name!='require_case_execution'}
assert old==new
path=ROOT/'configs/physics_refinement_v2/conservative_execution_authorization.json'
auth=json.loads(path.read_text())
for name,digest in auth['source_sha256'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
output=ROOT/auth['outputs']['G5']
assert require_case_execution(case_id='G5',output=output,phase='supervisor')['execution_authorized']
assert not output.exists()
for args in [{},{'case_id':'G5','output':Path('/private/tmp/not_authorized'),'phase':'supervisor'},{'case_id':'P1','output':output,'phase':'supervisor'},{'case_id':'G5','output':output,'phase':'worker'},{'case_id':'E5','output':ROOT/auth['outputs']['E5'],'phase':'supervisor'}]:
    try:require_case_execution(**args)
    except PermissionError:pass
    else:raise AssertionError('Uncovered invocation admitted: '+str(args))
print(json.dumps(dict(activation_diff='PASS: only gate calls/context and gate implementation change',scientific_functions_unchanged=True,source_bindings_verified=len(auth['source_sha256']),gate_checks='G5 supervisor context allowed read-only; absent/wrong-path/gamma2/unsupervised/out-of-order denied',no_case_dispatched=True),indent=2))
