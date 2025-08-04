"""
存储服务 - MinIO集成
"""

import asyncio
import os
from io import BytesIO

from fastapi import UploadFile
from minio import Minio
from minio.error import S3Error

from ..config import settings


class StorageService:
    def __init__(self):
        self.client = Minio(
            settings.minio.endpoint,
            access_key=settings.minio.access_key,
            secret_key=settings.minio.secret_key,
            secure=settings.minio.secure,
        )
        self.bucket_name = settings.minio.bucket
        self._ensure_bucket_exists()

    def _ensure_bucket_exists(self):
        """确保存储桶存在"""
        try:
            if not self.client.bucket_exists(self.bucket_name):
                self.client.make_bucket(self.bucket_name)
                print(f"✅ 创建存储桶: {self.bucket_name}")
        except S3Error as e:
            print(f"❌ 存储桶操作失败: {e}")

    async def upload_file(self, file: UploadFile, prefix: str = "") -> str:
        """上传文件到MinIO"""
        try:
            # 读取文件内容
            content = await file.read()

            # 生成对象名
            object_name = f"{prefix}{file.filename}"

            # 上传文件
            self.client.put_object(
                self.bucket_name,
                object_name,
                BytesIO(content),
                length=len(content),
                content_type=file.content_type,
            )

            # 返回访问URL
            return f"http://{settings.minio.endpoint}/{self.bucket_name}/{object_name}"

        except Exception as e:
            print(f"❌ 文件上传失败: {e}")
            raise e

    def get_presigned_url(self, object_name: str, expires: int = 3600) -> str:
        """获取预签名URL"""
        try:
            return self.client.presigned_get_object(
                self.bucket_name, object_name, expires=expires
            )
        except S3Error as e:
            print(f"❌ 获取预签名URL失败: {e}")
            raise e

    def delete_file(self, object_name: str) -> bool:
        """删除文件"""
        try:
            self.client.remove_object(self.bucket_name, object_name)
            return True
        except S3Error as e:
            print(f"❌ 删除文件失败: {e}")
            return False

    def get_file_content(self, object_name: str) -> bytes:
        """获取文件内容"""
        try:
            response = self.client.get_object(self.bucket_name, object_name)
            return response.read()
        except S3Error as e:
            print(f"❌ 获取文件内容失败: {e}")
            raise e
        finally:
            if 'response' in locals():
                response.close()

    def get_multiple_files_content(self, object_names: list) -> dict:
        """批量获取多个文件内容"""
        results = {}
        for object_name in object_names:
            try:
                content = self.get_file_content(object_name)
                results[object_name] = content
            except Exception as e:
                print(f"❌ 获取文件 {object_name} 失败: {e}")
                results[object_name] = None
        return results
