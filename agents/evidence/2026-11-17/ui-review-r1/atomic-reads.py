import hashlib, io, os, threading, time, json
from databricks.sdk import WorkspaceClient
w = WorkspaceClient(profile="weather-signal")
P = "/Volumes/workspace/review_ui_r1_s/review_ui_r1_vol/snapshot.json"
A = os.urandom(3_000_000); B = os.urandom(2_000_000)
sha = {hashlib.sha256(A).hexdigest(): "A", hashlib.sha256(B).hexdigest(): "B"}
w.files.upload(P, io.BytesIO(A), overwrite=True)
m = w.files.get_metadata(P); print("metadata", m.content_length, m.last_modified)
stop = False; seen = {}; bad = []
def reader():
    while not stop:
        try:
            d = w.files.download(P).contents.read()
            k = sha.get(hashlib.sha256(d).hexdigest())
            seen[k] = seen.get(k, 0) + 1
            if k is None: bad.append(len(d))
        except Exception as e:
            seen["err:" + type(e).__name__] = seen.get("err:" + type(e).__name__, 0) + 1
ts = [threading.Thread(target=reader) for _ in range(3)]
[t.start() for t in ts]
t0 = time.time()
for i in range(12):
    w.files.upload(P, io.BytesIO(B if i % 2 == 0 else A), overwrite=True)
stop = True; [t.join() for t in ts]
print("reads", seen, "torn", bad, "writes 12 in %.1fs" % (time.time() - t0))
