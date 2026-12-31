"""Prove which version is live, that signed calls work and that unsigned calls are refused."""
import os
import sys
import urllib.error
import urllib.request

from common import ENDPOINT, clients, deployed_package, golden_check

sm, runtime = clients()
ep, package = deployed_package(sm)
print(f"status={ep['EndpointStatus']}\nconfig={ep['EndpointConfigName']}\nmodel_package={package}\n")
print("Authenticated (SigV4) invocation:")
ok = golden_check(runtime)

url = f"https://runtime.sagemaker.{os.environ['AWS_REGION']}.amazonaws.com/endpoints/{ENDPOINT}/invocations"
request = urllib.request.Request(url, data=b"{}", headers={"Content-Type": "application/json"})
try:
    urllib.request.urlopen(request, timeout=10)
    print("\nUNEXPECTED: unauthenticated request accepted")
    ok = False
except urllib.error.HTTPError as err:
    print(f"\nUnauthenticated request refused: HTTP {err.code}")
    ok = ok and err.code == 403
sys.exit(0 if ok else 1)
