import json
import subprocess
import sys

ROLE = "arn:aws:iam::641892070186:role/PDC-GitHub-Actions"
ACCOUNT = "641892070186"
REGION = "us-east-1"
BUCKET = "aws-sam-cli-managed-default-samclisourcebucket-egtdad8nb8do"
EXEC_ROLE = f"arn:aws:iam::{ACCOUNT}:role/pdc-sam-stack-GetStoreItemsFunctionRole-abEXDS6w3wgp"
CF_DIST = f"arn:aws:cloudfront::{ACCOUNT}:distribution/EK1Y213D2VS76"
API = f"arn:aws:apigateway:{REGION}::/apis/gbwh0xnh8i"
CONTEXT = json.dumps([
    {"ContextKeyName": "iam:PassedToService", "ContextKeyValues": ["lambda.amazonaws.com"], "ContextKeyType": "string"},
    {"ContextKeyName": "cloudformation:ChangeSetName", "ContextKeyValues": ["samcli-deploy1796876204"], "ContextKeyType": "string"}
])

def aws(*args):
    result = subprocess.run(["aws", *args, "--output", "json"], capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    return json.loads(result.stdout)

stack = aws("cloudformation", "describe-stacks", "--stack-name", "pdc-sam-stack")["Stacks"][0]
events = aws("cloudformation", "describe-stack-events", "--stack-name", "pdc-sam-stack")["StackEvents"]
function_name = next(e["PhysicalResourceId"] for e in events if e["LogicalResourceId"] == "GetStoreItemsFunction" and e.get("PhysicalResourceId"))
fn = f"arn:aws:lambda:{REGION}:{ACCOUNT}:function:{function_name}"
print("Stack status:", stack["StackStatus"], flush=True)
print("CloudFormation service role:", stack.get("RoleARN", "None (uses caller credentials)"), flush=True)

tests = [
    ("cloudformation:CreateChangeSet", stack["StackId"]),
    ("cloudformation:GetTemplateSummary", stack["StackId"]),
    ("cloudformation:DeleteChangeSet", stack["StackId"]),
    ("cloudformation:DescribeChangeSet", stack["StackId"]),
    ("cloudformation:ExecuteChangeSet", stack["StackId"]),
    ("cloudformation:DescribeStacks", stack["StackId"]),
    ("cloudformation:DescribeStackEvents", stack["StackId"]),
    ("cloudfront:GetDistribution", CF_DIST),
    ("cloudfront:GetDistributionConfig", CF_DIST),
    ("s3:GetObject", f"arn:aws:s3:::{BUCKET}/GetStoreItemsFuncLambda.zip"),
    ("s3:GetObject", f"arn:aws:s3:::{BUCKET}/pdc-github-actions/preflight.zip"),
    ("s3:PutObject", f"arn:aws:s3:::{BUCKET}/pdc-github-actions/preflight.zip"),
    ("s3:GetBucketLocation", f"arn:aws:s3:::{BUCKET}"),
    ("s3:ListBucket", f"arn:aws:s3:::{BUCKET}"),
    ("iam:GetRole", EXEC_ROLE),
    ("iam:PassRole", EXEC_ROLE),
    ("lambda:GetFunction", fn),
    ("lambda:GetFunctionConfiguration", fn),
    ("lambda:UpdateFunctionCode", fn),
    ("lambda:UpdateFunctionConfiguration", fn),
    ("apigateway:GET", API),
    ("apigateway:PATCH", API),
    ("apigateway:PUT", API),
]
failures = 0
for action, resource in tests:
    try:
        response = aws("iam", "simulate-principal-policy", "--policy-source-arn", ROLE,
                       "--action-names", action, "--resource-arns", resource, "--context-entries", CONTEXT)
        result = response["EvaluationResults"][0]
        decision = result["EvalDecision"]
        missing = result.get("MissingContextValues", [])
        print(f"{decision.upper():14} {action} | {resource} | missing context: {missing}", flush=True)
        if decision != "allowed" or missing:
            failures += 1
    except Exception as exc:
        print(f"ERROR {action}: {exc}", flush=True)
        failures += 1

print(f"Preflight: {len(tests) - failures}/{len(tests)} checks allowed.", flush=True)
sys.exit(1 if failures else 0)
