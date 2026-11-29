#!/usr/bin/env python3
"""Download pilot SLC scenes via ASF with chunked retry + resume (needs NASA Earthdata).

Set EARTHDATA_USER / EARTHDATA_PASS env vars, or create ~/.netrc:
    machine urs.earthdata.nasa.gov login <user> password <pass>

Free registration: https://urs.earthdata.nasa.gov/users/new
NOTE: on a brand-new account, log in once at https://search.asf.alaska.edu
in a browser first so the ASF app is authorized for the account.

Strategy: long single-stream downloads stall on this network, so each file is
fetched in 256 MB Range chunks, each chunk retried independently. Resumable.
"""
import os, csv, time
import asf_search as asf

RAW = "/home/hatch/workspace/insar-pilot/data/raw"
INV = "/home/hatch/workspace/insar-pilot/data/scene_inventory.csv"
CHUNK = 64 * 1024 * 1024  # 64 MB per Range request

user = os.environ.get("EARTHDATA_USER")
pw = os.environ.get("EARTHDATA_PASS")
session = asf.ASFSession()
if user and pw:
    session.auth_with_creds(user, pw)
    print("Authenticated with Earthdata", flush=True)
else:
    raise SystemExit("ERROR: no EARTHDATA_USER/PASS in environment - refusing anonymous run")


def get_total(url, session):
    r = session.get(url, headers={"Range": "bytes=0-0"}, stream=True, timeout=60)
    try:
        cr = r.headers.get("Content-Range", "")
        if "/" in cr:
            return int(cr.rsplit("/", 1)[1])
        cl = r.headers.get("Content-Length")
        return int(cl) if cl else None
    finally:
        r.close()


def get_chunk(url, session, start, end, retries=8):
    for a in range(retries):
        try:
            with session.get(url, headers={"Range": f"bytes={start}-{end}"},
                             stream=True, timeout=120) as r:
                if r.status_code in (401, 403):
                    raise SystemExit(f"AUTH FAILED: HTTP {r.status_code}")
                if r.status_code == 416:
                    return b""
                if r.status_code not in (200, 206):
                    raise RuntimeError(f"HTTP {r.status_code}")
                data = r.content
                if r.status_code == 206 and len(data) != end - start + 1:
                    raise RuntimeError(f"short chunk {len(data)}")
                return data
        except SystemExit:
            raise
        except Exception as e:
            time.sleep(min(20 * (a + 1), 120))
    raise RuntimeError(f"chunk {start}-{end} failed after {retries} retries")


def download_resumable(url, out, session):
    total = get_total(url, session)
    if total:
        print(f"  total size: {total/1e9:.2f} GB", flush=True)
    have = os.path.getsize(out) if os.path.exists(out) else 0
    if total and have >= total:
        return True
    mode = "ab" if have > 0 else "wb"
    if have > 0:
        print(f"  resuming at {have/1e9:.2f} GB", flush=True)
    with open(out, mode) as f:
        pos = have
        while True:
            if total and pos >= total:
                break
            end = pos + CHUNK - 1
            if total:
                end = min(end, total - 1)
            data = get_chunk(url, session, pos, end)
            if not data:
                break
            f.write(data)
            f.flush()
            pos += len(data)
            print(f"  ... {pos/1e9:.2f} GB", flush=True)
            if total is None:  # unknown size: one chunk was enough of a probe, keep going
                pass
    got = os.path.getsize(out)
    return (total is None) or (got >= total * 0.999)


names = []
with open(INV) as f:
    for row in csv.DictReader(f):
        names.append(row["scene_name"].strip())

results = asf.search(granule_list=names)
seen, uniq = set(), []
for r in results:
    sn = r.properties["sceneName"]
    if sn not in seen:
        seen.add(sn)
        uniq.append(r)
results = uniq
print(f"matched {len(results)}/{len(names)} unique scenes", flush=True)
missing = set(names) - {r.properties["sceneName"] for r in results}
if missing:
    print("MISSING:", sorted(missing), flush=True)

os.makedirs(RAW, exist_ok=True)
failed = []
for r in results:
    name = r.properties["sceneName"]
    out = os.path.join(RAW, name + ".zip")
    url = r.properties["url"]
    print(f"downloading: {name}", flush=True)
    try:
        ok = download_resumable(url, out, session)
    except SystemExit:
        raise
    except Exception as e:
        print(f"  FAILED: {type(e).__name__}: {str(e)[:150]}", flush=True)
        ok = False
    have = os.path.getsize(out) if os.path.exists(out) else 0
    print(f"{'OK' if ok else 'FAILED'}: {name}.zip = {have/1e9:.2f} GB", flush=True)
    if not ok:
        failed.append(name)

if failed:
    print("FAILED SCENES:", failed, flush=True)
    raise SystemExit(1)
print("download complete", flush=True)
