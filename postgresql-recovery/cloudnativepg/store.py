#!/usr/bin/env python3
"""Runs in the client pod. mk <bucket> | freeze <src> <cutoff-epoch> | sizes <bucket>"""
import sys, json, boto3
from datetime import datetime, timezone
s3 = boto3.client("s3", endpoint_url="http://store:9000", aws_access_key_id="labstore", aws_secret_access_key="labstore-test-only", region_name="us-east-1")
def ls(b):
    out = []
    for p in s3.get_paginator("list_objects_v2").paginate(Bucket=b): out += p.get("Contents", [])
    return out
cmd = sys.argv[1]
if cmd == "mk":
    try: s3.create_bucket(Bucket=sys.argv[2])
    except s3.exceptions.BucketAlreadyOwnedByYou: pass
elif cmd == "freeze":
    src, cut = sys.argv[2], datetime.fromtimestamp(float(sys.argv[3]), timezone.utc)
    try: s3.create_bucket(Bucket="frozen")
    except s3.exceptions.BucketAlreadyOwnedByYou: pass
    for o in ls("frozen"): s3.delete_object(Bucket="frozen", Key=o["Key"])
    objs = [o for o in ls(src) if o["LastModified"] <= cut]
    ids = sorted({o["Key"].split("/base/")[1].split("/")[0] for o in objs if "/base/" in o["Key"] and o["Key"].endswith("backup.info")})
    newest, n, size, base, wal, late = ids[-1], 0, 0, 0, [], len(ls(src)) - len(objs)
    for o in objs:
        k = o["Key"]
        if "/base/" in k and f"/base/{newest}/" not in k: continue
        s3.copy_object(Bucket="frozen", Key=k, CopySource={"Bucket": src, "Key": k}); n += 1; size += o["Size"]
        if "/base/" in k: base += o["Size"]
        elif "/wals/" in k: wal.append([k.split("/")[-1], o["LastModified"].isoformat(), o["Size"]])
    wal.sort()
    print(json.dumps({"backup_id": newest, "objects": n, "bytes": size, "base_bytes": base, "wal_files": len(wal), "last_wal": wal[-1], "objects_after_failure_left_out": late}))
elif cmd == "rm":   # negative test: drop matching objects from the frozen copy
    hit = [o["Key"] for o in ls("frozen") if sys.argv[2] in o["Key"]]
    for k in hit: s3.delete_object(Bucket="frozen", Key=k)
    print(json.dumps(hit))
