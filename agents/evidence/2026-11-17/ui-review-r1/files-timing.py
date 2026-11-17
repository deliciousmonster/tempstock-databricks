import io, os, time
from databricks.sdk import WorkspaceClient
w = WorkspaceClient(profile="weather-signal")
P = "/Volumes/workspace/review_ui_r1_s/review_ui_r1_vol/snapshot.json"
for n in (500_000, 2_000_000, 8_000_000):
    b = os.urandom(n)
    t=time.time(); w.files.upload(P, io.BytesIO(b), overwrite=True); up=time.time()-t
    r=[]
    for _ in range(3):
        t=time.time(); d=w.files.download(P).contents.read(); r.append(round(time.time()-t,2))
    t=time.time(); w.files.get_metadata(P); md=time.time()-t
    print(n, "upload %.2fs"%up, "download", r, "metadata %.2fs"%md, flush=True)
