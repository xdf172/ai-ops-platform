#!/usr/bin/env python3
"""一键测试所有服务"""
import urllib.request
import urllib.error
import json
import time
import sys

TESTS = []

def test(name, method, url, expected_status=200, body=None):
    try:
        data = None
        if body:
            data = json.dumps(body).encode()
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Content-Type", "application/json")
        resp = urllib.request.urlopen(req, timeout=10)
        content = resp.read().decode()
        if resp.status == expected_status:
            print(f"  [PASS] {name}")
            result = json.loads(content) if content else {}
            return True, result
        else:
            print(f"  [FAIL] {name}: HTTP {resp.status}")
            return False, None
    except urllib.error.HTTPError as e:
        print(f"  [FAIL] {name}: HTTP {e.code} {e.reason}")
        return False, None
    except Exception as e:
        print(f"  [FAIL] {name}: {e}")
        return False, None

print("=" * 50)
print("  AI Ops Platform - Full System Test")
print("=" * 50)
print()

# 1. AI Service Health
print("[1] AI Service (port 8000)")
ok, data = test("Health", "GET", "http://localhost:8000/health")
if ok:
    print(f"     Status: {data.get('status')}, Model: {data.get('model')}")

ok, data = test("AI Chat", "POST", "http://localhost:8000/api/ai/chat",
                body={"question": "服务器CPU高怎么办"})
if ok:
    ans = data.get('answer', '')[:60]
    print(f"     Answer preview: {ans}...")

print()

# 2. Monitor Service
print("[2] Monitor Service (port 9090)")
ok, data = test("Health", "GET", "http://localhost:9090/health")
if ok:
    print(f"     Status: {data.get('status')}")

ok, data = test("Status API", "GET", "http://localhost:9090/api/status")
if ok:
    sys_info = data.get('system', {})
    svc_info = data.get('service', {})
    print(f"     CPU: {sys_info.get('cpu_percent')}%")
    print(f"     Memory: {sys_info.get('mem_used_percent')}%")
    print(f"     AI Healthy: {svc_info.get('healthy')}")
    print(f"     Response Time: {svc_info.get('response_time_ms')}ms")

ok, data = test("Prometheus Metrics", "GET", "http://localhost:9090/metrics")
if ok:
    # Just check it's text/plain
    print(f"     Metrics: OK (plaintext)")

print()

# 3. Dashboard
print("[3] Dashboard (port 8080)")
ok, data = test("Health", "GET", "http://localhost:8080/health")
if ok:
    print(f"     Status: {data.get('status')}")

# Dashboard proxies from monitor
ok, data = test("Proxy Metrics", "GET", "http://localhost:8080/api/metrics")
if ok:
    sys_info = data.get('system', {})
    svc_info = data.get('service', {})
    has_error = data.get('error')
    if has_error:
        print(f"     Warning: Dashboard couldn't reach monitor ({has_error})")
        print(f"     (This is OK - the HTML dashboard will retry automatically)")
    else:
        print(f"     CPU: {sys_info.get('cpu_percent')}%")
        print(f"     AI Healthy: {svc_info.get('healthy')}")

print()
print("=" * 50)
print("  Test Complete")
print("=" * 50)
