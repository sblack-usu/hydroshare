from contextlib import contextmanager
from io import BytesIO
from remote_store import BASE, BUCKET
from conditional_store import etag


class FakeRemote:
    def __init__(self):
        self.data = {}
        self.active = 0

    @contextmanager
    def __call__(self, handler):
        self.base = handler.owned[1] + "/data/contents/" if getattr(handler, "owned", None) else BASE
        self.active += 1
        try:
            yield self
        finally:
            self.active -= 1

    def list_objects_v2(self, **args):
        assert args["Bucket"] == BUCKET and args["Prefix"] == self.base
        rows = {k: v for k, v in self.data.items() if k.startswith(self.base)}
        return dict(
            Prefix=self.base,
            KeyCount=len(rows),
            IsTruncated=False,
            Contents=[dict(Key=k, ETag=etag(v), Size=len(v)) for k, v in rows.items()],
        )

    def put_object(self, **args):
        key = args["Key"]
        assert key.startswith(self.base) and key not in self.data and args["IfNoneMatch"] == "*"
        self.data[key] = args["Body"]
        return dict(ETag=etag(args["Body"]))

    def get_object(self, **args):
        body = self.data[args["Key"]]
        return dict(Body=BytesIO(body), ETag=etag(body))
