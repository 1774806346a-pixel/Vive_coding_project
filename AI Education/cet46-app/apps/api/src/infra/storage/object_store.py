from __future__ import annotations

import os
from functools import lru_cache

import boto3


class ObjectStore:
    def __init__(self) -> None:
        self.bucket = os.getenv("S3_BUCKET", "cet46-objects")
        endpoint_url = os.getenv("S3_ENDPOINT_URL", "http://localhost:9000")
        region_name = os.getenv("S3_REGION", "us-east-1")
        access_key = os.getenv("S3_ACCESS_KEY", "minioadmin")
        secret_key = os.getenv("S3_SECRET_KEY", "minioadmin")
        self._client = boto3.client(
            "s3",
            endpoint_url=endpoint_url,
            region_name=region_name,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
        )

    def upload_text(self, key: str, payload: str) -> None:
        self._client.put_object(Bucket=self.bucket, Key=key, Body=payload.encode("utf-8"))

    def download_text(self, key: str) -> str:
        obj = self._client.get_object(Bucket=self.bucket, Key=key)
        return obj["Body"].read().decode("utf-8")


@lru_cache(maxsize=1)
def get_object_store() -> ObjectStore:
    return ObjectStore()

