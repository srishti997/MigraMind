"""Offline-only read-only synthetic ASGI factory. No listener or startup I/O."""
import asyncio
import re
import threading
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace
from typing import Annotated, Literal

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field

from .read_only_demo_fixture import ReadOnlyFixture, REFERENCE_DATE
from .pattern_insights import describe, mean

MAX_RESPONSE_BYTES = 8192
MAX_EMPTY_BODY_MESSAGES = 8
BODY_WAIT_SECONDS = 1.0
PATTERN_PATH = '/api/demo/v1/patterns'
PATHS = frozenset(('/api/demo/v1/records','/api/demo/v1/insights',PATTERN_PATH,'/api/demo/v1/readiness','/api/health','/api/ready'))
PATTERN_QUERIES = {b'': 30, b'days=7': 7, b'days=30': 30, b'days=90': 90}
MAX_QUERY_BYTES = 16
MAX_PATH_BYTES = 128
MAX_HEADERS = 32
MAX_HEADER_BYTES = 8192
MAX_CONCURRENT = 4
HOST_PATTERN = re.compile(r"(?=.{1,253}\Z)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)*\Z")
SECURITY_HEADERS = [(b"cache-control",b"no-store"),(b"x-content-type-options",b"nosniff"),(b"referrer-policy",b"no-referrer"),(b"x-frame-options",b"DENY")]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)


class Episode(StrictModel):
    date: str = Field(max_length=10)
    severity: int | None
    duration: int | None
    trigger: str = Field(max_length=100)
    notes: str = Field(max_length=200)
    symptoms: list[Annotated[str, Field(max_length=100)]] = Field(max_length=10)


class Wellness(StrictModel):
    date: str = Field(max_length=10)
    sleep_hours: float | None
    stress: int | None
    hydration_ml: int | None


class Early(StrictModel):
    symptom: str = Field(max_length=100)
    onset_at: str = Field(max_length=40)


class Daily(StrictModel):
    date: str = Field(max_length=10)
    revision: int
    status: Literal['migraine','no_migraine','unknown']


class Profile(StrictModel):
    name: str = Field(max_length=100)
    support: str = Field(max_length=200)
    avoid: str = Field(max_length=200)
    communication: str = Field(max_length=200)
    environment: str = Field(max_length=200)


class Records(StrictModel):
    episodes: list[Episode] = Field(max_length=2)
    wellness: list[Wellness] = Field(max_length=1)
    early_symptoms: list[Early] = Field(max_length=1)
    daily_status: list[Daily] = Field(max_length=1)
    support_profile: Profile


class Day(StrictModel):
    date: str = Field(max_length=10)
    episodes: int
    headache_reported: bool


class Insights(StrictModel):
    window_start: str = Field(max_length=10)
    window_end: str = Field(max_length=10)
    timezone_name: Literal['UTC']
    data_status: str = Field(max_length=40)
    headache_days: int | None
    episode_count: int | None
    average_severity: float | None
    severity_count: int
    average_duration_minutes: float | None
    duration_count: int
    wellness_days: int
    daily: list[Day] = Field(max_length=30)
    limitations: str = Field(max_length=500)



class Frequency(StrictModel):
    name: str = Field(max_length=100)
    count: int


class PatternDay(StrictModel):
    date: str = Field(max_length=10)
    episodes: int


class Patterns(StrictModel):
    window_start: str
    window_end: str
    timezone_name: Literal['UTC']
    days: Literal[7, 30, 90]
    status: Literal['insufficient_data', 'descriptive_records']
    episode_count: int
    headache_days: int
    average_severity: float | None
    severity_count: int
    missing_severity: int
    average_duration_minutes: float | None
    duration_count: int
    missing_duration: int
    symptom_frequencies: list[Frequency] = Field(max_length=20)
    associated_factor_frequencies: list[Frequency] = Field(max_length=20)
    recorded_dates: list[PatternDay] = Field(max_length=2)
    unrecorded_dates: int
    timed_episodes: int
    limitations: list[str] = Field(max_length=5)


class Readiness(StrictModel):
    window_start: str
    window_end: str
    timezone_name: Literal['UTC']
    fictional_record_counts: dict[str, int]
    recorded_episode_dates: int
    unrecorded_episode_dates: int
    missing_severity: int
    missing_duration: int
    missing_wellness_fields: dict[str, int]
    available_categories: list[str] = Field(max_length=8)
    descriptive_summary_available: bool
    timed_pattern_comparison_available: bool
    model_development_ready: Literal[False]
    limitations: list[str] = Field(max_length=5)


def _patterns(records, days):
    first=REFERENCE_DATE-timedelta(days=days-1)
    episodes=[e for e in records['episodes'] if first <= date.fromisoformat(e['date']) <= REFERENCE_DATE]
    # The existing timed pattern engine deliberately excludes date-only entries.
    rows=[SimpleNamespace(id=i, date=e['date'], severity=e['severity'], started_at=None, ended_at=None)
          for i,e in enumerate(episodes)]
    description=describe(rows, [], [], 'UTC', days, datetime.combine(REFERENCE_DATE, datetime.min.time(), timezone.utc))
    severity=[e['severity'] for e in episodes if e['severity'] is not None]
    duration=[e['duration'] for e in episodes if e['duration'] is not None]
    daily=Counter(e['date'] for e in episodes)
    symptoms=Counter(s for e in episodes for s in set(e['symptoms']))
    factors=Counter(e['trigger'] for e in episodes if e['trigger'] and e['trigger'].casefold() != 'unknown')
    frequencies=lambda values: [{'name':name,'count':count} for name,count in sorted(values.items())]
    return {'window_start':first.isoformat(),'window_end':REFERENCE_DATE.isoformat(),'timezone_name':'UTC',
        'days':days,'status':description['data_status'],'episode_count':len(episodes),
        'headache_days':len({e['date'] for e in episodes if e['severity'] is not None and e['severity']>0}),
        'average_severity':mean(severity),'severity_count':len(severity),'missing_severity':len(episodes)-len(severity),
        'average_duration_minutes':mean(duration),'duration_count':len(duration),'missing_duration':len(episodes)-len(duration),
        'symptom_frequencies':frequencies(symptoms),'associated_factor_frequencies':frequencies(factors),
        'recorded_dates':[{'date':day,'episodes':count} for day,count in sorted(daily.items())],
        'unrecorded_dates':days-len(daily),'timed_episodes':description['summary']['timed_episodes'],
        'limitations':['Fictional recorded observations only; unrecorded dates are unknown, not migraine-free.',
            'Date-only episodes cannot establish time of day or temporal comparisons.',
            'Associated factors are observations, not proven causes; no predictions or trends are inferred.']}


def _readiness(records):
    patterns=_patterns(records,30)
    wellness=records['wellness']
    counts={key:len(records[key]) for key in ('episodes','wellness','early_symptoms','daily_status')}
    counts['support_profiles']=int(bool(records['support_profile']))
    return {'window_start':patterns['window_start'],'window_end':patterns['window_end'],'timezone_name':'UTC',
        'fictional_record_counts':counts,'recorded_episode_dates':len(patterns['recorded_dates']),
        'unrecorded_episode_dates':patterns['unrecorded_dates'],'missing_severity':patterns['missing_severity'],
        'missing_duration':patterns['missing_duration'],
        'missing_wellness_fields':{key:sum(row[key] is None for row in wellness) for key in ('sleep_hours','stress','hydration_ml')},
        'available_categories':[key for key,value in counts.items() if value],
        'descriptive_summary_available':bool(patterns['episode_count']),
        'timed_pattern_comparison_available':False,'model_development_ready':False,
        'limitations':['Fictional dataset only; counts describe records, not clinical readiness.',
            'Date-only episodes and missing fields limit temporal analysis; unrecorded dates are unknown.',
            'No verified prospective outcomes or independent provenance; model development is not supported.']}

def _reply(value: BaseModel):
    data=value.model_dump_json().encode('utf-8')
    if len(data)>MAX_RESPONSE_BYTES:raise ValueError('response exceeds limit')
    return Response(content=data,media_type='application/json',headers={'Cache-Control':'no-store'})


class RequestBoundary:
    """Bound admission and input without trusting network-provided identity."""
    def __init__(self, app, allowed_hosts):
        self.app=app
        self.allowed_hosts=frozenset(host.encode('ascii') for host in allowed_hosts)
        self.capacity=threading.BoundedSemaphore(MAX_CONCURRENT)

    async def __call__(self,scope,receive,send):
        if scope['type']=='lifespan':return await self.app(scope,receive,send)
        if scope['type']=='websocket':return await send({'type':'websocket.close','code':1008})
        if scope['type']!='http':return
        response_started=False
        async def secured(message):
            nonlocal response_started
            if message['type']=='http.response.start':
                response_started=True
                headers=[(k,v) for k,v in message.get('headers',[]) if k.lower() not in {k for k,v in SECURITY_HEADERS}]
                message={**message,'headers':headers+SECURITY_HEADERS}
            await send(message)
        async def reject(status, detail):
            await JSONResponse({'detail':detail},status_code=status)(scope,receive,secured)
        if not self.capacity.acquire(blocking=False):
            return await reject(503,'Service unavailable')
        async def process():
            headers=scope.get('headers',[])
            path=scope.get('path','')
            if len(path)>MAX_PATH_BYTES or len(headers)>MAX_HEADERS:
                return await reject(400,'Request not allowed')
            if any(not isinstance(k,bytes) or not isinstance(v,bytes) or not k or any(c<33 or c>126 for c in k) or any(c<32 or c==127 for c in v) for k,v in headers):
                return await reject(400,'Request not allowed')
            if sum(len(k)+len(v) for k,v in headers)>MAX_HEADER_BYTES:
                return await reject(400,'Request not allowed')
            names=[k.lower() for k,v in headers]
            hosts=[v for k,v in headers if k.lower()==b'host']
            if len(hosts)!=1 or hosts[0] not in self.allowed_hosts or scope.get('scheme')!='https':
                return await reject(400,'Request not allowed')
            if any(k in (b'forwarded',b'x-forwarded-for',b'x-forwarded-proto',b'x-forwarded-host') for k in names):
                return await reject(400,'Request not allowed')
            if len(names)!=len(set(names)) or (b'transfer-encoding' in names and b'content-length' in names):
                return await reject(400,'Request not allowed')
            if path not in PATHS:return await reject(404,'Not found')
            if scope.get('method')!='GET':
                return await JSONResponse({'detail':'Method not allowed'},status_code=405,headers={'Allow':'GET'})(scope,receive,secured)
            lengths=[v for k,v in headers if k.lower()==b'content-length']
            query=scope.get('query_string',b'')
            valid_query=(len(query)<=MAX_QUERY_BYTES and (query in PATTERN_QUERIES if path==PATTERN_PATH else not query))
            if not valid_query or (lengths and lengths[0]!=b'0'):
                return await reject(400,'Request not allowed')
            for _ in range(MAX_EMPTY_BODY_MESSAGES):
                try:message=await asyncio.wait_for(receive(),timeout=BODY_WAIT_SECONDS)
                except (TimeoutError, asyncio.TimeoutError):return await reject(400,'Request not allowed')
                if message.get('type')!='http.request' or message.get('body',b''):
                    return await reject(400,'Request not allowed')
                if not message.get('more_body',False):break
            else:return await reject(400,'Request not allowed')
            async def consumed():return {'type':'http.request','body':b'','more_body':False}
            await self.app(scope,consumed,secured)
        # Shield the worker: cancellation of the caller must not release a slot
        # while a synchronous thread is still using the fixture.
        task=asyncio.create_task(process())
        def finished(done):
            self.capacity.release()
            if not done.cancelled():done.exception()
        task.add_done_callback(finished)
        try:
            await asyncio.shield(task)
        except asyncio.CancelledError:
            raise
        except Exception:
            # Endpoint handlers sanitize failures; avoid reflecting an unexpected error.
            if not response_started:return await reject(503,'Service unavailable')


def create_app(fixture: ReadOnlyFixture, *, allowed_hosts):
    """Accept only a fully initialized process-owned fixture; no path or engine."""
    if not isinstance(allowed_hosts, tuple) or not allowed_hosts or len(allowed_hosts)>8 or any(not isinstance(h,str) or not HOST_PATTERN.fullmatch(h) for h in allowed_hosts) or len(set(allowed_hosts))!=len(allowed_hosts):
        raise ValueError('Exact approved hosts required')
    if type(fixture) is not ReadOnlyFixture:raise ValueError('Verified synthetic fixture required')
    try:
        if fixture.verify() is not True:raise ValueError()
    except Exception:raise ValueError('Verified synthetic fixture required') from None
    app=FastAPI(openapi_url=None,docs_url=None,redoc_url=None,redirect_slashes=False)
    app.router.redirect_slashes=False
    app.add_middleware(RequestBoundary, allowed_hosts=allowed_hosts)

    @app.get('/api/health')
    def health():return JSONResponse({'status':'ok'},headers={'Cache-Control':'no-store'})

    @app.get('/api/ready')
    def ready():
        try:
            if fixture.verify() is not True:raise ValueError()
            return JSONResponse({'status':'ready'},headers={'Cache-Control':'no-store'})
        except Exception:return JSONResponse({'status':'unavailable'},status_code=503,headers={'Cache-Control':'no-store'})

    @app.get('/api/demo/v1/records')
    def records():
        try:return _reply(Records.model_validate(fixture.records()))
        except Exception:return JSONResponse({'detail':'Demonstration unavailable'},status_code=503,headers={'Cache-Control':'no-store'})

    @app.get('/api/demo/v1/insights')
    def insights():
        try:return _reply(Insights.model_validate(fixture.summary()))
        except Exception:return JSONResponse({'detail':'Demonstration unavailable'},status_code=503,headers={'Cache-Control':'no-store'})

    @app.get(PATTERN_PATH)
    def patterns(request: Request):
        try:return _reply(Patterns.model_validate(_patterns(fixture.records(), PATTERN_QUERIES[request.scope.get('query_string',b'')])))
        except Exception:return JSONResponse({'detail':'Demonstration unavailable'},status_code=503,headers={'Cache-Control':'no-store'})

    @app.get('/api/demo/v1/readiness')
    def readiness():
        try:return _reply(Readiness.model_validate(_readiness(fixture.records())))
        except Exception:return JSONResponse({'detail':'Demonstration unavailable'},status_code=503,headers={'Cache-Control':'no-store'})

    return app


def main():
    raise SystemExit('Read-only hosted serving blocked pending ingress and resource review')


if __name__=='__main__':main()
