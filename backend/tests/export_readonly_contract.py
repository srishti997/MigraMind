"""Emit bounded synthetic ASGI responses for offline cross-language tests only."""
import json
from fastapi.testclient import TestClient
from app.read_only_demo_api import create_app, MAX_RESPONSE_BYTES
from app.read_only_demo_fixture import ReadOnlyFixture


def main():
    fixture=ReadOnlyFixture()
    try:
        app=create_app(fixture,allowed_hosts=('testserver',))
        paths=['/api/demo/v1/records','/api/demo/v1/insights',
               '/api/demo/v1/patterns?days=7','/api/demo/v1/patterns?days=30',
               '/api/demo/v1/patterns?days=90','/api/demo/v1/readiness','/api/health','/api/ready']
        with TestClient(app,base_url='https://testserver') as client:
            output={}
            for path in paths:
                response=client.get(path)
                if response.status_code!=200 or len(response.content)>MAX_RESPONSE_BYTES:
                    raise RuntimeError('Synthetic contract unavailable')
                output[path]=response.json()
        print(json.dumps(output,separators=(',',':')))
    finally:
        fixture.close()


if __name__=='__main__':main()
