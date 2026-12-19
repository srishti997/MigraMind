"""Read-only, private review of the single Supabase staging finding. No routine calls."""
import hashlib
import re
from psycopg.rows import dict_row
from app.stage_policy import RLS_BODY_SHA256 as REVIEWED_SHA256

# Documentation baseline for diagnostic comparisons only.
RLS_BODY_SHA256 = 'b4d9db7df4d63ce144569a532caf6297717610c6e3390e6ccfb53d74c5bb4d6b'

# Only fixed catalog queries. No names, definitions or config values become SQL.
# prosrc avoids deparsing argument defaults. Never display it or arbitrary GUCs.
IDENTITY = """
SELECT p.proname AS name, n.nspname AS schema_name, p.prokind AS kind,
       pg_catalog.oidvectortypes(p.proargtypes) AS arguments,
       pg_catalog.format_type(p.prorettype,NULL) AS result, p.proretset AS returns_set,
       l.lanname AS language, p.prosecdef AS definer, p.provolatile AS volatility,
       r.rolname AS owner_name, r.oid AS owner_oid, r.rolsuper AS superuser,
       r.rolbypassrls AS bypassrls, r.rolcreaterole AS createrole,
       p.proacl IS NULL AS default_acl,
       pg_catalog.has_schema_privilege('public',n.oid,'USAGE') AS schema_usage,
       pg_catalog.has_function_privilege('public',p.oid,'EXECUTE') AS executable,
       ARRAY(SELECT substring(setting FROM 13) FROM pg_catalog.unnest(p.proconfig) setting
             WHERE pg_catalog.left(setting,12)='search_path=') AS paths,
       p.prosqlbody IS NOT NULL AS parsed_body,
       CASE WHEN p.prokind='f' AND p.pronargs=0 AND p.pronargdefaults=0
                 AND p.proname='rls_auto_enable' AND n.nspname='public'
                 AND p.prorettype='pg_catalog.event_trigger'::regtype AND l.lanname='plpgsql'
                 AND pg_catalog.octet_length(p.prosrc)<=262144
            THEN pg_catalog.pg_get_functiondef(p.oid) END AS definition,
       CASE WHEN pg_catalog.octet_length(p.prosrc)<=262144 THEN p.prosrc END AS body
FROM pg_catalog.pg_proc p
JOIN pg_catalog.pg_namespace n ON n.oid=p.pronamespace
JOIN pg_catalog.pg_roles r ON r.oid=p.proowner
JOIN pg_catalog.pg_language l ON l.oid=p.prolang
WHERE p.oid=17273 AND n.oid=2200
"""
ACL = """
SELECT a.grantor,a.grantee,a.is_grantable
FROM pg_catalog.pg_proc p CROSS JOIN LATERAL
 pg_catalog.aclexplode(coalesce(p.proacl,pg_catalog.acldefault('f',p.proowner))) a
WHERE p.oid=17273 AND a.privilege_type='EXECUTE' ORDER BY a.grantee,a.grantor
"""
DEPS = """
SELECT 'outgoing' AS direction,d.deptype,c.relname AS catalog,d.refobjid AS oid,
       d.refobjsubid AS subid,e.extname,e.extversion
FROM pg_catalog.pg_depend d
JOIN pg_catalog.pg_class c ON c.oid=d.refclassid
LEFT JOIN pg_catalog.pg_extension e ON c.oid='pg_catalog.pg_extension'::regclass AND e.oid=d.refobjid
WHERE d.classid='pg_catalog.pg_proc'::regclass AND d.objid=17273
UNION ALL
SELECT 'incoming',d.deptype,c.relname,d.objid,d.objsubid,NULL,NULL
FROM pg_catalog.pg_depend d JOIN pg_catalog.pg_class c ON c.oid=d.classid
WHERE d.refclassid='pg_catalog.pg_proc'::regclass AND d.refobjid=17273
ORDER BY 1,2,3,4 LIMIT 101
"""
TRIGGERS = """
SELECT oid,evtevent,evtenabled,evttags,evtname='ensure_rls' AS expected_name,
       pg_catalog.pg_get_userbyid(evtowner)='postgres' AS expected_owner
FROM pg_catalog.pg_event_trigger WHERE evtfoid=17273
"""
# Whitespace-folded Supabase docs example, for triage only. No trust decision.
# https://supabase.com/docs/guides/database/postgres/event-triggers
EXAMPLE = 'fe775b316afdda5d1865eb037c18eaeb01aa3e0f65a4540d5864fe786c27004c'



# Diagnostics only. The ACL continues to use the raw SHA-256 in stage_policy.
# This restricted lexer accepts just the syntax in the reviewed example.
# Unknown syntax, quoting or directives never qualify as formatting.
_TOKEN = re.compile(r"[A-Za-z_][A-Za-z_0-9$]*|[(),.;*=<>:%+!|/-]|'(?:[^'\\]|'')*'")
_SPACE = re.compile(r'[ \t\r\n\f]+')
_COMMENT = re.compile(r'/\*|\*/')


def scan(body):
    tokens, locations, comments = [], [], []
    pos = 0
    while pos < len(body):
        space = _SPACE.match(body,pos)
        if space:
            pos = space.end()
            continue
        if body.startswith('--',pos):
            comments.append(('line',pos))
            pos = re.compile(r'[^\r\n]*').match(body,pos).end()
            continue
        if body.startswith('/*',pos):
            comments.append(('block',pos))
            depth = 1
            pos += 2
            while depth:
                marker = _COMMENT.search(body,pos)
                if not marker:
                    raise ValueError('unfinished block')
                depth += 1 if marker.group()=='/*' else -1
                pos = marker.end()
            continue
        part = _TOKEN.match(body,pos)
        if not part or len(tokens)>=512:
            raise ValueError('unreviewed syntax')
        tokens.append(part.group())
        locations.append(pos)
        pos = part.end()
    return tokens,locations,comments


def digest(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def token_hash(tokens):
    return digest('\0'.join(tokens))


# Consecutive sections of the exact Phase 19H reference, in source order.
# Length and NUL-delimited SHA-256 cover every token including literal bytes.
SECTIONS = (
    ('declaration',5,'701b5643319c92a5ade3e08632532cd0eb0ad0db677758a86ee5234e42d580a5'),
    ('event query and tag/type filters',28,'ff9f1cae99e0e58acf0519d788753e36b0129f1fb1cbfb9718aab51b1513b6ef'),
    ('public-only and temporary schema guards',41,'af43bd58c681f0bb7bc01e1ef9b1aece81ff87697227ecc4c560daf8e489ee5a'),
    ('dynamic ALTER, identifier and success log',19,'a05bc9954cf3e4e7f0d761a2833ae769adacdf5fa19f117fc2d3479970253905'),
    ('exception handler and rethrow',16,'ae37ce37c11bd85c96cfdabef0ddf35635e8caed36e74b83ff8c82e760c17c27'),
    ('skip log and termination',21,'12472e1faa9870910314e55c5b3caf80d34482ef36ad6131d7fb8595af64b870'),
)


def reference_gaps():
    # Whitespace immediately before each reference token and after the last.
    gaps = ['']*131
    for i in (2,6,7,9,11,15,16,17,20,22,25,26,27,34,37,38,39,40,41,44,45,48,49,52,
              53,54,59,60,63,64,65,66,67,70,71,72,73,76,80,86,87,89,95,96,98,99,101,
              111,112,114,118,123,126):
        gaps[i] = ' '
    for i,indent in {0:0,1:2,4:0,5:2,8:4,10:4,14:4,24:6,32:2,33:5,74:6,75:8,
                     85:8,93:6,94:8,97:10,105:10,107:6,109:5,110:8,122:5,125:2,
                     128:0,130:0}.items():
        gaps[i] = '\n'+' '*indent
    return gaps


# Render only fixed SQL vocabulary. Unknown names get local aliases so data
# flow remains visible. Never echo arbitrary literals, comments or source lines.
_WORDS = {w.lower():w for w in """
DECLARE cmd record text name oid regclass varchar sql stmt query tbl table_name
schema_name object_name object_identity object_type objid classid objsubid
relname relnamespace nspname pg_class pg_namespace pg_catalog pg_temp
BEGIN END LOOP ELSE ELSIF IF THEN EXECUTE format quote_ident quote_literal
parse_ident split_part concat replace substring lower upper trim btrim
SELECT INTO FROM JOIN ON WHERE AS AND OR NOT IS NULL STRICT USING
RAISE LOG NOTICE WARNING EXCEPTION WHEN OTHERS SQLERRM SQLSTATE
RETURN CONTINUE PERFORM SET MESSAGE DETAIL HINT ERRCODE
insufficient_privilege undefined_table duplicate_object
""".split()}
_WORDS.update({c:c for c in '(),.;*=<>:%+!|/-'})
_ALTER = re.compile(
    r"'alter table (?:if exists )?(?:only )?%(?:[12][$])?[IsL]"
    r"(?:[.]%(?:[12][$])?[IsL])? (?:enable|disable|force) row level security;?'",
    re.ASCII | re.I)


def review_sql(tokens,locations,body,start,end):
    names = {}
    lines = {}
    for i in range(start,end):
        token = tokens[i]
        if token.startswith("'"):
            if _ALTER.fullmatch(token) or token in ("'%I.%I'","'%s.%s'","'.'","'%I'","'%s'"):
                display = token
            else:
                display = '[redacted literal]'
        else:
            display = _WORDS.get(token.lower())
            if display is None:
                display = names.setdefault(token.lower(),f'[name{len(names)+1}]')
        line = body.count('\n',0,locations[i])+1
        lines.setdefault(line,[]).append(display)
    for line,parts in lines.items():
        print(f'[SQL L{line}]',' '.join(parts))


def compare_body(row):
    print('[19I] Read-only definition comparison')
    try:
        _compare_body(row)
    finally:
        print('[19I end] Comparison cannot authorise or change an ACL pin.')


def _compare_body(row):
    body = row['body']
    if not body or row['parsed_body'] or row['language']!='plpgsql':
        print('Definition comparison unavailable. Keep blocked.')
        return
    if row.get('definition'):
        print('Catalog definition SHA-256:',digest(row['definition']))
    print('Live prosrc SHA-256:',digest(body))
    print('Reference prosrc SHA-256:',RLS_BODY_SHA256)
    print('UTF-8 bytes:',len(body.encode()),'LF:',body.count('\n'),'CR:',body.count('\r'))
    if digest(body)==REVIEWED_SHA256:
        print('Exact reviewed Phase 19I body. Full project and trigger binding still required.')
        return
    try:
        tokens,locations,comments = scan(body)
    except ValueError:
        print('Unreviewed syntax or size. No equivalence established.')
        return
    print('Comment starts (kind, character offset):',comments[:20],'total:',len(comments))
    cursor = 0
    exact = True
    unmatched = []
    for label,count,expected in SECTIONS:
        # Find later sections independently when an earlier change shifts offsets.
        start = next((i for i in range(cursor,len(tokens)-count+1)
                      if token_hash(tokens[i:i+count])==expected),None)
        if start is None:
            print('[DIFF]',label,'absent or changed')
            exact = False
            continue
        if start!=cursor:
            print('[DIFF]',start-cursor,'unmatched tokens before',label)
            unmatched.append((cursor,start))
            exact = False
        print('[MATCH]',label,'at character',locations[start])
        cursor = start+count
    if cursor!=len(tokens):
        print('[DIFF]',len(tokens)-cursor,'unmatched trailing tokens')
        unmatched.append((cursor,len(tokens)))
        exact = False
    if not exact:
        if row.get('definition') and row.get('name')=='rls_auto_enable' and row.get('schema_name')=='public':
            print('Changed SQL only, normalised spacing and case. Aliases local to each fragment.')
            for start,end in unmatched:
                review_sql(tokens,locations,body,start,end)
        print('Executable or literal difference possible. Keep blocked.')
    elif digest(body)==RLS_BODY_SHA256:
        print('Exact reference body.')
    else:
        gaps = reference_gaps()
        reconstructed = ''.join(gap+t for gap,t in zip(gaps,tokens))+gaps[-1]
        if digest(reconstructed)!=RLS_BODY_SHA256:
            print('Reference reconstruction failed. Keep blocked.')
            return
        ends = [0]+[i+len(t) for i,t in zip(locations,tokens)]
        changed = [i for i,(a,b) in enumerate(zip(ends,locations+[len(body)]))
                   if body[a:b]!=gaps[i]]
        print('Changed gaps (zero-based, 130 is trailing):',changed)
        print('All 130 tokens match, including quoted literals. Differences limited to',
              'comments and/or formatting.' if comments else 'formatting.')


def metadata(value):
    return value if re.fullmatch(r'[a-zA-Z0-9_ ,."\[\]-]{0,160}',value) else '[redacted]'


def indicators(row):
    body = row['body']
    if not body or row['parsed_body'] or row['language'] not in ('sql','plpgsql'):
        return 'Source unavailable, parsed SQL or native code. Manual review required.'
    patterns = {
        'query':r'\b(select|from|join)\b',
        'record changes':r'\b(insert|update|delete|truncate|merge|copy)\b',
        'DDL':r'\b(create|alter|drop)\b',
        'dynamic SQL':r'\bexecute\b',
        'privileges/session':r'\b(grant|revoke|role|set_config|session_authorization)\b',
        'indirect calls':r'\b(call|perform)\b',
        'external access':r'\b(http|net|dblink|pg_read_file|pg_write_file|vault|program)\w*',
        'DDL event context':r'\bpg_event_trigger_ddl_commands\b',
        'enable RLS':r'\benable\s+row\s+level\s+security\b',
        'disable RLS':r'\bdisable\s+row\s+level\s+security\b',
    }
    flags = [name for name,pattern in patterns.items() if re.search(pattern,body,re.I)]
    fingerprint = hashlib.sha256(' '.join(body.split()).encode()).hexdigest()
    if fingerprint==EXAMPLE:
        flags.append('matches whitespace-folded Supabase RLS example')
    return 'Static indicators only: '+(', '.join(flags) or 'inconclusive')


def inspect_17273(db):
    with db.transaction():
        db.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
        if db.execute('SHOW transaction_read_only').fetchone()!=('on',):
            raise SystemExit('Routine inspection requires read-only mode.')
        with db.cursor(row_factory=dict_row) as cur:
            row=cur.execute(IDENTITY).fetchone()
            if not row:
                print('[17273] No routine at the reported schema/OID pair. Do not infer identity.')
                return
            acl=cur.execute(ACL).fetchall()
            deps=cur.execute(DEPS).fetchall()
            triggers=cur.execute(TRIGGERS).fetchall()
        print('[17273] schema_oid=2200', metadata(row['schema_name'])+'.'+metadata(row['name'])
              +'('+metadata(row['arguments'])+')', 'returns', 'setof' if row['returns_set'] else '',
              metadata(row['result']), 'kind='+row['kind'], 'language='+metadata(row['language']))
        print('Owner',metadata(row['owner_name']),row['owner_oid'],'superuser',row['superuser'],
              'bypassrls',row['bypassrls'],'createrole',row['createrole'])
        print('SECURITY DEFINER',row['definer'],'PUBLIC schema USAGE',row['schema_usage'],
              'PUBLIC EXECUTE',row['executable'],'default ACL',row['default_acl'])
        print('Configured search_path:',metadata(row['paths'][0]) if row['paths'] else 'caller-dependent')
        print('EXECUTE ACL (grantor OID, grantee OID or PUBLIC, grant option):',
              [(a['grantor'],a['grantee'] or 'PUBLIC',a['is_grantable']) for a in acl])
        members=[metadata(d['extname'])+' '+metadata(d['extversion']) for d in deps
                 if d['deptype']=='e' and d['extname']]
        print('Extension membership:',members or 'not established')
        print('Catalog dependencies (direction, dependency type, catalog, OID, sub-ID):',
              [(d['direction'],d['deptype'],metadata(d['catalog']),d['oid'],d['subid']) for d in deps[:100]])
        if len(deps)>100:
            print('Dependency report truncated.')
        for trigger in triggers:
            print('Event trigger',trigger['oid'],metadata(trigger['evtevent']),trigger['evtenabled'],
                  [metadata(tag) for tag in trigger['evttags'] or []],
                  'expected name',trigger.get('expected_name'),'expected owner',trigger.get('expected_owner'))
        match = bool(row['body'] and hashlib.sha256(row['body'].encode('utf-8')).hexdigest()==RLS_BODY_SHA256)
        print('Documentation baseline match (informational):',match)
        print('Reviewed staging body SHA-256 match:',bool(row['body'] and digest(row['body'])==REVIEWED_SHA256))
        compare_body(row)
        print(indicators(row))
        print('Review only. No routine executed. The ACL check independently verifies the entire binding.')
