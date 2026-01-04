# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import os
import ssl
import hmac
import json
import base64
from urllib.parse import unquote
import hashlib
import rollbar
import mimetypes
from minio import Minio
from datetime import datetime, timedelta


class MinIOController(object):

    def __init__(self, access_key=None, secret_key=None, storage_url=None, region=None, bucket=None, secured=1):
        """
        access_key, secret_key and storage_url deatils
        """
        self.access_key = access_key
        self.secret_key = secret_key
        self.storage_url = storage_url
        self.region = region
        self.bucket = bucket
        self.secured = bool(int(secured))
        self.conn = None

    def connect(self, force=True):
        """
        Create Connection
        """
        if self.conn and not force:
            return self.conn
        self.conn = Minio(self.storage_url, access_key=self.access_key, secret_key=self.secret_key, secure=self.secured,
                          region=self.region)
        return self.conn

    def create_bucket(self, bucket_name, location=''):
        """
        Create New Bucket
        """
        conn = self.connect()
        self.bucket = conn.make_bucket(bucket_name, location=location)
        return self.bucket

    def store(self, bucket_name, key, value, new_bucket=False, return_as_url=False):
        """
        Stores data stream
        """
        conn = self.connect()
        mime_type = mimetypes.guess_type(key)[0]
        file_ext = mimetypes.guess_extension(mime_type)
        if new_bucket:
            self.create_bucket(bucket_name, self.region)
        elif bucket_name is None:
            bucket_name = self.bucket

        tmp_file = "/tmp/%s.%s" % (datetime.now().strftime("%Y%m%d%H%M%S%f"), file_ext.replace('.', ''))
        try:
            with open(tmp_file, 'wb') as file_new:
                file_new.write(value)
        except IOError as ex:
            raise ex

        store_value = open(tmp_file, 'rb')
        file_stat = os.stat(tmp_file)
        file_size = file_stat.st_size
        conn.put_object(bucket_name, key, store_value, file_size, content_type=mime_type)
        os.remove(tmp_file)
        return {'response': True, 'file_size': file_size}

    def store_file(self, bucket_name, local_file, file_location, days,
                   location='', mark_as_public=False, new_bucket=False):
        """
        stores file
        """
        conn = self.connect()
        if new_bucket:
            self.create_bucket(bucket_name)

        conn.fput_object(bucket_name, local_file, file_location)
        if mark_as_public:
            conn.presigned_put_object(bucket_name, local_file, expires=timedelta(days=days))

        return True

    def get_file_checksum(self, res_text):
        """
        Create Checksum using data
        """
        hash = hashlib.md5(res_text)
        return hash.hexdigest()

    def check_file_stored(self, bucket_name, key):
        """
            Check whether File exists of Not in Given Bucket using value
            """
        conn = self.connect()
        if bucket_name is None:
            bucket_name = self.bucket
        bucket_exists = conn.bucket_exists(bucket_name)
        if not bucket_exists:
            return {"key": key, "stored": False}
        try:
            key_obj = conn.get_object(bucket_name, key)
        except Exception as e:
            key_obj = None
        if not key_obj:
            try:
                key = unquote(key)
                key_obj = conn.get_object(bucket_name, key)
            except Exception as e:
                key_obj = None
        if key_obj:
            return {"key": key, "stored": True}
        return {"key": key, "stored": False}

    def get_string_contents(self, key_obj, retry_count=0):
        try:
            data = key_obj.read()
            return True, data, retry_count
        except ssl.SSLError as e:
            retry_count += 1
            if retry_count == 3:
                rollbar.report_exc_info()
            return False, e.message, retry_count

    def fetch(self, bucket_name, key, minutes, save_path='', generate_url=''):
        """
        Fetch Stored File Content
        """
        success = False
        conn = self.connect()
        if bucket_name is None:
            bucket_name = self.bucket
        # key_obj = conn.get_object(bucket_name, key)
        # if not key_obj:
        #     key = unquote(key)
        #     resume_blob = conn.get_object(bucket_name, key)
        #
        # if not key_obj:
        #     return {"success": False, "data": None,
        #             'message': "Key is not persent in bucket {bucket}".format(bucket=bucket_name)}
        # if save_path:
        #     with open(save_path, 'wb') as file_data:
        #         for d in key_obj.stream(32 * 1024):
        #             file_data.write(d)
        #     return {'success': True, 'file_path': save_path}
        # if generate_url:
        data = conn.presigned_get_object(bucket_name, key, expires=timedelta(minutes=minutes))
        success = True
        # blob_data = conn.fget_object(bucket_name, key, "/tmp/my-filename")
        # else:
        #     retry_count, data = 0, ""
        #     while retry_count <= 2:
        #         success, data, retry_count = self.get_string_contents(key_obj, retry_count=retry_count)
        #         if success:
        #             retry_count = 3
        # store_value = open(tmp_file, 'rb')
        # file_stat = os.stat(data)
        # file_size = file_stat.st_size
        # conn.put_object(bucket_name, key, store_value, file_size, content_type=mime_type)
        # os.remove(tmp_file)
        # return {'response': True, 'file_size': file_size}

        return {"success": success, "data": data, 'file_size': 0}

    def get_object_url(self, bucket_name, key, minutes, save_path='', generate_url=''):
        """
        Fetch Stored File Content
        """
        success = False
        conn = self.connect()
        if bucket_name is None:
            bucket_name = self.bucket

        data = conn.presigned_get_object(bucket_name, key, expires=timedelta(minutes=minutes))
        success = True
        return {"success": success, "data": data}

    def signature_policy(self, bucket_name, minutes, environment):
        now = datetime.utcnow()
        expiration = now + timedelta(minutes=minutes)
        expiration = expiration.strftime('%Y-%m-%dT%H:%M:%S%Z') + 'Z'
        policy_document = {"expiration": expiration,
                           "conditions": [
                               {"bucket": bucket_name},
                               ["starts-with", "$key", ""],
                               {"acl": "private"},
                               ["starts-with", "$Content-Type", ""],
                               ["content-length-range", 0, 1024 * 1024 * 2]
                           ]
                           }
        policy = base64.b64encode(json.dumps(policy_document))
        signature = base64.b64encode(hmac.new(str(self.secret_key), str(policy), hashlib.sha1).digest())
        result = {'policy': policy, 'signature': signature,
                  'access_key': self.access_key, 'bucket_name': bucket_name,
                  'app_env': environment}
        return result

    def presigned_url(self, bucket_name, stored_key, minutes):
        conn = self.connect()
        url = conn.presigned_put_object(bucket_name, stored_key, expires=timedelta(minutes=minutes))
        return url

    def delete_object(self, bucket_name, key):
        conn = self.connect()
        if bucket_name is None:
            bucket_name = self.bucket

        conn.remove_object(bucket_name, key)