#!/usr/bin/env python3
import sys
sys.path.insert(0, r'c:\Users\Priyanga\OneDrive\Desktop\hackathon_proj')

from backend.api_server import app
import json

# Test the endpoints directly
with app.test_client() as client:
    print("Testing /api/performance endpoint:")
    response = client.get('/api/performance')
    print(f"  Status: {response.status_code}")
    data = response.get_json()
    print(f"  Success: {data.get('success')}")
    if data.get('success'):
        print(f"  Data length: {len(data.get('data', []))}")
    else:
        print(f"  Error: {data.get('error')}")
    print()
    
    print("Testing /api/tenant-stats endpoint:")
    response = client.get('/api/tenant-stats')
    print(f"  Status: {response.status_code}")
    data = response.get_json()
    print(f"  Success: {data.get('success')}")
    if data.get('success'):
        print(f"  Data length: {len(data.get('data', []))}")
        if len(data.get('data', [])) > 0:
            print(f"  First item: {data['data'][0]}")
    else:
        print(f"  Error: {data.get('error')}")
    print()
    
    print("Testing /api/improvement-summary endpoint:")
    response = client.get('/api/improvement-summary')
    print(f"  Status: {response.status_code}")
    data = response.get_json()
    print(f"  Success: {data.get('success')}")
    if data.get('success'):
        print(f"  Data: {json.dumps(data.get('data'), indent=2)}")
    else:
        print(f"  Error: {data.get('error')}")
        import traceback
        traceback.print_exc()
